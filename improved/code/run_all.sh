#!/bin/bash
# Full chain of the row 152 build, from the downloaded inputs to out/checks.txt and the tests.
# Run from the folder above code/: bash code/run_all.sh   (add "fetch" as first argument to download first)
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "${1:-}" = "fetch" ]; then python3 code/01_fetch.py all; fi
python3 code/02_extract.py > out/extract.log
b() { python3 code/03_build.py "$@" > /dev/null; }
b --tag baseline
for w in final comp; do for g in "1100=1105" "1100=1105+1106"; do b --weight $w --grouping "$g" --tag "g1_${w}_${g//[=+]/_}"; done; done
b --tag thr0 --threshold 0
b --tag thr50 --threshold 50
b --tag total --growth total
b --tag final --weight final
b --tag sector --lump sector
b --tag thrwin --threshold-months window
b --tag win2014 --start 2014-12 --end 2025-12
b --tag end2024 --end 2024-12
b --tag g1106 --grouping "1100=1105+1106"
python3 code/04_columns.py baseline > /dev/null
python3 code/05_checks.py > /dev/null
python3 code/06_diagnostics.py
python3 test/test_152.py > /dev/null
tail -1 out/checks.txt
tail -1 test/RESULT.txt
