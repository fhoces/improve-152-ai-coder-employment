"""Tests of the row 152 code on tiny made-up inputs, noiseless, no random draws. Writes test/RESULT.txt with
passed or failed per test only (no numbers from made-up data). Run: python3 test/test_152.py"""
import gzip, io, os, sys, importlib
import numpy as np, pandas as pd
T = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(T)
sys.path.insert(0, os.path.join(W, 'code'))
import lib152 as L
HEADER = 'MADE UP, FOR EXECUTION ONLY'
months = pd.period_range('2015-01', '2026-01', freq='M')
post = pd.Period('2022-11', 'M')
results = []
def check(name, cond): results.append((name, 'passed' if cond else 'failed'))

def write_and_read(df, name):
    p = os.path.join(T, name)
    with open(p, 'w') as f:
        f.write(HEADER + '\n'); df.to_csv(f)
    d = pd.read_csv(p, skiprows=1, index_col=0)
    d.index = pd.PeriodIndex(d.index, freq='M')
    return d

# (a) homothetic industries: coders a fixed share inside each industry -> Z equals e, no break
k = np.arange(len(months))
tot = pd.DataFrame({'A': 1000 * 1.004 ** k, 'B': 500 * np.where(months >= post, 1.01 ** k, 0.995 ** k), 'C': 800.0 + 0 * k}, index=months)
cod = tot * pd.Series({'A': 0.3, 'B': 0.05, 'C': 0.1})
tot = write_and_read(tot, 'made_up_total_a.csv'); cod = write_and_read(cod, 'made_up_coders_a.csv')
e, Z = L.counterfactual(cod, tot, post)
check('a1 homothetic industries give Z equal to coder employment', np.allclose(e.values, Z.values, rtol=1e-12))
r = L.break_regression(1200 * (np.log(e) - np.log(Z)), post)
check('a2 homothetic industries give a zero post-trend coefficient', abs(r.params['post_trend']) < 1e-8)

# (b) planted noiseless break: one industry, non-coders flat (z = 0), log coders piecewise linear
b0, b1, b2, b3 = 0.2, 0.004, 0.01, -0.0025
t = np.array([p.ordinal for p in months], float); P = (months >= post).astype(float)
lne = 8 + b1 * t + b2 * P + b3 * P * t
cod = pd.DataFrame({'A': np.exp(lne)}, index=months)
tot = cod + 5000.0
cod = write_and_read(cod, 'made_up_coders_b.csv'); tot = write_and_read(tot, 'made_up_total_b.csv')
e, Z = L.counterfactual(cod, tot, post)
r = L.break_regression(1200 * (np.log(e) - np.log(Z)), post)
check('b1 planted post-trend recovered exactly', abs(r.params['post_trend'] - 1200 * b3) < 1e-7)
check('b2 planted trend recovered exactly', abs(r.params['trend'] - 1200 * b1) < 1e-7)
r5 = L.break_regression(1200 * np.log(e), post)
check('b3 equation 1 recovers the same break', abs(r5.params['post_trend'] - 1200 * b3) < 1e-7)

# (c) leave-one-out differs from total growth when coders drive an industry's growth
cod = pd.DataFrame({'A': 100 * 1.02 ** k, 'B': 50.0 + 0 * k}, index=months)
tot = cod + pd.DataFrame({'A': 100.0 + 0 * k, 'B': 400 * 1.001 ** k}, index=months)
_, Zl = L.counterfactual(cod, tot, post, leave_one_out=True)
_, Zt = L.counterfactual(cod, tot, post, leave_one_out=False)
check('c1 leave-one-out and total growth give different counterfactuals', not np.allclose(Zl.values, Zt.values))
check('c2 both counterfactuals equal coder employment in the normalization month', np.isclose(Zl[post], cod.sum(axis=1)[post]) and np.isclose(Zt[post], cod.sum(axis=1)[post]))

