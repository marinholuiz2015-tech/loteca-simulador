# V1 — VOVOPREVISÕES × nosso modelo de ganhadores

Pré-registro: `motor/pre_registro.md` (V1). Concursos com previsão final da Vovoteca e com o nosso M3: 195 (cofre fora).

| Faixa | Concursos | Erro do log — Vovoteca | Erro do log — nosso M3 | Força (positivo = Vovoteca melhor) |
|---|---|---|---|---|
| 14 | 173 | 1.122 | 0.854 | -1.37 |
| 13 | 175 | 1.301 | 0.993 | -1.96 |

Últimos concursos (ganhadores reais × previstos):

| Concurso | 14 real | 14 Vovoteca | 14 nosso | 13 real | 13 Vovoteca | 13 nosso |
|---|---|---|---|---|---|---|
| 1270 | 12 | 8 | 11 | 253 | 150 | 302 |
| 1271 | 0 | 2 | 3 | 63 | 55 | 70 |
| 1272 | 1 | 0 | 0 | 13 | 2 | 6 |
| 1273 | 257 | 140 | 396 | 4.194 | 3.000 | 17.745 |
| 1275 | 56 | 41 | 9 | 1.069 | 1.000 | 290 |
| 1276 | 0 | 7 | 0 | 1 | 200 | 1 |
| 1277 | 0 | 0 | 1 | 10 | 22 | 20 |
| 1279 | 5 | 4 | 3 | 158 | 100 | 91 |
| 1282 | 162 | 9 | 19 | 2.703 | 200 | 502 |
| 1284 | 111 | 66 | 102 | 5.810 | 2.500 | 9.710 |
| 1285 | 0 | 0 | -0 | 0 | 0 | 0 |
| 1286 | 1.328 | 1.050 | 3.589 | 19.000 | 20.000 | 208.037 |

## Saída: **NÃO PASSA — as previsões dela não acrescentam ao nosso modelo**


## Leitura

- **Coleta:** 1.826 publicações da Vovoteca (986 posts e os comentários do próprio site), cobrindo 296 concursos
  com previsão final e 295 com contagem de "vivas" jogo a jogo (`coleta/dados/vovoteca_previsoes.csv`).
- **O nosso modelo prevê os ganhadores melhor que as VOVOPREVISÕES**, no 14 e no 13, nos mesmos 175 concursos.
  No 13, a diferença fica no limite da régua (força −1,96; com "acima de N" lido como 1,5 × N, −2,00).
- **Por quê:** a previsão da Vovoteca vem de cerca de 3.700 cédulas da enquete dela e sai em faixas largas ("acima
  de 200"). As cédulas inteiras deveriam mostrar como as escolhas andam juntas, mas a amostra é pequena demais
  para enxergar as combinações raras — o mesmo limite da nossa enquete.
- **Conclusão:** a contagem ao vivo da Vovoteca não traz a informação que faltou no S2. Não há, em fonte pública,
  dado melhor sobre como o público aposta do que o que o sistema já usa.
- **Desvio registrado:** a primeira rodada deste teste usou um leitor com erro (lia a faixa do 13 no lugar da do
  14 quando o texto dizia "3 A 5"); corrigido antes do veredito final. Primeira rodada: forças −6,47 (14) e −1,97
  (13); depois da correção, −1,37 e −1,96. O veredito não mudou.
