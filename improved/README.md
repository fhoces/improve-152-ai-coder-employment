# AI and Coder Employment (Crane and Soto, FEDS 2026-018), rebuilt from public CPS files

Code written from the paper (March 20, 2026 version) by the improvement agent of 2026-12-10. The authors published
no code or data. This folder rebuilds the paper's baseline, Table 6 column 1 (Post-GPT x Trend, -3.222), from the
Census Bureau's public monthly CPS files. The coder occupations are taken as printed in the paper's Table 1.

## Result

Table 6 column 1, Post-GPT x Trend: paper -3.222 (s.e. 0.635), ours -3.197 (s.e. 0.627), 133 months. That is a
0.78 percent gap, inside the plan's 4 percent band on the coefficient. Rounded to the printed digits, ours is -3.20
against -3.22, so the result is level 6 under the 4 percent rule and level 5 under rounding; which rule decides is
for the project lead to confirm. The result also depends on unstated choices. Lumping by Census sector gives
-3.435, and the window December 2014 to December 2025 gives -2.987. The pre-period Trend is -0.831 against
-0.962. Every pair of numbers is in out/checks.txt, and every variant run
is in out/diagnostics.csv.

## Scripts (run in this order, from this folder)

| script | what it does | output |
|---|---|---|
| code/01_fetch.py [layouts, cps, xwalk or all] | downloads the inputs and records address, date and sha256 | inputs/, inputs/SOURCES.tsv |
| code/02_extract.py | reads the fixed-width monthly files and keeps employed adult civilians (PEMLR 1 or 2, PRPERTYP 2) | out/cps_employed.parquet, out/cps_employed_months.csv |
| code/03_build.py [switches] | builds occupations, consistent industries, the lumping, the October 2025 fill, the counterfactual (equations 5 and 6), Table 5 and Table 6 column 1, and gates 1 and 2 | out/run_<tag>.json, out/series_<tag>.csv, out/panel_*_<tag>.csv |
| code/04_columns.py [tag] | all nine columns of Tables 5 and 6 | out/columns_<tag>.csv |
| code/05_checks.py | pairs each paper value with ours and gives a verdict | out/checks.txt |
| code/lib152.py | the functions (occupation groups, lumping, interpolation, counterfactual, Newey-West regression) | |
| test/test_152.py | tests on made-up inputs | test/RESULT.txt (passed or failed only) |

Full run: `bash code/run_all.sh fetch` (or `bash code/run_all.sh` when inputs/ is filled). It runs the
extraction, the baseline, every variant that out/checks.txt and out/diagnostics.csv read, all nine columns, the
checks (code/05_checks.py), the diagnostics table (code/06_diagnostics.py) and the tests. It takes about two
and a half minutes after the download. Python 3 with pandas, numpy, statsmodels and pyarrow. The extraction
takes about 20 seconds and each build about a minute.

## Switches of 03_build.py (defaults are the baseline)

- `--weight comp|final`: the CPS composite weight, or the final weight that IPUMS calls WTFINL. Composite was chosen on gate 1.
- `--grouping 1100=1105|1100=1105+1106`: how the 2010 Census codes form Table 1's aggregates 1000 and 1100. Both
  aggregates are coders, so the main output is the same either way.
- `--threshold 10`: the minimum number of employed respondents an industry needs in every month (paper footnote 15).
  Tables A12 and A13 use 0 and 50.
- `--threshold-months all|window`: which months count for that rule.
- `--lump supersector|sector`: the groups that small industries are lumped into.
- `--growth loo|total`: leave-one-out industry growth, or total growth (Table A10).
- `--start 2015-01 --end 2026-01`: the regression window.
- `--tag`: the name of the output files.

## Inputs (all public, fetched by script on 2026-12-10, hashes in inputs/SOURCES.tsv)

- inputs/cps/: the CPS basic monthly public-use files from the Census Bureau, January 2014 to January 2026, 144
  files. There is no October 2025 file (not collected). Source:
  https://www2.census.gov/programs-surveys/cps/datasets/<year>/basic/. March 2016 is the .zip copy, because the
  .dat.gz address answered with a rejection page. January 2024 is a zip archive under a .gz name.
- inputs/layouts/: the record layouts. The field positions used are the same in every layout from 2014 to 2026.
- inputs/xwalk/:
  - the IPUMS crosswalk from 2018 to 2010 Census occupation codes (cps.ipums.org, public, no sign-in)
  - the Census industry code lists with crosswalks: 2017, and 2022 with its 2007-2012-2017-2022 sheet
  - the Census 2018 occupation code list and crosswalk (reference only)

The authors read the CPS through IPUMS, which needs a free sign-in. These Census files are the raw files that
IPUMS starts from.

## Choices

Every choice the paper does not settle is in out/choices.tsv, with the paper line it rests on.

## What is taken as printed

The coder list: the 10 occ2010 codes above the 2.76 line in Table 1. The authors built it from O*NET, through
BLS crosswalks and an imputation step. Rebuilding it from raw O*NET would need the BLS O*NET-to-NEM and
NEM-to-CPS crosswalks, and bls.gov refuses scripts.