# (c3) an industry with zero employment in some months does not break the counterfactual
cod = pd.DataFrame({'A': 100.0 + 0 * k, 'B': np.where(k % 7 == 3, 0.0, 2.0)}, index=months)
tot = cod + pd.DataFrame({'A': 300.0 + 0 * k, 'B': np.where(k % 7 == 3, 0.0, 1.0)}, index=months)
e3, Z3 = L.counterfactual(cod, tot, post)
check('c3 zero-employment cells leave the counterfactual finite', bool(np.isfinite(Z3.values).all()))

# (d) a missing month is the mean of its neighbours
p = pd.DataFrame({'x': [1.0, 3.0, 9.0], 'y': [2.0, 4.0, 6.0]}, index=pd.PeriodIndex(['2025-08', '2025-09', '2025-11'], freq='M'))
q = L.interpolate_missing_months(p)
check('d1 October filled with the mean of September and November', len(q) == 4 and q.loc[pd.Period('2025-10', 'M'), 'x'] == 6.0 and q.loc[pd.Period('2025-10', 'M'), 'y'] == 5.0)

# (e) lumping: an industry below the threshold in any one month goes to its group's misc cell
cnt = pd.DataFrame({'i1': [12, 15, 30], 'i2': [12, 9, 30], 'i3': [50, 50, 50]})
lm = L.lump_small(cnt, {'i1': 'G', 'i2': 'G', 'i3': 'H'}, 10)
check('e1 lumping rule', lm == {'i1': 'i1', 'i2': 'misc: G', 'i3': 'i3'})
check('e2 threshold zero lumps nothing', all(k == v for k, v in L.lump_small(cnt, {'i1': 'G', 'i2': 'G', 'i3': 'H'}, 0).items()))

# (f) occupation grouping
g = L.occ2010_of([1105, 1106, 1007, 1010], '1100=1105')
g2 = L.occ2010_of([1105, 1106], '1100=1105+1106')
check('f1 occupation groups of Table 1', list(g) == [1100, 1000, 1000, 1010] and list(g2) == [1100, 1100])

# (g) fixed-width extraction on a made-up file: two employed persons, one not employed, one child record
ex = importlib.import_module('02_extract')
def rec(month, year, ptype, pemlr, wf, wc, ind, occ):
    s = [' '] * 1000
    def put(a, b, val):
        val = str(val).rjust(b - a + 1)
        s[a - 1:b] = list(val)
    put(16, 17, month); put(18, 21, year); put(122, 123, 40); put(161, 162, ptype); put(180, 181, pemlr)
    put(613, 622, wf); put(846, 855, wc); put(856, 859, ind); put(860, 863, occ)
    return ''.join(s)
lines = [HEADER, rec(3, 2016, 2, 1, 12345678, 22222222, 7380, 1020), rec(3, 2016, 2, 2, 10000, 20000, 770, 6230),
         rec(3, 2016, 2, 4, 30000, 30000, 770, 6230), rec(3, 2016, 1, -1, 40000, 0, 0, 0)]
p = os.path.join(T, 'made_up_cps.dat.gz')
with gzip.open(p, 'wt') as f: f.write('\n'.join(lines) + '\n')
d = ex.read_month(p)
check('g1 extraction keeps employed adult civilians only', len(d) == 2)
check('g2 extraction reads codes and implied decimals', list(d.ind) == [7380, 770] and list(d.occ) == [1020, 6230]
      and abs(d.wt_final.iloc[0] - 1234.5678) < 1e-9 and abs(d.wt_comp.iloc[1] - 2.0) < 1e-12)

with open(os.path.join(T, 'RESULT.txt'), 'w') as f:
    f.write('Tests on made-up inputs (MADE UP, FOR EXECUTION ONLY); no numbers reported.\n')
    for n, s in results: f.write(f'{s}\t{n}\n')
    f.write(('ALL PASSED' if all(s == 'passed' for _, s in results) else 'SOME FAILED') + '\n')
print(open(os.path.join(T, 'RESULT.txt')).read())
