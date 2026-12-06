#!/usr/bin/env python3
"""Aggregate campaign ad metrics from a large CSV without loading the file into Python."""

import argparse
import csv
import resource
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb

DUCKDB_MEMORY_LIMIT = "512MB"
DUCKDB_THREADS = 4
DUCKDB_MAX_RETRIES = 3

OUTPUT_COLUMNS = [
    "campaign_id",
    "total_impressions",
    "total_clicks",
    "total_spend",
    "total_conversions",
    "CTR",
    "CPA",
]

TOTALS_SQL = """
CREATE TABLE campaign_totals AS
SELECT
    campaign_id,
    COALESCE(SUM(impressions), 0) AS total_impressions,
    COALESCE(SUM(clicks), 0) AS total_clicks,
    COALESCE(SUM(spend), 0) AS total_spend,
    COALESCE(SUM(conversions), 0) AS total_conversions,
    COUNT(*) AS row_count
FROM read_csv(
    ?,
    header = true,
    columns = {
        'campaign_id': 'VARCHAR',
        'date': 'VARCHAR',
        'impressions': 'BIGINT',
        'clicks': 'BIGINT',
        'spend': 'DOUBLE',
        'conversions': 'BIGINT'
    },
    ignore_errors = true,
    store_rejects = true
)
WHERE campaign_id IS NOT NULL
GROUP BY campaign_id
"""

RANKED_SQL = """
WITH metrics AS (
    SELECT
        campaign_id,
        total_impressions,
        total_clicks,
        total_spend AS exact_spend,
        total_conversions,
        CASE
            WHEN total_impressions = 0 THEN NULL
            ELSE CAST(total_clicks AS DOUBLE) / total_impressions
        END AS exact_ctr,
        CASE
            WHEN total_conversions = 0 THEN NULL
            ELSE total_spend / total_conversions
        END AS exact_cpa
    FROM campaign_totals
)
SELECT
    campaign_id,
    total_impressions,
    total_clicks,
    ROUND(exact_spend, 2) AS total_spend,
    total_conversions,
    ROUND(exact_ctr, 4) AS CTR,
    ROUND(exact_cpa, 2) AS CPA
FROM metrics
WHERE {where_clause}
ORDER BY {order_by}
LIMIT 10
"""


def parse_args():
    parser = argparse.ArgumentParser(
        description="Aggregate ad campaign CSV rows and write the top 10 CTR and CPA campaigns."
    )
    parser.add_argument("--input", required=True, help="Path to the source CSV")
    parser.add_argument(
        "--output",
        required=True,
        help="Directory for top10_ctr.csv and top10_cpa.csv",
    )
    return parser.parse_args()


def sql_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def peak_rss_mb():
    # Linux reports ru_maxrss in kilobytes.
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def format_metric(column, value):
    # SQL already rounded these. This keeps trailing zeros in the CSV.
    if value is None:
        return ""
    if column in ("total_spend", "CPA"):
        return "{:.2f}".format(value)
    if column == "CTR":
        return "{:.4f}".format(value)
    return value


def write_csv(path, rows):
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(OUTPUT_COLUMNS)
        for row in rows:
            writer.writerow(
                [format_metric(column, value) for column, value in zip(OUTPUT_COLUMNS, row)]
            )


def rejected_row_count(connection):
    try:
        count = connection.execute("SELECT COUNT(*) FROM reject_errors").fetchone()[0]
    except duckdb.CatalogException:
        return 0
    return int(count)


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append_log(path, lines):
    already_present = path.exists() and path.stat().st_size > 0
    with open(path, "a", encoding="utf-8") as handle:
        if already_present:
            handle.write("\n")
        handle.write("\n".join(lines))
        handle.write("\n")


def reset_temp_dir(temp_dir):
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
    temp_dir.mkdir(parents=True)


