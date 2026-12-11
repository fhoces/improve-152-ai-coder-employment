"""Collect every out/run_<tag>.json into out/diagnostics.csv (one line per variant)."""
import json, glob, os
import pandas as pd
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for f in sorted(glob.glob(os.path.join(W, 'out', 'run_*.json'))):
    r = json.load(open(f)); s = r['switches']; t = r['table6_col1']
    rows.append(dict(tag=s['tag'], weight=s['weight'], grouping=s['grouping'], threshold=s['threshold'], lump=s['lump'],
                     growth=s['growth'], start=s['start'], end=s['end'], threshold_months=s['threshold_months'],
                     gate1_total=r['gate1_total'], t6_trend=round(t['trend'], 3), t6_post_trend=round(t['post_trend'], 3),
                     t6_se_post=round(t['se_post_trend'], 3), nobs=t['nobs'], lumped_components=r['n_lumped_components']))
pd.DataFrame(rows).to_csv(os.path.join(W, 'out', 'diagnostics.csv'), index=False)
