# Frente C — sinais fracos somados com encolhimento

Pré-registro: `motor/pre_registro.md` (Pré-registro C). 3512 jogos no teste no tempo; 17 KPIs medidos. Referência: odd de quinta calibrada (motor atual).

| Variante | Força | Acerto do favorito (mercado × modelo) | Brier (mercado × modelo) | RPS (mercado × modelo) | λ escolhidos |
|---|---|---|---|---|---|
| C1 encolhimento escolhido no passado | -0.67 | 53,7% × 53,6% | 0.5749 × 0.5751 | 0.1909 × 0.1910 | 3.0: 1, 100.0: 1, 300.0: 5, 1000.0: 20 |
| C2 C1 + desvio por grupo | -0.93 | 53,7% × 53,6% | 0.5749 × 0.5752 | 0.1909 × 0.1911 | 300.0: 3, 1000.0: 24 |

Acerto seletivo (top k jogos mais confiáveis de cada concurso, mercado × modelo):

| Variante | Top 4 | Top 6 | Top 8 | Top 10 |
|---|---|---|---|---|
| C1 encolhimento escolhido no passado | 70,9% × 70,4% | 66,3% × 66,1% | 61,9% × 62,1% | 58,5% × 58,5% |
| C2 C1 + desvio por grupo | 70,9% × 70,5% | 66,3% × 66,1% | 61,9% × 62,1% | 58,5% × 58,5% |

## Veredito (critério pré-registrado: força ≥ 2,24 e acerto ≥ mercado)

**NÃO ENTRA.** Somar os sinais fracos, mesmo com encolhimento forte e por grupo, não supera a odd de quinta no teste no tempo. O motor continua igual; o resultado vai para o placar de observação.

## Leitura
- A validação interna (só com o passado) escolheu o encolhimento máximo (λ = 1.000) em 20 de 27 re-treinos na C1
  e em 24 de 27 na C2: o próprio histórico diz que o melhor peso para esses sinais é quase zero.
- Brier, RPS e acerto seletivo (top 4 a top 10) ficam iguais aos do mercado até a terceira casa decimal. A versão
  global antiga (λ = 3) perdia por força −2,5 porque se ajustava ao acaso; com encolhimento certo, o dano some, mas
  não aparece ganho.
- Junto com A (já no ótimo) e B (odd eficiente nas ligas menores), isto fecha as frentes de dados públicos: o que o
  sistema coleta já está no preço da odd de quinta. As frentes que restam abertas são D (preço de bolsa no sábado,
  se houver fonte legítima), E (margem pelo método de Shin) e F (Diário do Luiz, com o tempo).
