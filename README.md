# Fogo × PM2.5 (INPE)
App Flask + Leaflet + Chart.js. Carrega CSV/GeoJSON de PM2.5 (SISAM) e focos (BDQueimadas), calcula correlação (Pearson/Spearman, lags 0–2 dias) e o ICFP (Índice de Criticidade Fogo-PM2.5, 0–100).
Rodar: `pip install -r requirements.txt && python app.py`
Deploy: suba no GitHub e importe o repositório na Vercel.
Os arquivos em data/ são SINTÉTICOS (gerar_exemplos.py). Use dados reais do INPE para a análise.
