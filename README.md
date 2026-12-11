# Improvement of "AI and Coder Employment: Compiling the Evidence" (Crane and Soto)

Finance and Economics Discussion Series 2026-018, Federal Reserve Board, March 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds the code of one improvement made by the census of quantitative analyses of AI and the US economy.
It was carried out on 10 and 11 December 2026. It holds code and our outputs, and no input data.

## What is original and what is improved

| Folder | What it holds | Who wrote it |
|---|---|---|
| `original/` | A README: the authors published no code or data | (nothing of the authors' to copy) |
| `improved/` | Python code that downloads the Census Bureau's monthly CPS files, builds coder employment and its industry counterfactual, and estimates the baseline column of Table 6; our outputs (the series, the estimates and the checks); the list of choices; tests | the census project |

## How to get the data

Every input is public and fetched by `improved/code/01_fetch.py`: the monthly CPS basic files, their record layouts, the
IPUMS occupation crosswalk and the Census industry lists. Addresses, dates and hashes are in
`improved/inputs/SOURCES.tsv` (about 1.6 GB in all).

## Running

Python 3 with numpy, pandas, pyarrow and statsmodels. From `improved/`: `bash code/run_all.sh fetch` downloads and runs
the whole chain (about 2.5 minutes after the download); without `fetch` it runs from inputs already in place. The census
project ran the chain again from a separate copy: the checks, the estimates and the test result came out byte-identical.
