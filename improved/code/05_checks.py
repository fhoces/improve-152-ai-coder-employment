"""Write out/checks.txt: each pair (paper, ours) with its verdict. Paper values typed from the paper's text
(database/text/152/1.txt lines given). Run after 03_build.py (tags below) and 04_columns.py baseline."""
import json, os
import pandas as pd
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda t: json.load(open(os.path.join(W, 'out', f'run_{t}.json')))
b = R('baseline'); L = []
def pair(name, paper, ours, rule, ok):
    if rule.startswith('diagnostic'): v = 'close (within 4 percent)' if ok else 'differs (over 4 percent)'
    else: v = 'PASS' if ok else 'FAIL'
    L.append(f'{name}\tpaper {paper}\tours {ours}\t{rule}\t{v}')
def rel(a, p): return abs(a - p) / abs(p)
L.append('check\tpaper\tours\trule\tverdict')
# gate 1: Table 1 (TXT lines 340 to 362), 2022 shares of CPS employment, composite weight
t1 = {'1010': 0.288, '1020': 1.369, '1100': 0.137, '1060': 0.087, '7900': 0.049, '5920': 0.011, '1760': 0.279,
      '1240': 0.233, '1700': 0.017, '1000': 1.235}
for k, p in t1.items():
    o = b['gate1_shares_2022'][k]
    pair(f'gate 1 Table 1 share occ2010 {k}', p, round(o, 4), 'within 10 percent (plan rule); within one unit of the last printed digit: ' + ('yes' if abs(o - p) <= 0.001 + 1e-9 else 'no'), rel(o, p) <= 0.10)
pair('gate 1 Table 1 cumulative share of coders', 3.703, b['gate1_total'], 'within 4 percent', rel(b['gate1_total'], 3.703) <= 0.04)
# gate 2: Table 2 (TXT lines 428 to 432)
g2 = b['gate2_csd']
for k, p in [('coders_share_of_ind', 44.99), ('ind_share_of_emp', 2.68), ('ind_share_of_coders', 32.61)]:
    pair(f'gate 2 Table 2 computer systems design {k}', p, g2[k], 'within 10 percent (plan rule); within one unit of the last printed digit: ' + ('yes' if abs(g2[k] - p) <= 0.01 + 1e-9 else 'no'), rel(g2[k], p) <= 0.10)
# Table 5 and Table 6, nine columns (TXT lines 760 to 820 and 1015 to 1061)
c = pd.read_csv(os.path.join(W, 'out', 'columns_baseline.csv'))
t5t = [4.882, 4.871, 4.814, 6.110, 5.981, 6.213, 3.883, 3.977, 3.680]
t5p = [-3.884, -3.872, -3.339, -6.248, -6.118, -4.063, -1.970, -2.064, -2.759]
t6t = [-0.962, -1.184, -0.849, -2.359, -2.797, -1.967, 0.616, 0.579, 0.533]
t6p = [-3.222, -3.000, -4.427, -3.561, -3.123, -5.943, -3.016, -2.978, -3.410]
for i in range(9):
    lab = f'col {i+1} ({c.industries[i]}, {c["sample"][i]})'
    pair(f'gate 3 Table 5 {lab} Trend (CPS levels, no CES scaling)', t5t[i], round(c.t5_trend[i], 3), 'diagnostic', rel(c.t5_trend[i], t5t[i]) <= 0.04)
    pair(f'gate 3 Table 5 {lab} Post-GPT x Trend (CPS levels, no CES scaling)', t5p[i], round(c.t5_post[i], 3), 'diagnostic', rel(c.t5_post[i], t5p[i]) <= 0.04)
for i in range(9):
    lab = f'col {i+1} ({c.industries[i]}, {c["sample"][i]})'
    pair(f'Table 6 {lab} Trend', t6t[i], round(c.t6_trend[i], 3), 'diagnostic', rel(c.t6_trend[i], t6t[i]) <= 0.04)
    rule = 'MAIN OUTPUT: within 4 percent, same sign' if i == 0 else 'diagnostic'
    pair(f'Table 6 {lab} Post-GPT x Trend', t6p[i], round(c.t6_post[i], 3), rule, rel(c.t6_post[i], t6p[i]) <= 0.04 and c.t6_post[i] * t6p[i] > 0)
pair('Table 6 col 1 standard error of Post-GPT x Trend', 0.635, round(c.t6_post_se[0], 3), 'diagnostic', rel(c.t6_post_se[0], 0.635) <= 0.04)
# gate 4 and robustness tables, column 1 (TXT lines 2700 to 3247)
for tag, name, pt, pp in [('thr0', 'gate 4 Table A12 (threshold 0)', -1.325, -3.683), ('thr50', 'Table A13 (threshold 50)', 0.0200, -3.130),
                          ('total', 'Table A10 (total growth, not leave-one-out)', 1.792, -2.246)]:
    r = R(tag)['table6_col1']
    pair(f'{name} col 1 Post-GPT x Trend', pp, round(r['post_trend'], 3), 'gate 4, within 4 percent' if tag == 'thr0' else 'diagnostic', rel(r['post_trend'], pp) <= 0.04)
    pair(f'{name} col 1 Trend', pt, round(r['trend'], 3), 'diagnostic', rel(r['trend'], pt) <= 0.04)
m = b['table6_col1']['post_trend']
L.append('')
L.append(f'MAIN OUTPUT: Table 6 column 1 Post-GPT x Trend, paper -3.222, ours {m:.3f}, band -3.351 to -3.093: '
         f'{"MATCH" if -3.351 <= m <= -3.093 else "MISS"} (relative gap {100*rel(m, -3.222):.2f} percent) under the plan rule; '
         f'rounded to the printed digits it is {m:.2f} against -3.22 (the rule that decides is to confirm)')
open(os.path.join(W, 'out', 'checks.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
