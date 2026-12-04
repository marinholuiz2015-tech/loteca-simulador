# H1 — Eficiência por liquidez (liga)

Jogos: 5194 (895–1286). Probabilidade de referência = a do motor (bet365 de quinta sem margem + gama 1,04). Pré-registro: `motor/pre_registro.md`.

## 1. Descritivo por grupo (prometido × acontecido)

z = (acontecido − prometido) / erro. ● = sobrevive ao controle de múltiplos testes (Benjamini-Hochberg, FDR 10%).

| Grupo | Jogos | Favorito: prometido → aconteceu (z) | Empate: prometido → aconteceu (z) | Azarão: prometido → aconteceu (z) |
|---|---|---|---|---|
| Série A (Brasil) | 1630 | 50.4% → 50.4% (-0.0) | 26.8% → 28.0% (+1.1) | 22.2% → 22.2% (-0.0) |
| Série B (Brasil) | 733 | 47.1% → 47.3% (+0.1) | 28.9% → 30.6% (+1.0) | 23.5% → 24.1% (+0.4) |
| Série C (Brasil) | 127 | 47.2% → 45.7% (-0.4) | 28.5% → 27.6% (-0.2) | 23.8% → 28.3% (+1.2) |
| Copa do Brasil | 145 | 59.3% → 62.8% (+0.9) | 23.1% → 23.4% (+0.1) | 17.0% → 15.2% (-0.6) |
| Estaduais e regionais | 393 | 57.0% → 55.5% (-0.6) | 24.3% → 27.5% (+1.5) | 18.3% → 18.8% (+0.3) |
| Continentais | 400 | 56.0% → 56.5% (+0.2) | 24.4% → 25.5% (+0.5) | 19.0% → 18.8% (-0.1) |
| Europa | 665 | 52.4% → 55.6% (+1.7) | 24.1% → 23.3% (-0.5) | 21.7% → 23.9% (+1.4) |
| Outros / sem liga | 1101 | 54.4% → 52.3% (-1.4) | 24.7% → 29.3% (+3.6) ● | 20.1% → 20.3% (+0.1) |

## 2. Teste no tempo (decide) — recalibração por liga aprendida só com o passado (desde o 995)

γ > 1 = o favorito vale mais do que a odd diz (azarão supervalorizado); δ > 0 = empate vale mais. Força = ganho de log-loss sobre o motor ÷ erro (agrupado por concurso). Sucesso pré-registrado: força > 2 no total e acerto do favorito não pior.

| Grupo | Jogos testados | γ (último ajuste) | δ (último ajuste) | Log-loss motor → ajustado | Acerto motor → ajustado | RPS motor → ajustado | Força |
|---|---|---|---|---|---|---|---|
| Série A (Brasil) | 1174 | 1.055 | +0.108 | 0.9962 → 0.9968 | 51.2% → 51.0% | 0.1992 → 0.1993 | -0.40 |
| Série B (Brasil) | 563 | 1.056 | +0.116 | 1.0308 → 1.0316 | 48.0% → 47.6% | 0.2073 → 0.2074 | -0.33 |
| Série C (Brasil) | 127 | 1.054 | +0.115 | 1.0555 → 1.0577 | 45.7% → 47.2% | 0.2193 → 0.2195 | -0.39 |
| Copa do Brasil | 126 | 1.071 | +0.119 | 0.8417 → 0.8402 | 61.1% → 59.5% | 0.1614 → 0.1613 | +0.39 |
| Estaduais e regionais | 330 | 1.047 | +0.130 | 0.9617 → 0.9590 | 53.6% → 53.0% | 0.1854 → 0.1852 | +1.37 |
| Continentais | 304 | 1.058 | +0.118 | 0.9334 → 0.9332 | 55.3% → 54.9% | 0.1825 → 0.1824 | +0.04 |
| Europa | 439 | 1.069 | +0.101 | 0.9325 → 0.9340 | 59.2% → 59.2% | 0.1893 → 0.1893 | -0.71 |
| Outros / sem liga | 860 | 1.042 | +0.162 | 0.9495 → 0.9473 | 54.2% → 54.8% | 0.1840 → 0.1839 | +1.01 |
| **TOTAL** | 3923 |  |  | 0.9730 → 0.9727 | 52.9% → 52.9% | 0.1929 → 0.1929 | +0.31 |

## Veredito

**NÃO VALE** (força +0.31; critério > 2): calibrar por liga não melhora o motor fora da amostra.

## Achado exploratório (fora do pré-registro — precisa de confirmação)

Ao abrir o grupo "Outros / sem liga" (o único com ● no descritivo), 697 dos jogos são partidas que a FotMob não
achou — em geral clubes pequenos (Brasil de Pelotas, Oeste, Paysandu, Vila Nova, Santa Cruz, Remo, Ferroviário,
Jacuipense...). Nelas o empate foi bem mais frequente que o prometido, **nos três períodos**:

| Período | Jogos | Empate prometido → aconteceu |
|---|---|---|
| 895–1049 | 238 | 26,9% → 31,5% |
| 1050–1199 | 361 | 26,2% → 31,3% |
| 1200–1286 | 98 | 23,9% → 29,6% |
| **Total** | **697** | **26,1% → 31,1% (z +3,0)** |

Nas seleções (279 jogos) não aparece (21,6% → 23,3%, z +0,7).

Teste no tempo, só para esses jogos (ajuste de empate aprendido só com o passado, desde o 995): 510 jogos,
ganho de log-loss com força **+0,93** e acerto do favorito 50,6% → 49,6%. **Não passa no critério** (força > 2).
Como o grupo foi achado olhando os dados, ele só vale se se repetir daqui para frente: fica pré-registrado
para confirmação ao vivo (`motor/pre_registro.md`).
