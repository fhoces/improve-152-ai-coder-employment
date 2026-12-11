"""Functions of the row 152 build (Crane and Soto, FEDS 2026-018), written from the paper.
Every function takes plain pandas objects so that the tests in test/ can call them on made-up panels."""
import numpy as np, pandas as pd
import statsmodels.api as sm

# Table 1 of the paper (TXT lines 292 to 378): occ2010 codes above the 2.76 line.
CODER_OCC2010 = [1010, 1020, 1100, 1060, 7900, 5920, 1760, 1240, 1700, 1000]
# Aggregates of Table 1 that the 2010 Census scheme splits (choice in out/choices.tsv, fixed on gate 1).
GROUPS = {'1100=1105': {1000: [1005, 1006, 1007, 1030, 1106, 1107], 1100: [1105]},
          '1100=1105+1106': {1000: [1005, 1006, 1007, 1030, 1107], 1100: [1105, 1106]}}

def occ2010_of(code2010, grouping):
    """2010 Census occupation code -> occ2010 group code used in Table 1."""
    m = {}
    for g, members in GROUPS[grouping].items():
        for c in members: m[c] = g
    return pd.Series(code2010).map(lambda c: m.get(c, c)).values

# Census industry code ranges (2017 list, sector headings) -> supersector for the lumping rule.
SUPERSECTOR = [(170, 490, 'Natural resources and mining'), (570, 690, 'Trade, transportation, utilities'),
               (770, 770, 'Construction'), (1070, 3990, 'Manufacturing'),
               (4070, 6390, 'Trade, transportation, utilities'), (6470, 6780, 'Information'),
               (6870, 7190, 'Financial activities'), (7270, 7790, 'Professional and business services'),
               (7860, 8470, 'Education and health'), (8560, 8690, 'Leisure and hospitality'),
               (8770, 9290, 'Other services'), (9370, 9590, 'Public administration'), (9670, 9920, 'Military or other')]
SECTOR = [(170, 290, 'Agriculture'), (370, 490, 'Mining'), (570, 690, 'Utilities'), (770, 770, 'Construction'),
          (1070, 3990, 'Manufacturing'), (4070, 4590, 'Wholesale'), (4670, 5791, 'Retail'),
          (6070, 6390, 'Transportation'), (6470, 6780, 'Information'), (6870, 7190, 'Finance'),
          (7270, 7790, 'Professional and business'), (7860, 8470, 'Education and health'),
          (8560, 8690, 'Leisure and hospitality'), (8770, 9290, 'Other services'), (9370, 9590, 'Public administration'),
          (9670, 9920, 'Military or other')]

def group_of_code(code, table):
    for a, b, name in table:
        if a <= code <= b: return name
    return 'Unclassified'

def lump_small(counts, groups_of_industry, threshold):
    """counts: DataFrame months x industries of unweighted respondents. An industry with fewer than
    `threshold` respondents in any month is replaced by 'misc: <group>' (paper footnote 15)."""
    small = counts.min(axis=0) < threshold
    return {i: ('misc: ' + groups_of_industry[i]) if small[i] else i for i in counts.columns}

def interpolate_missing_months(panel):
    """panel: DataFrame indexed by monthly Period (complete range expected), columns = cells.
    Rows that are entirely missing are filled with the mean of the months before and after (paper line 387)."""
    full = pd.period_range(panel.index.min(), panel.index.max(), freq='M')
    p = panel.reindex(full)
    for t in full[p.isna().all(axis=1)]:
        p.loc[t] = (p.loc[t - 1] + p.loc[t + 1]) / 2
    return p

def counterfactual(coders, total, norm_month, leave_one_out=True):
    """Equations 5 and 6. coders, total: DataFrames months x industries (weighted employment).
    z_t = sum_i s_(i,t-1) g_(i,-o,t), s = coders' industry shares, g = growth of non-coder (leave-one-out)
    or total employment in industry i. Z = cumulated product, scaled to coder employment in norm_month."""
    e = coders.sum(axis=1)
    s = coders.div(e, axis=0).shift(1)
    base = (total - coders) if leave_one_out else total
    g = base / base.shift(1) - 1
    terms = (s * g).replace([np.inf, -np.inf], np.nan)
    # a term whose growth is undefined (zero employment in t-1) is left out of the sum, as a sum over
    # non-missing values would do; with the 10-respondent rule no such term occurs
    z = terms.sum(axis=1, min_count=1)
    z.iloc[1:] = z.iloc[1:].fillna(0.0)
    Z = (1 + z.iloc[1:]).cumprod()
    Z = pd.concat([pd.Series([1.0], index=[e.index[0]]), Z])
    Z = Z * e.loc[norm_month] / Z.loc[norm_month]
    return e, Z

def break_regression(y, post_start, maxlags=16):
    """Equation 1 or 2: y on a constant, post, t, post*t; Newey-West (Bartlett) with `maxlags` lags and the
    n/(n-k) correction. y: Series indexed by monthly Period. Returns the fitted statsmodels result."""
    t = np.array([p.ordinal for p in y.index], dtype=float)
    post = np.array([p >= post_start for p in y.index], dtype=float)
    X = pd.DataFrame({'const': 1.0, 'post': post, 'trend': t, 'post_trend': post * t}, index=y.index)
    return sm.OLS(y.values, X).fit(cov_type='HAC', cov_kwds={'maxlags': maxlags, 'use_correction': True})
