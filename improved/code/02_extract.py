"""Extract employed persons from the CPS basic monthly public-use files (fixed width).
Positions are the same in every record layout of January 2014 to 2026 (checked in inputs/layouts/):
HRMONTH 16-17, HRYEAR4 18-21, PRTAGE 122-123, PRPERTYP 161-162, PEMLR 180-181, PWSSWGT 613-622 (4 decimals),
PWCMPWGT 846-855 (4 decimals), PEIO1ICD 856-859 (industry), PEIO1OCD 860-863 (occupation).
Keeps PRPERTYP = 2 (adult civilian) and PEMLR = 1 or 2 (employed). Output out/cps_employed.parquet.
Usage: python3 code/02_extract.py [dir_of_dat_gz] [output]"""
import gzip, os, sys, glob
import numpy as np, pandas as pd
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(W, 'inputs', 'cps')
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(W, 'out', 'cps_employed.parquet')
F = {'month': (16, 17), 'year': (18, 21), 'age': (122, 123), 'perstype': (161, 162), 'pemlr': (180, 181),
     'wt_final': (613, 622), 'wt_comp': (846, 855), 'ind': (856, 859), 'occ': (860, 863)}

def read_month(path):
    recs = []
    with open(path, 'rb') as raw:
        magic = raw.read(2)
    if magic == b'PK':  # some files named .dat.gz on the Census server are zip archives with one member
        import zipfile, io
        z = zipfile.ZipFile(path)
        names = [n for n in z.namelist() if not n.endswith('/')]
        assert len(names) == 1, names
        fh = io.TextIOWrapper(z.open(names[0]), encoding='latin-1')
    else:
        fh = gzip.open(path, 'rt', encoding='latin-1')
    with fh:
        for line in fh:
            if len(line.rstrip('\n')) < 863: continue
            if line[160:162].strip() != '2': continue
            if line[179:181].strip() not in ('1', '2'): continue
            recs.append(tuple(line[a-1:b] for a, b in F.values()))
    d = pd.DataFrame(recs, columns=list(F))
    for c in d: d[c] = pd.to_numeric(d[c].str.strip(), errors='coerce')
    d['wt_final'] /= 1e4; d['wt_comp'] /= 1e4
    return d

if __name__ == '__main__':
    parts, rep = [], []
    for p in sorted(glob.glob(os.path.join(src, '*pub.dat.gz')) + glob.glob(os.path.join(src, '*pub.zip'))):
        d = read_month(p)
        ym = d[['year', 'month']].drop_duplicates()
        assert len(ym) == 1, (p, ym)
        rep.append((os.path.basename(p), int(ym.year.iloc[0]), int(ym.month.iloc[0]), len(d), d.wt_final.sum(), d.wt_comp.sum()))
        parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    for c in ['month', 'year', 'age', 'perstype', 'pemlr', 'ind', 'occ']: df[c] = df[c].astype('int32')
    df.to_parquet(out, index=False)
    r = pd.DataFrame(rep, columns=['file', 'year', 'month', 'n_employed', 'emp_final_wt', 'emp_comp_wt']).sort_values(['year', 'month'])
    r.to_csv(out.replace('.parquet', '_months.csv'), index=False)
    print(r.to_string())
