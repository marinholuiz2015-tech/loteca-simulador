# H4 — loterias externas (Svenska Spel) como banco de prova

Pré-registro: `motor/pre_registro.md` (H4). Rodadas com odds, público oficial, resultado e rateio: 776 (241 Stryktipset, 535 Europatipset). Testadas no tempo: 656 (222 Stryktipset).

## H4a — o que o público marca × a chance das odds (pontos percentuais)

| Resultado | Jogos | Público − chance | z | 1º terço | 2º terço | 3º terço | Loteca (H3a) |
|---|---|---|---|---|---|---|---|
| Favorito mandante vence | 6644 | +5.3 | +59.1 | +5.9 | +4.9 | +5.0 | +6,5 |
| Favorito visitante vence | 3436 | +4.9 | +38.0 | +5.9 | +4.4 | +4.3 | +0,7 |
| Empate | 10088 | -1.1 | -24.5 | -1.5 | -0.8 | -1.1 | +1,4 |
| Azarão vence | 10088 | -2.8 | -64.9 | -3.2 | -2.6 | -2.5 | −3,1 |

**H4a: VALE — o mesmo padrão da Loteca.**

## H4b — ganhadores do 13 previstos × reais (resíduo médio do log, IC 95%)

| Popularidade do resultado | Rodadas | Resíduo |
|---|---|---|
| baixa (zebras) | 218 | +0.03 ± 0.09 |
| média | 219 | -0.01 ± 0.06 |
| alta (favoritos) | 219 | +0.00 ± 0.04 |

**H4b: calibrado nas três faixas.**

## H4c — 1.296 linhas por rodada, mesmo dinheiro

Intermediária: β médio 0.44. Redução contra o público: m médio 3.1 resultados fora do favorito do público por linha.

| Montagem | Chance de 13 média | 13 feitos (esperados) | Linhas com 12 | com 11 | com 10 | Ganhadores do 13 previstos (mediana) | Retorno esperado do 13 | Retorno realizado |
|---|---|---|---|---|---|---|---|---|
| Máxima chance | 5,72% | 41 (37,6) | 626 | 4564 | 19995 | 548 | 18% | 51% |
| Intermediária (H3d) | 4,82% | 25 (31,6) | 455 | 3538 | 16356 | 240 | 33% | 60% |
| Redução contra o público | 5,03% | 41 (33,0) | 571 | 4201 | 18366 | 460 | 19% | 57% |

Diferença de retorno realizado por rodada (intervalo de 95% por bootstrap de rodadas):

| Comparação | Todas | Stryktipset | Europatipset | Sem as 5 rodadas de maior prêmio |
|---|---|---|---|---|
| Intermediária (H3d) − máxima | +9,5% (-7,0% a +34,8%) | +7,5% (-7,4% a +26,5%) | +10,5% (-12,5% a +48,5%) | -2,8% (-10,6% a +5,2%) |
| Redução contra o público − máxima | +6,1% (+0,3% a +13,6%) | +8,1% (+0,3% a +22,1%) | +5,0% (-1,4% a +13,8%) | +1,6% (-1,1% a +4,6%) |
| Redução contra o público − intermediária | -3,4% (-29,1% a +13,2%) | | | |

## H4d — escolher a rodada pelo retorno esperado (intermediária)

| Rodadas | Quantas | Retorno esperado médio | Retorno realizado |
|---|---|---|---|
| Quartil de maior retorno esperado | 164 | 47% | 98% |
| Outras | 492 | 28% | 48% |

Diferença (cima − outras): +49,7%, IC 95% -12,6% a +150,9%. Inclinação realizado × esperado: 0.68 (1 = promete o que entrega).

## Veredito (critérios pré-registrados)

- H4a, viés do público igual ao da Loteca: sim
- H4b, modelo de ganhadores calibrado: sim
- H4c, intermediária ganha da máxima chance: não
- H4c, redução contra o público ganha da máxima chance: sim
- H4c, redução contra o público ganha da intermediária: não
- H4d, escolher a rodada pelo retorno esperado funciona: não

