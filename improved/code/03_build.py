"""Row 152 build: coder employment, industry counterfactual, Table 5 and Table 6 regressions, gates.
Usage: python3 code/03_build.py [--weight final|comp] [--grouping 1100=1105|1100=1105+1106] [--threshold 10]
       [--lump supersector|sector] [--growth loo|total] [--start 2015-01] [--end 2026-01] [--tag name]
Reads out/cps_employed.parquet (02_extract.py) and inputs/xwalk/. Writes out/run_<tag>.json."""
import argparse, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib152 as L
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--weight', default='comp'); ap.add_argument('--grouping', default='1100=1105')
ap.add_argument('--threshold', type=int, default=10); ap.add_argument('--lump', default='supersector')
ap.add_argument('--growth', default='loo'); ap.add_argument('--start', default='2015-01')
ap.add_argument('--end', default='2026-01'); ap.add_argument('--threshold-months', default='all')
ap.add_argument('--tag', default='baseline')
a = ap.parse_args()

df = pd.read_parquet(os.path.join(W, 'out', 'cps_employed.parquet'))
df['ym'] = pd.PeriodIndex.from_fields(year=df.year, month=df.month, freq='M')
df['w'] = df.wt_final if a.weight == 'final' else df.wt_comp
df = df[df.w > 0]  # composite weight is zero for age 15 (universe PRTAGE 16+)

# --- occupations: 2018 codes (2020 on) -> 2010 codes through the IPUMS crosswalk, then Table 1 groups
x = pd.read_excel(os.path.join(W, 'inputs', 'xwalk', 'cps_2020-on-occ2010-xwalk.xlsx'), header=None, dtype=str).iloc[1:]
x.columns = ['c2010', 't2010', 'c2018', 't2018']
x = x[x.c2018.notna() & x.c2010.notna()]
x = x[x.c2018.str.fullmatch(r'\d+') & x.c2010.str.fullmatch(r'\d+')]
m18 = dict(zip(x.c2018.astype(int), x.c2010.astype(int)))
new = df.year >= 2020
df['occ2010code'] = df.occ.where(~new, df.occ.map(m18))
unmapped_occ = df.loc[new & df.occ2010code.isna(), 'occ'].value_counts()
df['occ2010'] = L.occ2010_of(df.occ2010code.fillna(-1).astype(int), a.grouping)
df['coder'] = df.occ2010.isin(L.CODER_OCC2010)

# --- industries: connected components of the 2012-2017-2022 Census crosswalk
v = pd.read_excel(os.path.join(W, 'inputs', 'xwalk', '2022-Census-Industry-Code-List-with-Crosswalk.xlsx'),
                  sheet_name='2007 to 2022 Industry Crosswalk', header=None, dtype=str).iloc[7:]
cols = {'2012': 4, '2017': 8, '2022': 12}
parent = {}
def find(n):
    parent.setdefault(n, n)
    while parent[n] != n:
        parent[n] = parent[parent[n]]; n = parent[n]
    return n
def union(p, q): parent[find(p)] = find(q)
prev = {k: None for k in cols}
for _, r in v.iterrows():
    vals = {k: (str(r[c]).strip() if pd.notna(r[c]) else '') for k, c in cols.items()}
    vals = {k: (s if s.isdigit() else '') for k, s in vals.items()}
    if not any(vals.values()): continue
    # a continuation row (left columns blank, a later column filled) inherits the codes above it
    first = next(k for k in cols if vals[k])
    row = {}
    for k in cols:
        if vals[k]: row[k] = vals[k]
        elif list(cols).index(k) < list(cols).index(first) and prev[k]: row[k] = prev[k]
    nodes = [f'{k}:{int(c)}' for k, c in row.items()]
    for n in nodes: find(n)
    for n in nodes[1:]: union(nodes[0], n)
    for k in cols: prev[k] = row.get(k, prev[k]) if vals[first] else prev[k]
vint = np.where(df.year <= 2019, '2012', np.where(df.year <= 2024, '2017', '2022'))
df['indnode'] = pd.Series(vint, index=df.index) + ':' + df.ind.astype(str)
known = set(parent)
df['indcomp'] = [find(n) if n in known else n for n in df.indnode]
unmapped_ind = df.loc[~df.indnode.isin(known), 'indnode'].value_counts()
comp_codes = {}
for n in known: comp_codes.setdefault(find(n), []).append(n)
def comp_label(c):
    codes = sorted(int(n.split(':')[1]) for n in comp_codes.get(c, [c]) if n.startswith('2017'))
    if not codes: codes = sorted(int(n.split(':')[1]) for n in comp_codes.get(c, [c]))
    return codes
