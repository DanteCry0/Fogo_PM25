# Gera dados SINTÉTICOS só para testar a aplicação. Substitua por dados reais do INPE.
import random, csv
from datetime import date, timedelta
for key, (lat, lon, base, seed) in {'regiao_a': (-19.0, -57.6, 1.0, 1), 'regiao_b': (-8.76, -63.9, 3.0, 2)}.items():
    random.seed(seed); fires = {}
    with open(f'data/focos_{key}.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['lat', 'lon', 'data_hora_gmt', 'municipio'])
        for i in range(45):
            d = date(2024, 8, 1) + timedelta(days=i)
            n = max(0, int(random.gauss(base * (1 + i / 15), 2))); fires[d] = n
            for _ in range(n): w.writerow([round(lat + random.uniform(-.4, .4), 4), round(lon + random.uniform(-.4, .4), 4), f'{d} 17:30:00', key])
    with open(f'data/pm25_{key}.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['lat', 'lon', 'data', 'pm25'])
        for i in range(45):
            d = date(2024, 8, 1) + timedelta(days=i); prev = fires.get(d - timedelta(days=1), 0)
            for _ in range(3): w.writerow([round(lat + random.uniform(-.3, .3), 3), round(lon + random.uniform(-.3, .3), 3), d, round(8 + 2.2 * prev + random.gauss(0, 4), 1)])
