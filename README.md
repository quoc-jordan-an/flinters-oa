# flinters-oa

Aggregate advertising campaign rows from a CSV and write the ten campaigns with the highest click-through rate and the ten with the lowest cost per acquisition.

## Setup

Python 3.9 or newer.

```bash
python -m pip install -r requirements.txt
```

Docker:

```bash
docker build -t aggregator .
```

## How to run

**Put `ad_data.csv` in the repository root.** Run the commands below from that same directory.

```bash
python aggregator.py --input ad_data.csv --output results/
```

The command writes `results/top10_ctr.csv` and `results/top10_cpa.csv`, prints the elapsed time and peak memory, and appends those figures to `benchmark.log`, including how many times the scan was retried. If the scan fails, the script prints the error, appends it to `error.log`, and retries up to 3 times.

Docker, with the current directory mounted at `/data`:

```bash
docker run --rm -v "$PWD":/data aggregator --input /data/ad_data.csv --output /data/results
```

## Tests

From the repository root, after installing the requirements:

```bash
python -m unittest test.test_aggregator
```

The tests use the Python standard library and the small CSV files in `test/fixtures/`. They check campaign totals, CTR and CPA ranking, rounding, skipped bad rows, and the top-10 cutoff. They do not read `ad_data.csv`.

## Libraries used

- DuckDB 1.2.2 scans the CSV and aggregates it outside the Python heap. The script caps DuckDB at 4 threads and a 512MB memory limit, and gives it a temporary directory so the engine can spill to disk.
- The Python standard library supplies `argparse`, `csv`, `resource`, `shutil`, `time`, `datetime`, and `pathlib`.

## Processing time for the 1GB file

`ad_data.csv` is 1,043,304,870 bytes (26,843,544 rows, 50 campaigns). No rows were rejected. With the current settings (512MB DuckDB limit, 4 threads, no retries), the four latest local runs in `benchmark.log` finished in **1.790**, **1.949**, **3.042**, and **3.356** seconds. The latest of those was **1.949 seconds**.

## Peak memory usage

Peak resident set size for that latest run was **435.2 MB**, measured with `resource.getrusage` (`ru_maxrss`). DuckDB's own memory limit for the query was 512MB, with the scan limited to 4 threads. Process RSS also includes the Python interpreter and allocator memory outside that limit. DuckDB scanned the file from disk and returned only the grouped campaign totals.
