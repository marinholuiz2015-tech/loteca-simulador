# H3d — modelo de ganhadores recalibrado (M3) e montagem intermediária

Pré-registro: `motor/pre_registro.md` (H3d). 113 concursos testados no tempo (R$ 2.592, universo completo).

## 1. Calibração: ganhadores do 14 previstos × reais, por popularidade do resultado

Resíduo médio do log (real − previsto) com intervalo de 95%. Critério: dentro do erro nas três faixas.

| Popularidade do resultado | M2 (modelo atual) | M3 (recalibrado) |
|---|---|---|
| baixa (zebras) | +0.12 ± 0.19 | -0.06 ± 0.14 |
| média | -0.09 ± 0.28 | -0.15 ± 0.23 |
| alta (favoritos) | +0.06 ± 0.39 | -0.01 ± 0.35 |

## 2. Montagem intermediária × por chance (R$ 2.592)

β escolhido por concurso (perda máxima de 20% na chance de 14): média 0.39, mediana 0.35.

| Montagem | Chance de 14 média | 14 feitos (esperados) | 13 ou 14 feitos | Ganhadores previstos se acertar (média) | Retorno esperado (M3) | Retorno realizado |
|---|---|---|---|---|---|---|
| Por chance | 4.43% | 3 (5.0) | 17 | 245 | 38% | 14% |
| Intermediária | 3.67% | 3 (4.1) | 12 | 122 | 79% | 10% |

Diferença de retorno realizado (intermediária − chance): -4%; intervalo de 95%: -14% a +3%.

## Veredito

- M3 calibrado nas três faixas: sim
- Retorno esperado da intermediária maior que o da por chance: sim

**VAI AO VIVO**: a montagem intermediária entra na conferência do motor, lado a lado com a por chance, sem dinheiro a mais. A prova é ao vivo.

## Leitura

- A montagem intermediária perde ~17% da chance de 14 (4,43% → 3,67%) e, quando acerta, divide o prêmio com
  metade das pessoas (122 ganhadores previstos contra 245). Pelo modelo calibrado, o retorno esperado dobra
  (38% → 79%) — ainda abaixo de 100%: apostar toda semana continua não se pagando em média.
- O realizado em 113 concursos (10% × 14%) cabe no acaso (−14% a +3%): três 14 em cada uma.
- **Vai ao vivo, lado a lado** (`motor/valor_moderado.py`): a conferência do motor congela, a cada previsão, a
  máxima chance de 14 e o valor moderado com R$ 200 e R$ 2.592; o painel mostra a montagem no card "Combinação
  ideal", com botão de baixar. Sem dinheiro a mais: a decisão fica para o resultado ao vivo.
- Limite atual: com a Caixa bloqueando o GitHub, o prêmio e as apostas do modelo vêm do último rateio conhecido
  (1284) e a enquete do concurso aberto pode não estar disponível (aí a popularidade vem do modelo da massa pelas odds).
