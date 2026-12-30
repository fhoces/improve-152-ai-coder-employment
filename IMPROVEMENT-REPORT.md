# Improvement report: AI and Coder Employment: Compiling the Evidence

| | |
|---|---|
| Study | AI and Coder Employment: Compiling the Evidence |
| Authors | Leland D. Crane and Paul E. Soto, 2026 |
| Version used | Finance and Economics Discussion Series 2026-018 (March 2026) |
| Census score before | 2 of 6: method described in detail, no code or data published |
| Census score after | 5 of 6: our code, run on raw public data, matches within 4 percent; marks "our code", "raw public CPS files prepared by us", "coder list taken as printed from Table 1" |
| Date | 11 December 2026 |
| Done by | Claude Opus 5.5 (search, plan, code and checks), under the census project's improvement protocol |
| Cost | 8.59 dollars at list prices (search, plan, code and checks) |

## 1. Summary
The paper finds that employment of coders slowed sharply after ChatGPT, against what their industries alone would
predict. Its main output (Table 6, column 1) is the change in the trend after November 2022: -3.222 (standard error
0.635). The authors published no code or data, but every input is public. This repository rebuilds the chain from the
Census Bureau's monthly survey files: -3.197 (0.627), 0.8 percent from the printed value. The study moves from 2 to 5
of 6.

## 2. What the authors published
The paper only. See `original/README.md`.

## 3. What was improved
Scripts that fetch the monthly CPS files, extract the employed, build coder employment (the occupations of the paper's
Table 1) and the industry counterfactual, run the regressions of Table 6 and the paper's other tables as diagnostics.

## 4. How it was checked
Three gates were checked before the main regression, each against the paper's printed numbers:

| Check | Ours | Paper |
|---|---|---|
| Table 1, cumulative 2022 share of coders | 3.703 | 3.7018 |
| Table 2, computer systems design | 44.99, 2.68, 32.61 | 44.989, 2.684, 32.615 |
| Table A12, column 1 | -3.683 | -3.619 |
| **Table 6, column 1: post-ChatGPT change in trend** | **-3.197 (0.627)** | **-3.222 (0.635)** |

The main estimate falls within 4 percent of the printed one; rounded to the printed digits it reads -3.20 against
-3.22. The census project's lead ruled that the 4 percent band decides (as for an earlier study). The match holds under
the final weight (-3.263) and two other readings, and falls outside it with industries grouped by Census sector
(-3.435) or a window one month earlier (-2.987). Other columns of Table 6 are off by 1 to 16 percent. Fourteen tests on
made-up inputs pass, each exact. The census project ran the whole chain again from a separate copy: every output
identical.

## 5. What it does not do
The coder list is taken as printed from Table 1, not rebuilt from O*NET (that needs crosswalks bls.gov does not serve to
scripts). Table 5 with the payroll scaling and the "No Covid" columns were not reproduced.

## 6. Choices the paper does not state
All 21 in `improved/out/choices.tsv`. The main ones: the survey weight (the composite weight, fixed on the Table 1 check
before any regression); the occupation crosswalk; consistent industries from the Census crosswalks, with small
industries grouped by supersector; October 2025, when no survey was run, as the mean of the months around it; the
window January 2015 to January 2026.

## 7. How to get the data
All public; see the README.

## 8. How to run it
`bash code/run_all.sh fetch` from `improved/`.

## 9. Files
`original/README.md`: what the authors published. `improved/code/`: the scripts. `improved/out/`: our series, estimates,
checks and choices. `improved/test/`: the tests. `improved/inputs/SOURCES.tsv`: every input with its address and hash.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 5 of 6, does not change.
