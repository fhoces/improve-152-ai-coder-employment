"""Fetch the public inputs of the row 152 build: CPS basic monthly public-use files (Census Bureau),
their record layouts, and the crosswalks. Writes inputs/SOURCES.tsv (file, address, date, sha256).
Skips a file already present with a recorded hash. Usage: python3 code/01_fetch.py [cps|layouts|xwalk|all]"""
import hashlib, os, sys, time, urllib.request, datetime
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(W, 'inputs', 'SOURCES.tsv')
UA = {'User-Agent': 'census-improve-script'}
BASE = 'https://www2.census.gov/programs-surveys/cps/datasets/{y}/basic/'
MON = ['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec']

def recorded():
    if not os.path.exists(SRC): return {}
    return {l.split('\t')[0]: l for l in open(SRC).read().splitlines()[1:]}

def get(url, rel):
    rec = recorded()
    dest = os.path.join(W, 'inputs', rel)
    if rel in rec and os.path.exists(dest): return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
                data = r.read()
            break
        except Exception as e:
            print('retry', url, e, flush=True); time.sleep(5)
    else:
        print('FAILED', url, flush=True); return
    if data[:2] not in (b'\x1f\x8b', b'PK') and rel.startswith('cps/'):
        print('NOT DATA (likely a rejection page)', url, flush=True); return
    open(dest, 'wb').write(data)
    h = hashlib.sha256(data).hexdigest()
    new = not os.path.exists(SRC)
    with open(SRC, 'a') as f:
        if new: f.write('file\taddress\tdate\tsha256\n')
        f.write(f'{rel}\t{url}\t{datetime.date.today()}\t{h}\n')
    print('ok', rel, len(data), flush=True)

LAYOUTS = [(2014, 'January_2014_Record_Layout.txt'), (2015, 'January_2015_Record_Layout.txt'),
           (2017, 'January_2017_Record_Layout.txt'),
           (2020, '2020_Basic_CPS_Public_Use_Record_Layout_plus_IO_Code_list.txt'),
           (2021, '2021_Basic_CPS_Public_Use_Record_Layout_plus_IO_Code_list.txt'),
           (2022, '2022_Basic_CPS_Public_Use_Record_Layout_plus_IO_Code_list.txt'),
           (2023, '2023_Basic_CPS_Public_Use_Record_Layout_plus_IO_Code_list.txt'),
           (2024, '2024_Basic_CPS_Public_Use_Record_Layout_plus_IO_Code_list.txt'),
           (2024, 'May_2024_Basic_CPS_Public_Use_Record_Layout.txt'),
           (2025, '2025_Basic_CPS_Public_Use_Record_Layout_plus_IO_Code_list.txt'),
           (2026, '2026_Basic_CPS_Public_Use_Record_Layout_plus_IO_Code_list.txt')]

def months():
    for y in range(2014, 2027):
        for m in range(1, 13):
            if (y, m) > (2026, 1): return
            if (y, m) == (2025, 10): continue  # not collected (paper, line 387)
            yield y, m

what = sys.argv[1] if len(sys.argv) > 1 else 'all'
if what in ('layouts', 'all'):
    for y, f in LAYOUTS: get(BASE.format(y=y) + f, 'layouts/' + f)
if what in ('cps', 'all'):
    for y, m in months():
        f = f'{MON[m-1]}{y%100:02d}pub.dat.gz'
        get(BASE.format(y=y) + f, 'cps/' + f)

XW = ['https://cps.ipums.org/cps/resources/occupation_and_industry/occ2010/cps_2020-on-occ2010-xwalk.xlsx',
      'https://www2.census.gov/programs-surveys/demo/guidance/industry-occupation/2017-industry-code-list-with-crosswalk.xlsx',
      'https://www2.census.gov/programs-surveys/demo/guidance/industry-occupation/2022-Census-Industry-Code-List-with-Crosswalk.xlsx',
      'https://www2.census.gov/programs-surveys/demo/guidance/industry-occupation/2018-occupation-code-list-and-crosswalk.xlsx']
if what in ('xwalk', 'all'):
    for u in XW: get(u, 'xwalk/' + u.rsplit('/', 1)[1])
