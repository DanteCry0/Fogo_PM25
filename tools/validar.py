"""Validação independente (pandas + scipy) dos números do app.
Uso: python tools/validar.py SISAM.csv FOCOS.csv "ESTADO" "MUNICIPIO" [SATELITE|todos] [AAAA-MM-DD AAAA-MM-DD]
Compare a saída com os números exibidos no app (mesmos filtros)."""
import sys, unicodedata, pandas as pd
from scipy.stats import pearsonr, spearmanr

nz = lambda s: unicodedata.normalize('NFD', str(s)).encode('ascii', 'ignore').decode().upper().strip()
pm_f, fo_f, est, mun = sys.argv[1:5]
sat = sys.argv[5] if len(sys.argv) > 5 else 'todos'
rd = lambda f: pd.read_csv(f, sep=None, engine='python', encoding_errors='replace').rename(columns=lambda c: c.strip().lower().lstrip('\ufeff'))
pm, fo = rd(pm_f), rd(fo_f)
pm['dia'] = pd.to_datetime(pm['data'].astype(str).str[:10], format='mixed', dayfirst=True)
fo['dia'] = pd.to_datetime(fo['datahora'].astype(str).str[:10].str.replace('/', '-'))
start = max(pm.dia.min(), fo.dia.min()); end = min(pm.dia.max(), fo.dia.max())   # período em comum dos arquivos inteiros
if len(sys.argv) > 7: start, end = max(start, pd.Timestamp(sys.argv[6])), min(end, pd.Timestamp(sys.argv[7]))
sel = lambda d: d[(d.estado.map(nz) == nz(est)) & ((d.municipio.map(nz) == nz(mun)) if mun else True)]
pm, fo = sel(pm), sel(fo)
if sat.lower() != 'todos': fo = fo[fo.satelite == sat]
pm = pm[(pm.dia >= start) & (pm.dia <= end)]; fo = fo[(fo.dia >= start) & (fo.dia <= end)]
pmd = pm.groupby('dia')['pm2_5_reanalise'].apply(lambda s: pd.to_numeric(s.astype(str).str.replace(',', '.'), errors='coerce').mean())
fod = fo.groupby('dia').size()
d0, d1 = max(min(pmd.index.min(), fod.index.min()), start), min(max(pmd.index.max(), fod.index.max()), end)
dias = pd.date_range(d0, d1); fod = fod.reindex(dias, fill_value=0); pmd = pmd.reindex(dias)
print(f'Período: {d0.date()} a {d1.date()} ({len(dias)} dias) | satélite: {sat}')
print(f'Total de focos: {int(fod.sum())} | PM2.5 médio {pmd.mean():.2f} / máx {pmd.max():.2f}')
for L in range(6):
    y = pmd.shift(-L); ok = y.notna()
    r = pearsonr(fod[ok], y[ok])[0]; s = spearmanr(fod[ok], y[ok])[0]
    print(f'lag {L}: n={ok.sum()} pearson={r:.4f} spearman={s:.4f}')
a, b = 100 * (pmd.dropna() > 15).mean(), 100 * (fod > 0).mean()
print(f'% dias PM2.5>15: {a:.1f} | % dias com focos: {b:.1f} | ICFP = {0.5*a+0.5*b:.1f}')
print('Focos por satélite (município, período):', fo.satelite.value_counts().to_dict() if 'satelite' in fo else 'n/d')
