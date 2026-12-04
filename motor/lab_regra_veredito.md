# Fase 2 — veredito e regra semanal (04/12/2026)

Números completos em `motor/lab_regra.md` (`python motor/lab_regra.py`); pré-registro em `motor/pre_registro.md`.

## O que o estudo mostrou
1. **Numa semana comum, toda forma de jogar perde dinheiro.** Pelo modelo, o retorno esperado vai de 16% (R$ 200 na
   máxima chance) a 41% (valor moderado com muito dinheiro). Jogar toda semana dá ~3% de chance de terminar o ano
   no lucro, em qualquer valor.
2. **Existem semanas boas, mas são raras.** O modelo viu retorno esperado ≥ 100% em 14 de 231 semanas (~3 por ano):
   prêmio estimado mediano de R$ 3,5 milhões (contra R$ 600 mil nas outras) e grade mais fácil.
3. **Jogar só nessas semanas é a única regra com saldo médio positivo** (+R$ 11 mil por ano pelo modelo), mas com
   cauda longa: só 17% de chance de lucro no ano, perda mediana de ~R$ 5 mil e, em 1 de cada 20 anos, ganho de
   ~R$ 98 mil ou mais.
4. **O modelo ainda promete mais do que entrega nessas semanas:** nas 14 semanas escolhidas esperava R$ 80 mil e
   vieram R$ 17 mil. Com tão poucos 14, isso pode ser azar — mas o critério pré-registrado de calibração não está
   atendido. Por isso a regra vai **em prova**, não como certeza.
5. **A meta do Luiz (prêmio toda semana ou > R$ 5 mil todo mês) não é atingível sem perder dinheiro.** Para 50% dos
   meses acima de R$ 5 mil seriam necessários ~R$ 125 mil por mês de aposta (perda mediana de ~R$ 1,8 milhão no
   ano); 80% dos meses não chega nem com R$ 224 mil por mês.

## Regra semanal (card "Decisão da semana" no painel, `motor/decisao_semana.py`)
- **Semana boa** (retorno esperado do valor moderado de R$ 2.592 ≥ 100%): jogar **R$ 2.592 no valor moderado**.
- **Semana comum:** **não jogar**. Se quiser manter a chance, no máximo ~R$ 50 na máxima chance de 14.
- Concurso 1287 (prêmio estimado R$ 600 mil): retorno esperado 21% → **semana comum**.

## Próximo passo
Medir a regra ao vivo (conferência do motor + decisão gravada a cada concurso) e recalibrar o modelo de ganhadores
nas semanas de prêmio alto, onde ele mais erra. Critério de aceite: depois de 10 semanas boas ao vivo, o recebido
dentro do intervalo previsto pelo modelo.
