import csv, json, re, sys, os, urllib.request, urllib.parse, concurrent.futures as cf
D = sys.argv[1]; OUT = sys.argv[2]
P = lambda f: os.path.join(D, f)
BORO = {'BK':'Brooklyn','BX':'Bronx','NY':'Manhattan','QN':'Queens','SI':'Staten Island'}

# ---------- hours parser ----------
DAYS = ['MON','TUE','WED','THU','FRI','SAT','SUN']
AB = {'M':'MON','MO':'MON','TU':'TUE','T':'TUE','W':'WED','WE':'WED','TH':'THU','F':'FRI','FR':'FRI','SA':'SAT','SU':'SUN'}
def dnorm(t):
    t = re.sub(r'[^A-Z]', '', t.upper())
    t = AB.get(t, t[:3])
    return DAYS.index(t) if t in DAYS else None
def parse_days(g):
    wk = None
    m = re.search(r'\(([^)]*)\)', g)
    if m:
        nums = [int(x) for x in re.findall(r'\d', m.group(1))]
        if nums and set(nums) != {1,2,3,4}: wk = sorted(set(nums))
        g = g[:m.start()] + g[m.end():]
    m2 = re.search(r'(\d)(ST|ND|RD|TH)\s*([A-Z]+)', g)
    if m2:
        wk = [int(m2.group(1))]; g = g[:m2.start()] + m2.group(3) + g[m2.end():]
    out = []
    for part in re.split(r'[,&]', g):
        part = part.strip()
        if not part: continue
        if '-' in part:
            a, b = part.split('-', 1); a, b = dnorm(a), dnorm(b)
            if a is None or b is None: continue
            i = a
            while True:
                out.append(i)
                if i == b: break
                i = (i + 1) % 7
        else:
            d = dnorm(part)
            if d is not None: out.append(d)
    return out, wk
def tparse(s):
    s = s.strip().upper().replace(' ', '').replace(':.', ':').lstrip(':')
    m = re.match(r'(\d{1,2})(?::?(\d{1,2}))?(A|P)?M?', s)
    if not m: return None, None
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if mi in (3,) and len(m.group(2) or '') == 1: mi = 30
    return h * 60 + mi, ap
def to24(v, ap):
    h = v // 60
    if ap == 'P' and h < 12: v += 720
    if ap == 'A' and h == 12: v -= 720
    return v
def parse_range(r):
    if '-' not in r: return None
    a, b = r.split('-', 1)
    sa, apa = tparse(a); sb, apb = tparse(b)
    if sa is None or sb is None: return None
    e = to24(sb, apb or 'P')
    s = to24(sa, apa) if apa else to24(sa, apb or 'P')
    if not apa and s > e: s = to24(sa, 'A')
    if s >= e or e > 24 * 60: return None
    return s, e
def parse_hours(raw):
    txt = (raw or '').upper().replace('THUR', 'THU').replace('TUES', 'TUE').replace('WEDS', 'WED')
    txt = re.sub(r'\(SR ONLY\)|\(SENIORS?\)', '', txt)
    m = re.search(r'(?<![\d(])\d{1,2}(:\d|\s*[AP]M?(?![A-Z])|\s*-)', re.sub(r'\([^)]*\)', lambda x: ' ' * len(x.group(0)), txt))
    if not m: return []
    dpart, tpart = txt[:m.start()], txt[m.start():]
    tpart = re.sub(r'\(.*', '', tpart)
    dgroups = [g for g in dpart.split('/') if g.strip()]
    tgroups = [t for t in tpart.split('/') if t.strip()]
    slots = []
    for i, g in enumerate(dgroups):
        ds, wk = parse_days(g)
        tg = tgroups[min(i, len(tgroups) - 1)] if tgroups else ''
        for rng in re.split(r'&|,| AND ', tg):
            pr = parse_range(rng)
            if pr:
                for d in ds: slots.append([d, pr[0], pr[1], wk])
    return slots

# ---------- pantries ----------
rows = list(csv.DictReader(open(P('efap.csv'), encoding='utf-8', errors='replace')))
rows = [r for r in rows if r.get('DISTBORO') in BORO]
geo = json.load(open(P('efap.geojson')))
norm = lambda a: re.sub(r'\s+', ' ', re.sub(r'[^A-Z0-9 ]', '', (a or '').upper())).strip()
gidx = {}
for f in geo['features']:
    p = f['properties']
    if p.get('coords'):
        lon, lat = map(float, p['coords'].split(','))
        gidx[(norm(p['ADDRESS']), str(p['ZIP CODE'])[:5])] = (lon, lat, p)
