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

From the repository root, with `ad_data.csv` in the current directory:

```bash
python aggregator.py --input ad_data.csv --output results/
```

The command writes `results/top10_ctr.csv` and `results/top10_cpa.csv`, prints the elapsed time and peak memory, and appends those figures to `benchmark.log`.

Docker, with the current directory mounted at `/data`:

```bash
docker run --rm -v "$PWD":/data aggregator --input /data/ad_data.csv --output /data/results
```

## Libraries used

- DuckDB 1.2.2 scans the CSV and aggregates it outside the Python heap. The script sets DuckDB's memory limit to 256MB and gives it a temporary directory so the engine can spill to disk.
- The Python standard library supplies `argparse`, `csv`, `resource`, `shutil`, `time`, `datetime`, and `pathlib`.

## Processing time for the 1GB file

One local run of `ad_data.csv` (1,043,304,870 bytes, 26,843,544 rows, 50 campaigns) finished in **1.921 seconds**. No rows were rejected. The same figures are in `benchmark.log`.

## Peak memory usage

Peak resident set size for that run was **567.1 MB**, measured with `resource.getrusage` (`ru_maxrss`). DuckDB's own memory limit for the query was 256MB. Process RSS also includes the Python interpreter and allocator memory outside that limit. DuckDB scanned the file from disk and returned only the grouped campaign totals.
