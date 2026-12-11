"""All nine columns of Table 5 and Table 6 from the panels written by 03_build.py.
Columns: all industries, coder-intensive industries (coders over 10 percent of the industry's 2022 employment,
paper lines 401 to 404 and the Figure 3 note) and the rest; samples: all, no Covid (2020m1 to 2021m6 left out,
footnote 14), no 2022/3 (2022 and 2023 left out). Usage: python3 code/04_columns.py [tag]"""
import os, sys, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib152 as L
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tag = sys.argv[1] if len(sys.argv) > 1 else 'baseline'
sw = json.load(open(os.path.join(W, 'out', f'run_{tag}.json')))['switches']
def rd(n):
    d = pd.read_csv(os.path.join(W, 'out', f'panel_{n}_{tag}.csv'), index_col=0)
    d.index = pd.PeriodIndex(d.index, freq='M'); return d
cod, tot = rd('coders'), rd('total')
y22 = cod.index.year == 2022
intense = (cod[y22].sum() / tot[y22].sum()) > 0.10
post = pd.Period('2022-11', 'M')
win = (cod.index >= pd.Period(sw['start'], 'M')) & (cod.index <= pd.Period(sw['end'], 'M'))
samples = {'All': np.ones(len(cod), bool),
           'No Covid': ~((cod.index >= pd.Period('2020-01', 'M')) & (cod.index <= pd.Period('2021-06', 'M'))),
           'No 2022/3': ~np.isin(cod.index.year, [2022, 2023])}
rows = []
for gname, cols in [('All industries', cod.columns), ('Coding intensive', cod.columns[intense.values]),
                    ('Non-coding intensive', cod.columns[~intense.values])]:
    e, Z = L.counterfactual(cod[cols], tot[cols], post, leave_one_out=(sw['growth'] == 'loo'))
    for sname, keep in samples.items():
        m = win & keep
        r5 = L.break_regression(1200 * np.log(e[m]), post)
        r6 = L.break_regression(1200 * (np.log(e[m]) - np.log(Z[m])), post)
        rows.append((gname, sname, r5.params['trend'], r5.params['post_trend'], r6.params['trend'], r6.params['post_trend'], r6.bse['post_trend'], int(r6.nobs)))
res = pd.DataFrame(rows, columns=['industries', 'sample', 't5_trend', 't5_post', 't6_trend', 't6_post', 't6_post_se', 'nobs'])
res.to_csv(os.path.join(W, 'out', f'columns_{tag}.csv'), index=False)
print('coder-intensive industries:', int(intense.sum()), 'of', len(intense))
print(res.round(3).to_string())