cache_f = P('geocode.json')
cache = json.load(open(cache_f)) if os.path.exists(cache_f) else {}
def gs(q):
    if q in cache: return q, cache[q]
    url = 'https://geosearch.planninglabs.nyc/v2/search?size=1&text=' + urllib.parse.quote(q)
    try:
        d = json.load(urllib.request.urlopen(url, timeout=20))
        c = d['features'][0]['geometry']['coordinates'] if d['features'] else None
    except Exception: c = None
    return q, c
need = []
for r in rows:
    k = (norm(r['DISTADD']), r['DISTZIP'][:5])
    if k not in gidx: need.append(f"{r['DISTADD']}, {BORO[r['DISTBORO']]}, NY {r['DISTZIP']}")
with cf.ThreadPoolExecutor(8) as ex:
    for q, c in ex.map(gs, need): cache[q] = c
json.dump(cache, open(cache_f, 'w'))

TYPES = {'FP':'Food pantry','FPH':'Food pantry (HIV)','FPK':'Food pantry (kosher)','FPM':'Mobile pantry','FPV':'Food pantry','SK':'Soup kitchen','SKK':'Soup kitchen (kosher)','SKM':'Mobile soup kitchen'}
pantries, unparsed, ungeo = [], 0, 0
for r in rows:
    k = (norm(r['DISTADD']), r['DISTZIP'][:5])
    if k in gidx: lon, lat, _ = gidx[k]
    else:
        c = cache.get(f"{r['DISTADD']}, {BORO[r['DISTBORO']]}, NY {r['DISTZIP']}")
        if not c: ungeo += 1; continue
        lon, lat = c
    sl = parse_hours(r['DAYS'])
    if not sl: unparsed += 1
    pantries.append(dict(id=r['ID'], t=r['TYPE'].strip(), tl=TYPES.get(r['TYPE'].strip(), r['TYPE']), n=r['PROGRAM'].strip().title(),
        ph=r['PHONE'].strip(), a=r['DISTADD'].strip().title(), b=BORO[r['DISTBORO']], z=r['DISTZIP'][:5], h=r['DAYS'].strip(),
        s=sl, lon=round(lon, 5), lat=round(lat, 5)))

# ---------- extra sites not on the city list (public listings) ----------
EXTRA = [
 dict(id='LP-BX', t='FP', tl='Food pantry', n="Louise's Pantry (Nazareth Housing)", ph='646-713-2732', a='406 E 184th St', b='Bronx', z='10458', h='WED 7-9:30AM', src='foodpantries.org listing; not on the city list'),
 dict(id='LP-MN', t='FP', tl='Food pantry', n="Louise's Pantry (Nazareth Housing)", ph='646-713-2681', a='206 E 4th St', b='Manhattan', z='10009', h='WED 8:30-9:30AM', src='NYC Food Policy Center listing (another listing says Tuesday); not on the city list'),
]
for e in EXTRA:
    q, c = gs(f"{e['a']}, {e['b']}, NY {e['z']}")
    cache[q] = c
    e['lon'], e['lat'] = round(c[0], 5), round(c[1], 5)
    e['s'] = parse_hours(e['h']); e['ext'] = e.pop('src')
    pantries.append(e)
json.dump(cache, open(cache_f, 'w'))

# ---------- NTAs ----------
nta = json.load(open(P('nta.geojson')))
def pip(x, y, ring):
    c = False; j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]; xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-15) + xi: c = not c
        j = i
    return c
def dp(pts, eps):
    if len(pts) < 3: return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1; L = (dx * dx + dy * dy) ** .5 or 1e-12
    dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / L
        if d > dmax: dmax, idx = d, i
    if dmax > eps: return dp(pts[:idx + 1], eps)[:-1] + dp(pts[idx:], eps)
    return [pts[0], pts[-1]]
X0, X1, Y0, Y1 = -74.26, -73.69, 40.49, 40.92
K = 1000 / (X1 - X0) * 0.758  # cos(lat) aspect
W = round((X1 - X0) * K); H = round((Y1 - Y0) * 1000 / (X1 - X0))
proj = lambda lon, lat: (round((lon - X0) * K, 1), round((Y1 - lat) * 1000 / (X1 - X0), 1))
gap = {}
for r in json.load(open(P('gap.json'))):
    gap.setdefault(r['nta'], {})[r['year']] = r