def aggregate(input_path, temp_dir):
    # Set up DuckDB. The memory limit is a ceiling for the scan, and the thread
    # cap keeps that scan from growing with the machine's CPU count.
    reset_temp_dir(temp_dir)
    connection = duckdb.connect(database=":memory:")
    try:
        connection.execute(
            "SET memory_limit = {0}".format(sql_quote(DUCKDB_MEMORY_LIMIT))
        )
        connection.execute("SET threads = {0}".format(DUCKDB_THREADS))
        connection.execute("SET temp_directory = {0}".format(sql_quote(temp_dir)))

        # Aggregate the CSV by campaign. DuckDB scans the file from disk.
        connection.execute(TOTALS_SQL, [str(input_path)])

        # Rank the top 10 campaigns by exact CTR and CPA. The selected values are rounded.
        ctr_rows = connection.execute(
            RANKED_SQL.format(
                where_clause="total_impressions > 0",
                order_by="exact_ctr DESC, campaign_id",
            )
        ).fetchall()
        cpa_rows = connection.execute(
            RANKED_SQL.format(
                where_clause="total_conversions > 0",
                order_by="exact_cpa ASC, campaign_id",
            )
        ).fetchall()

        # Collect row, campaign, and rejected-row counts for the benchmark.
        summary = connection.execute(
            """
            SELECT
                COALESCE(SUM(row_count), 0),
                COUNT(*)
            FROM campaign_totals
            """
        ).fetchone()
        rejected_rows = rejected_row_count(connection)
        return ctr_rows, cpa_rows, summary, rejected_rows
    finally:
        # Close DuckDB and remove its temporary files.
        connection.close()
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    # Parse the CLI arguments.
    args = parse_args()
    input_path = Path(args.input).resolve()
    output_dir = Path(args.output).resolve()

    # Check the input file and prepare the output directory.
    if not input_path.is_file():
        print("Input file not found: {0}".format(input_path), file=sys.stderr)
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = output_dir / ".duckdb_tmp"

    # Retry the scan after any failure.
    started = time.perf_counter()
    retries = 0
    result = None
    for attempt in range(DUCKDB_MAX_RETRIES + 1):
        try:
            result = aggregate(input_path, temp_dir)
            break
        except Exception as exc:
            message = "{0}: {1}".format(type(exc).__name__, exc)
            print(message, file=sys.stderr)
            append_log(
                Path("error.log"),
                [
                    "{0} attempt {1}".format(utc_now(), attempt + 1),
                    message,
                ],
            )
            if attempt == DUCKDB_MAX_RETRIES:
                elapsed = time.perf_counter() - started
                append_log(
                    Path("benchmark.log"),
                    [
                        utc_now(),
                        "input: {0}".format(input_path),
                        "input_bytes: {0}".format(input_path.stat().st_size),
                        "status: failed",
                        "retries: {0}".format(DUCKDB_MAX_RETRIES),
                        "elapsed_seconds: {0:.3f}".format(elapsed),
                        "peak_rss_mb: {0:.1f}".format(peak_rss_mb()),
                        "memory_limit: {0}".format(DUCKDB_MEMORY_LIMIT),
                        "threads: {0}".format(DUCKDB_THREADS),
                    ],
                )
                return 1
            retries += 1
            print(
                "Retry {0} of {1}.".format(retries, DUCKDB_MAX_RETRIES),
                file=sys.stderr,
            )

    ctr_rows, cpa_rows, summary, rejected_rows = result

    # Write the two result CSVs.
    write_csv(output_dir / "top10_ctr.csv", ctr_rows)
    write_csv(output_dir / "top10_cpa.csv", cpa_rows)

    # Print the benchmark and append it to benchmark.log.
    elapsed = time.perf_counter() - started
    peak_mb = peak_rss_mb()
    rows_aggregated = int(summary[0])
    campaigns = int(summary[1])

    print("rows_aggregated: {0}".format(rows_aggregated))
    print("campaigns: {0}".format(campaigns))
    print("rejected_rows: {0}".format(rejected_rows))
    print("retries: {0}".format(retries))
    print("elapsed_seconds: {0:.3f}".format(elapsed))
    print("peak_rss_mb: {0:.1f}".format(peak_mb))
    print("wrote: {0}".format(output_dir / "top10_ctr.csv"))
    print("wrote: {0}".format(output_dir / "top10_cpa.csv"))

    append_log(
        Path("benchmark.log"),
        [
            utc_now(),
            "input: {0}".format(input_path),
            "input_bytes: {0}".format(input_path.stat().st_size),
            "rows_aggregated: {0}".format(rows_aggregated),
            "campaigns: {0}".format(campaigns),
            "rejected_rows: {0}".format(rejected_rows),
            "retries: {0}".format(retries),
            "elapsed_seconds: {0:.3f}".format(elapsed),
            "peak_rss_mb: {0:.1f}".format(peak_mb),
            "memory_limit: {0}".format(DUCKDB_MEMORY_LIMIT),
            "threads: {0}".format(DUCKDB_THREADS),
        ],
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
