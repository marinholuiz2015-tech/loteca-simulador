# H9 — índice de torcida por clube

Pré-registro: `motor/pre_registro.md` (Protocolo v2 e H9). Cofre (1287 em diante) fora de tudo.

## Degrau 9a — prever a enquete jogo a jogo (portão: força ≥ 2)

- Jogos testados no tempo: 3243 (250 concursos)
- Ganho médio de entropia cruzada por jogo (A − B): +0.0013
- **Força: +5.92** → passa
- λ escolhido em cada re-treino: 10, 3, 1, 1, 3, 3, 1, 3, 10, 10, 10, 3, 1

## Degrau 9b — prever quantos ganham (decide: força ≥ 2)

Concursos com pelo menos um jogo sem enquete, testados no tempo: 107 (média de 6.1 jogos sem enquete por concurso).

| Faixa | Erro do log dos ganhadores, popularidade atual (A) | Com torcida (B) | Força |
|---|---|---|---|
| 14 | 0.858 | 0.859 | -0.17 |
| 13 | 1.171 | 1.152 | +1.90 |
| **14 e 13 juntos** | | | **+1.31** |

## Saída: **DESCARTA**

## Leitura

- O efeito torcida **existe e é estável** (9a com força alta): Palmeiras, Flamengo, Fluminense, Corinthians e clubes europeus famosos recebem mais votos do que a odd justifica.
- Mas é **pequeno demais para mudar a conta de quantos ganham**: no 14 não ajuda nada; no 13 quase chega lá, mas fica abaixo da régua gravada. A popularidade já vem quase toda da odd e do viés "mandante favorito", que o motor já usa.
- Pela escada gravada, H10 (montagem pelo retorno do 14 + 13) roda com a popularidade atual.

## Índice de torcida estimado (todo o histórico antes do cofre, clubes com 30+ jogos)

Positivo = o público marca o clube mais do que a odd justifica; em pontos de log (0,2 ≈ +22% de votos relativos). Nomes como na Arena: ATLETICO e BOTAFOGO juntam clubes diferentes.

| Clube | Índice | Jogos com enquete |
|---|---|---|
| PALMEIRAS | +0.39 | 170 |
| MILAN | +0.38 | 34 |
| REAL MADRID | +0.35 | 41 |
| ATHLETICO | +0.30 | 158 |
| TOTTENHAM | +0.30 | 32 |
| FLUMINENSE | +0.30 | 178 |
| FLAMENGO | +0.29 | 190 |
| CORINTHIANS | +0.22 | 171 |
| ATLETICO MADRID | +0.20 | 32 |
| MANCHESTER UNITED | +0.20 | 36 |
| GREMIO | +0.18 | 140 |
| FORTALEZA | +0.18 | 156 |
| … | | |
| INTER DE MILAO | -0.04 | 37 |
| VOLTA REDONDA | -0.06 | 33 |
| CSA | -0.06 | 42 |
| ARSENAL | -0.06 | 39 |
| JUVENTUDE | -0.08 | 107 |
| TOMBENSE | -0.10 | 35 |
| BRAGANTINO | -0.10 | 132 |
| CUIABA | -0.21 | 93 |

