# H13 e H14 — casa mais precisa e margem pelo método de Shin, nos jogos incertos

Pré-registro: `motor/pre_registro.md` (H13 e H14). Base: football-data, ligas europeias, teste no tempo por temporada. Jogos incertos = maior chance < 50% pela referência (bet365 sem margem + gama 1,04, o motor).

| Teste | Variante | Jogos incertos | Log-loss referência | Log-loss variante | Acerto referência | Acerto variante | Força | Régua |
|---|---|---|---|---|---|---|---|---|
| H13 | Pinnacle | 20092 | 1.0795 | 1.0792 | 41.6% | 41.5% | **+1.17** | 2,24 |
| H13 | Média das casas | 20092 | 1.0795 | 1.0794 | 41.6% | 41.6% | **+0.30** | 2,24 |
| H14 | bet365 pelo método de Shin | 22904 | 1.0793 | 1.0793 | 41.7% | 41.7% | **-1.15** | 2 |

## Saída

- **H13:** DESCARTA
- **H14:** DESCARTA