LATEST = max(y for gg in gap.values() for y in gg)
ntas = []
for f in nta['features']:
    p = f['properties']; code = p['nta2020']
    polys = f['geometry']['coordinates'] if f['geometry']['type'] == 'MultiPolygon' else [f['geometry']['coordinates']]
    path = []
    for poly in polys:
        ring = poly[0]
        if len(ring) < 8 and len(polys) > 1: continue
        pts = [proj(*c) for c in ring[:-1]]
        if len(pts) < 4: continue
        m = max(range(len(pts)), key=lambda i: (pts[i][0]-pts[0][0])**2 + (pts[i][1]-pts[0][1])**2)
        s = dp(pts[:m+1], 0.5)[:-1] + dp(pts[m:] + [pts[0]], 0.5)[:-1]
        if len(s) < 4: continue
        path.append('M' + 'L'.join(f'{x:g},{y:g}' for x, y in s) + 'Z')
    g = gap.get(code, {})
    g25 = g.get(LATEST)
    ntas.append(dict(c=code, n=p['ntaname'], b=p['boroname'], p=''.join(path), rings=[poly[0] for poly in polys],
        gap=round(float(g25['supply_gap_lbs'])) if g25 else None,
        fi=round(float(g25['food_insecure_percentage']) * 100, 1) if g25 else None,
        un=round(float(g25['unemployment_rate']) * 100, 1) if g25 else None,
        vu=round(float(g25['vulnerable_population']), 3) if g25 else None,
        ws=round(float(g25['weighted_score']), 2) if g25 else None,
        rk=int(g25['rank']) if g25 else None,
        hist={y: round(float(v['supply_gap_lbs'])) for y, v in sorted(g.items())}))
for pn in pantries:
    pn['x'], pn['y'] = proj(pn['lon'], pn['lat'])
    pn['nta'] = None
    for n in ntas:
        if any(pip(pn['lon'], pn['lat'], r) for r in n['rings']): pn['nta'] = n['c']; break
for n in ntas: del n['rings']
cfc = sorted([dict(q=r['report_start_date'][:7], f='p' if 'Pantr' in r['facility'] else 'k', v=int(r['number'].replace(',', ''))) for r in json.load(open(P('cfc.json'))) if r['number'].replace(',', '').isdigit()], key=lambda r: r['q'])
import datetime
YL = datetime.date.today().year - 1
YR = f"inspection_date between '{YL}-01-01' and '{YL}-12-31T23:59:59'"
def soql(q):
    return json.load(urllib.request.urlopen('https://data.cityofnewyork.us/resource/43nn-pn8j.json?' + urllib.parse.urlencode(q), timeout=60))
dh = dict(
  f05_year=soql({'$select':'date_extract_y(inspection_date) as y,count(*) as n','$where':"violation_code='05F' AND inspection_date>='2022-01-01'",'$group':'y','$order':'y'}),
  f05_boro=soql({'$select':'boro,count(distinct camis) as places','$where':"violation_code='05F' AND " + YR,'$group':'boro'}),
  g02_boro=soql({'$select':'boro,count(distinct camis) as places','$where':"violation_code='02G' AND " + YR,'$group':'boro'}),
  insp_boro=soql({'$select':'boro,count(distinct camis) as places','$where':YR,'$group':'boro'}),
  last=soql({'$select':'max(inspection_date) as d'})[0]['d'][:10], year=YL)
data = dict(W=W, H=H, dh=dh, snap=datetime.date.today().isoformat(), gapYear=LATEST, ntas=ntas, pantries=pantries, cfc=cfc,
    meta=dict(pantry_src='NYC Council food_insecurity repo, EFAP site list (Nov 4, 2024)', gap_src='NYC Open Data 4kc9-zrs2 Emergency Food Supply Gap (2025)', nta_src='NYC Open Data 9nt8-h7nd 2020 NTAs', cfc_src='NYC Open Data mpqk-skis Community Food Connection', dh_src='NYC Open Data 43nn-pn8j DOHMH Restaurant Inspection Results (violations 05F and 02G)', lp_src="Louise's Pantry addresses and hours from public listings (foodpantries.org, NYC Food Policy Center); not on the city's site list"))
json.dump(data, open(OUT, 'w'), separators=(',', ':'))
print('pantries', len(pantries), 'ungeocoded', ungeo, 'unparsed hours', unparsed, 'no nta', sum(1 for p in pantries if not p['nta']), 'bytes', os.path.getsize(OUT), 'WH', W, H)
