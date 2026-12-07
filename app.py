import csv, io, json, math, os
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)
OMS_PM25 = 15.0  # limite OMS 2021 para média de 24 h (µg/m³)
C_DATE = ['data_hora_gmt', 'datahora', 'data_hora', 'datetime', 'timestamp', 'date', 'data', 'time']
C_LAT = ['lat', 'latitude']
C_LON = ['lon', 'long', 'lng', 'longitude']
C_PM = ['pm2_5_reanalise', 'pm25', 'pm2.5', 'pm2_5', 'pm_2_5', 'mp25', 'mp2.5', 'concentracao', 'value', 'valor']

def read_rows(f):
    name = (f.filename or '').lower()
    raw = f.read()
    try: text = raw.decode('utf-8-sig')
    except UnicodeDecodeError: text = raw.decode('latin-1')
    if name.endswith(('.geojson', '.json')):
        rows = []
        for ft in json.loads(text).get('features', []):
            p = {k.lower(): v for k, v in (ft.get('properties') or {}).items()}
            g = ft.get('geometry') or {}
            if g.get('type') == 'Point':
                p['lon'], p['lat'] = g['coordinates'][:2]
            rows.append(p)
        return rows
    head = text[:2000]
    d = ';' if head.count(';') > head.count(',') else ','
    return [{(k or '').strip().lower(): v for k, v in r.items()}
            for r in csv.DictReader(io.StringIO(text), delimiter=d)]

def pick(rows, cands):
    cols = rows[0].keys() if rows else []
    for c in cands:
        if c in cols: return c
    return None

def num(x):
    try: return float(str(x).replace(',', '.'))
    except Exception: return None

def day(s):
    s = str(s).strip()
    for fmt, n in (('%Y-%m-%d', 10), ('%Y/%m/%d', 10), ('%d/%m/%Y', 10)):
        try: return datetime.strptime(s[:n], fmt).date()
        except Exception: pass
    return None

def pearson(a, b):
    n = len(a)
    if n < 3: return None
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    if sa == 0 or sb == 0: return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)

def ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r

def corr_lag(days, fires, pm, lag):
    a, b = [], []
    for d in days:
        d2 = d + timedelta(days=lag)
        if d2 in pm: a.append(fires.get(d, 0)); b.append(pm[d2])
    r = pearson(a, b); s = pearson(ranks(a), ranks(b)) if a else None
    t = r * math.sqrt((len(a) - 2) / (1 - r * r)) if r is not None and abs(r) < 1 and len(a) > 2 else None
    return {'lag': lag, 'n': len(a), 'pearson': r, 'spearman': s, 'signif': bool(t is not None and abs(t) >= 2)}

def analyze(pm_rows, fire_rows, name, muni='', start=None, end=None):
    if not pm_rows or not fire_rows: raise ValueError('Arquivo vazio.')
    if muni:
        import unicodedata
        nz = lambda t: unicodedata.normalize('NFD', str(t)).encode('ascii', 'ignore').decode().lower().strip()
        def filt(rows):
            mc = pick(rows, ['municipio'])
            return [r for r in rows if nz(muni) in nz(r.get(mc, ''))] if mc else rows
        fire_rows, pm_rows = filt(fire_rows), filt(pm_rows)
        if not fire_rows or not pm_rows: raise ValueError('Município não encontrado nos arquivos.')
    dc, pc = pick(pm_rows, C_DATE), pick(pm_rows, C_PM)
    fd = pick(fire_rows, C_DATE)
    if not (dc and pc and fd): raise ValueError(f'Colunas não encontradas. PM: data={dc}, pm2.5={pc}; focos: data={fd}.')
    pm_by, fires = {}, {}
    for r in pm_rows:
        d, v = day(r.get(dc)), num(r.get(pc))
        if d and v is not None and v >= 0: pm_by.setdefault(d, []).append(v)
    pm = {d: sum(v) / len(v) for d, v in pm_by.items()}
    for r in fire_rows:
        d = day(r.get(fd))
        if d: fires[d] = fires.get(d, 0) + 1
    if not pm or not fires: raise ValueError('Sem datas válidas.')
    d0, d1 = min(min(pm), min(fires)), max(max(pm), max(fires))
    p = lambda x: datetime.strptime(x, '%Y-%m-%d').date()
    if start: d0 = max(d0, p(start))
    if end: d1 = min(d1, p(end))
    if d1 < d0: raise ValueError('Os arquivos não têm período em comum.')
    days = [d0 + timedelta(days=i) for i in range((d1 - d0).days + 1)]
    lags = [corr_lag(days, fires, pm, L) for L in (0, 1, 2)]
    best = max(lags, key=lambda x: -2 if x['pearson'] is None else x['pearson'])
    pm_vals = [pm[d] for d in days if d in pm]
    if not pm_vals: raise ValueError('Sem PM2.5 no período analisado.')
    pm_score = 100 * sum(v > OMS_PM25 for v in pm_vals) / len(pm_vals)   # % dias acima do limite OMS
    fire_score = 100 * sum(1 for d in days if fires.get(d, 0) > 0) / len(days)  # % dias com focos
    icfp = 0.5 * pm_score + 0.5 * fire_score
    cls = 'Baixa' if icfp < 25 else 'Moderada' if icfp < 50 else 'Alta' if icfp < 75 else 'Crítica'
    pts = lambda rows: [[la, lo, v] for r in rows[:3000]
                        for la, lo, v in [(num(r.get(pick(rows, C_LAT))), num(r.get(pick(rows, C_LON))), num(r.get(pc)) if rows is pm_rows else 1)]
                        if la is not None and lo is not None]
    fp, pp = pts(fire_rows), pts(pm_rows)
    if not pp and fp:  # SISAM municipal não tem coordenadas: marcador no centro dos focos
        pp = [[sum(p[0] for p in fp) / len(fp), sum(p[1] for p in fp) / len(fp), round(sum(pm_vals) / len(pm_vals), 1)]]
    return {'name': name, 'days': [d.isoformat() for d in days],
            'pm': [round(pm[d], 1) if d in pm else None for d in days],
            'fires': [fires.get(d, 0) for d in days],
            'fire_points': fp, 'pm_points': pp,
            'lags': lags, 'best': best, 'total_fires': sum(fires.get(d, 0) for d in days),
            'pm_mean': sum(pm_vals) / len(pm_vals), 'pm_max': max(pm_vals),
            'pm_score': pm_score, 'fire_score': fire_score, 'icfp': icfp, 'class': cls}

@app.route('/')
def index(): return render_template('index.html')

@app.route('/api/analyze', methods=['POST'])
def api_analyze():
    try:
        j = request.get_json(force=True)
        return jsonify(analyze(j['pm_rows'], j['fire_rows'], j.get('name') or 'Região', '', j.get('start'), j.get('end')))
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/example/<key>')
def api_example(key):
    base = os.path.join(os.path.dirname(__file__), 'data')
    class F:  # imita arquivo enviado
        def __init__(s, p): s.filename, s._p = p, os.path.join(base, p)
        def read(s): return open(s._p, 'rb').read()
    try:
        return jsonify(analyze(read_rows(F(f'pm25_{key}.csv')), read_rows(F(f'focos_{key}.csv')), key.replace('_', ' ').title()))
    except Exception as e:
        return jsonify({'error': str(e)}), 400

if __name__ == '__main__':
    app.run(debug=True)
