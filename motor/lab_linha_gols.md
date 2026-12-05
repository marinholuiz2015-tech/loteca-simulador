# H12 — linha de gols para prever o empate nos jogos incertos

Pré-registro: `motor/pre_registro.md` (H12). Base: football-data, 48454 jogos europeus com odds de 1X2 e linha de 2,5 gols; teste no tempo por temporada (1920 a 2627).

## Resultado

| Jogos | Quantos | Log-loss A (só recalibra o empate) | Log-loss B (+ linha de gols) | Brier A | Brier B | Força |
|---|---|---|---|---|---|---|
| **Incertos (maior chance < 50%)** | 22904 | 1.0793 | 1.0793 | 0.6534 | 0.6534 | **-0.05** |
| Todos | 42671 | 0.9959 | 0.9960 | 0.5947 | 0.5947 | -0.29 |

## Empate nos jogos incertos, por linha de gols

| Linha de gols | Jogos | Empate real | Empate previsto (A) | Empate previsto (B) |
|---|---|---|---|---|
| poucos gols esperados | 7634 | 32.4% | 31.4% | 32.0% |
| meio | 7635 | 28.4% | 29.3% | 29.4% |
| muitos gols esperados | 7635 | 27.9% | 27.4% | 27.1% |

Coeficiente da linha de gols (b, por temporada de teste; negativo = menos gols esperados → mais empate): 1920: -0.08, 2021: -0.10, 2122: -0.05, 2223: -0.07, 2324: -0.06, 2425: -0.05, 2526: -0.04, 2627: -0.03

## Saída: **DESCARTA**

