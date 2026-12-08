# Fogo e poluição atmosférica: relação entre focos de queimadas e PM2.5

Aplicação web desenvolvida para o processo seletivo de Iniciação Científica, **Tema 1: Fogo e poluição atmosférica – obtenção de estatística zonal**.

- **Aplicação online:** [[Vercel]](https://fogo-pm-25.vercel.app/)
- **Repositório:** [[GitHub]](https://github.com/DanteCry0/Fogo_PM25)
- **Autor:** Dante Gabriel Silva
- **Video** [[Video de entrega]](https://youtu.be/_ilR9dAlIzc)

---

## 1. Objetivo

Construir uma ferramenta simples, acessível pelo navegador, que:

1. mostre **simultaneamente** dados de material particulado fino (PM2.5) e de ocorrência de fogo (focos de queimadas);
2. represente os dados visualmente (mapa e gráficos);
3. calcule **automaticamente**, ao carregar os arquivos, um indicador numérico que responda a duas perguntas:
   - **a)** existe relação entre PM2.5 e ocorrência de fogo?
   - **b)** quão crítica é a situação na região analisada?
4. permita repetir a análise em uma **segunda região**, para comparação e respaldo dos resultados.

## 2. Fontes de dados

| Dado | Fonte | Campos utilizados |
|---|---|---|
| PM2.5 | SISAM/INPE (data.inpe.br/queimadas/sisam), arquivo CSV de download | `municipio`, `estado`, `data`, `pm2_5_reanalise` |
| Focos de queimadas | BDQueimadas/INPE (data.inpe.br/queimadas), arquivo CSV de download | `DataHora`, `Estado`, `Municipio`, `Latitude`, `Longitude` |

Os dois arquivos são carregados pelo próprio usuário na aplicação. Os arquivos da pasta `data/` são **sintéticos**, servem apenas para testar a aplicação (botão "Usar exemplo") e **não** representam resultados reais.

**Regiões analisadas e período:**

- Região A: [PREENCHER município/UF], de [data] a [data]
- Região B: [PREENCHER município/UF], de [data] a [data]

## 3. Tecnologias

- **Flask (Python):** servidor e cálculo dos indicadores estatísticos (usa apenas a biblioteca padrão do Python).
- **Leaflet:** mapa com a localização dos focos e do PM2.5.
- **Chart.js:** séries temporais e gráfico de dispersão.
- **PapaParse (JavaScript):** leitura e filtragem dos CSVs no navegador.
- **Vercel + GitHub:** publicação.

## 4. Como a aplicação funciona (processo)

1. O usuário seleciona os dois CSVs (PM2.5 e focos).
2. O navegador lê os arquivos e preenche os seletores de **Estado** e de **Município** (opcional).
3. Os arquivos originais cobrem o país inteiro e são grandes, então o **filtro por estado/município é feito no navegador**. Apenas as linhas selecionadas, com poucas colunas, são enviadas ao Flask. Isso evita o limite de tamanho de requisição da Vercel.
4. O Flask:
   - padroniza as datas (aceita `DD/MM/AAAA` e `AAAA/MM/DD hh:mm:ss`);
   - restringe a análise ao **período em comum** dos dois arquivos;
   - agrega os dados por dia (PM2.5 médio diário; número de focos por dia, sendo 0 nos dias sem foco);
   - calcula as correlações e o índice de criticidade.
5. O navegador exibe o mapa, os gráficos e os indicadores. O painel B permite repetir o procedimento para outra região.

## 5. Indicadores propostos

### a) Relação entre fogo e PM2.5: correlação com defasagem

Entre a série diária de **focos** e a de **PM2.5** são calculados:

- coeficiente de **Pearson** e de **Spearman** (este último menos sensível a valores extremos e a relações não lineares);
- com defasagem de **0, 1 e 2 dias** (o PM2.5 do dia *d + L* comparado aos focos do dia *d*), porque a fumaça pode levar tempo para se acumular ou chegar ao local;
- um aviso de **significância aproximada** (|t| ≥ 2, com t = r·√((n−2)/(1−r²))).

Interpretação: valores positivos e significativos indicam que dias com mais focos tendem a ser seguidos por maior concentração de PM2.5.

### b) Criticidade: ICFP (Índice de Criticidade Fogo-PM2.5, de 0 a 100)

```
ICFP = 0,5 · (% de dias com PM2.5 > 15 µg/m³) + 0,5 · (% de dias com pelo menos 1 foco)
```

- O limite de **15 µg/m³** é o valor-guia de 24 h da Organização Mundial da Saúde (diretriz de 2021).
- Classificação: **Baixa** (< 25), **Moderada** (25 a 50), **Alta** (50 a 75), **Crítica** (≥ 75).

O índice combina a **frequência de exposição à poluição** com a **frequência de ocorrência de fogo**, e é calculado automaticamente ao carregar os dados.

## 6. Resultados

[PREENCHER depois de rodar com os dados reais: tabela com ICFP, classe, correlações (lag 0, 1 e 2), PM2.5 médio e máximo e total de focos das Regiões A e B, e uma breve discussão da comparação entre elas.]

## 7. Limitações e cuidados

- Os pesos (50/50) e as faixas de classificação do ICFP são uma **proposta metodológica**, não um padrão oficial. Podem ser calibrados com mais regiões e períodos.
- O PM2.5 do SISAM é dado de **reanálise (modelado)**, não medição direta em estação, e é fornecido **por município**, sem coordenadas. Por isso, no mapa ele aparece como um marcador único no centro dos focos.
- **Correlação não implica causalidade:** o PM2.5 também sofre influência de meteorologia, de fontes urbanas e de transporte de fumaça vinda de outras regiões, o que explica correlações baixas mesmo em locais com muito fogo.
- Os focos são detecções por satélite em instantes de passagem. Não medem área queimada nem intensidade total do fogo.
- Períodos curtos (cerca de 30 dias) geram correlações com pouca robustez estatística; períodos maiores são preferíveis.
- A seleção por estado inteiro faz a média do PM2.5 entre muitos municípios e dilui a relação. A análise por município é a mais indicada.
- Shapefiles não são lidos diretamente (converter para GeoJSON ou CSV).

## 8. Como executar localmente

```bash
pip install -r requirements.txt
python app.py
# abrir http://127.0.0.1:5000
```


## 9. Estrutura do projeto

```
app.py                 # servidor Flask e cálculo dos indicadores
templates/index.html   # interface (Leaflet, Chart.js, PapaParse)
data/                  # exemplos sintéticos para teste
gerar_exemplos.py      # gera os dados sintéticos
vercel.json            # configuração de deploy
```