table = L.SUPERSECTOR if a.lump == 'supersector' else L.SECTOR
grp = {c: L.group_of_code(comp_label(c)[0], table) for c in df.indcomp.unique()}

months_all = pd.period_range('2014-01', '2026-01', freq='M')
cnt = df.groupby(['ym', 'indcomp']).size().unstack(fill_value=0).reindex(months_all.drop(pd.Period('2025-10', 'M')), fill_value=0)
if a.threshold_months == 'window':
    cnt = cnt.loc[(cnt.index >= pd.Period(a.start, 'M')) & (cnt.index <= pd.Period(a.end, 'M'))]
lump = L.lump_small(cnt, grp, a.threshold)
df['industry'] = df.indcomp.map(lump)

# --- panels, October 2025 filled as the mean of September and November
tot = df.groupby(['ym', 'industry']).w.sum().unstack(fill_value=0.0)
cod = df[df.coder].groupby(['ym', 'industry']).w.sum().unstack(fill_value=0.0).reindex(columns=tot.columns, fill_value=0.0)
tot = L.interpolate_missing_months(tot.reindex(tot.index.union(months_all)))
cod = L.interpolate_missing_months(cod.reindex(cod.index.union(months_all))).fillna(0.0)

# --- gates 1 and 2 (2022, twelve months pooled)
d22 = df[df.year == 2022]
tot22 = d22.w.sum()
sh = (d22.groupby('occ2010').w.sum() / tot22 * 100).reindex(L.CODER_OCC2010)
csd_nodes = [n for n in known if n == '2017:7380']
csd = find('2017:7380')
csd_ind = lump.get(csd, csd)
d22c = d22[d22.industry == csd_ind]
gate2 = {'coders_share_of_ind': 100 * d22c[d22c.coder].w.sum() / d22c.w.sum(),
         'ind_share_of_emp': 100 * d22c.w.sum() / tot22,
         'ind_share_of_coders': 100 * d22c[d22c.coder].w.sum() / d22[d22.coder].w.sum(),
         'component_codes': comp_label(csd)}

# --- Table 5 and Table 6 (column 1: all industries, full sample)
win = (cod.index >= pd.Period(a.start, 'M')) & (cod.index <= pd.Period(a.end, 'M'))
post = pd.Period('2022-11', 'M')
e, Z = L.counterfactual(cod, tot, post, leave_one_out=(a.growth == 'loo'))
r5 = L.break_regression(1200 * np.log(e[win]), post)
y6 = 1200 * (np.log(e) - np.log(Z))
r6 = L.break_regression(y6[win], post)
res = {'switches': vars(a),
       'n_months_window': int(win.sum()),
       'n_industries': int(tot.shape[1]), 'n_lumped_components': int(sum(1 for k, v in lump.items() if v != k)),
       'n_components': int(len(lump)),
       'unmapped_occ_2018_codes_weight_share': float(df.loc[new & df.occ2010code.isna(), 'w'].sum() / df.loc[new, 'w'].sum()),
       'unmapped_ind_nodes': {k: int(v) for k, v in unmapped_ind.head(20).items()},
       'unmapped_ind_weight_share': float(df.loc[~df.indnode.isin(known), 'w'].sum() / df.w.sum()),
       'gate1_shares_2022': {str(k): round(float(v), 4) for k, v in sh.items()}, 'gate1_total': round(float(sh.sum()), 4),
       'gate2_csd': {k: (round(float(v), 3) if not isinstance(v, list) else v) for k, v in gate2.items()},
       'table5_col1': {'trend': float(r5.params['trend']), 'post_trend': float(r5.params['post_trend']),
                       'se_post_trend': float(r5.bse['post_trend']), 'nobs': int(r5.nobs)},
       'table6_col1': {'trend': float(r6.params['trend']), 'post_trend': float(r6.params['post_trend']),
                       'se_trend': float(r6.bse['trend']), 'se_post_trend': float(r6.bse['post_trend']), 'nobs': int(r6.nobs)},
       'coders_2022m11_thousands': float(e.loc[post] / 1e3)}
cod.to_csv(os.path.join(W, 'out', f'panel_coders_{a.tag}.csv')); tot.to_csv(os.path.join(W, 'out', f'panel_total_{a.tag}.csv'))
out = os.path.join(W, 'out', f'run_{a.tag}.json')
json.dump(res, open(out, 'w'), indent=1)
pd.DataFrame({'coders': e, 'counterfactual': Z, 'y6': y6}).to_csv(os.path.join(W, 'out', f'series_{a.tag}.csv'))
print(json.dumps(res, indent=1))
