# Como jogar a Loteca — a maneira completa, pelo que os testes mostraram (04/12/2026)

Cada regra abaixo saiu de um teste com regra gravada antes e teste no tempo (`motor/pre_registro.md`). O que foi
testado e não funcionou também está aqui, para não voltar a ele.

## As 6 decisões de cada semana

| # | Decisão | Regra | De onde vem | Situação |
|---|---|---|---|---|
| 1 | **Quanto jogar** | R1: compra toda combinação com chance acima de um limite. Grade fácil → mais (até R$ 1.000); grade difícil → pouco ou nada. Média de R$ 200 por semana, com **freio**: o gasto acumulado não passa de 15% acima de R$ 200 × semanas | H11, H16b | **Sombra** (painel mostra; dinheiro só depois de 10 concursos do cofre, a partir do 1287) |
| 2 | **Quais combinações** | As mais prováveis pela odd, combinação por combinação | `combinacao_ideal`, H15 | Em uso |
| 3 | **Formato da cartela** | O melhor formato para o valor (secos, duplos e triplos escolhidos pela conta, não fixos) | estrutura livre × Arena: +0,92 ponto por concurso, força +10,9 | Em uso (card "Jogo da semana") |
| 4 | **Qual odd** | A mais recente antes de fechar a aposta (sábado de manhã) | `hora_da_odd.md`: odd de fechamento melhor que a de quinta, força +2,85 | Em uso (atualização de sábado) |
| 5 | **Onde ter cuidado** | Radar de zebras e discordância dos sites: só informação, não muda a cartela | `sinal_especialista.md`: os palpites dos sites não acrescentam à odd | Em uso (card "Análise da Rodada") |
| 6 | **A leitura do Luiz** | Diário: anotar antes do jogo, principalmente nos jogos incertos | único dado que o mercado não tem | Coletando (mede com 30+ leituras) |

## O que os testes mostraram que NÃO ajuda (não repetir)

| Ideia | Resultado |
|---|---|
| Indicadores de forma, descanso, viagem, notícias, motivação, altitude, clima, rodízio (17 KPIs) | empatam com a odd (força −2,5 a +0,7; com encolhimento, −0,7 e −0,9) |
| Nichos (estaduais, Série B, copas) | odd tão boa quanto na Série A |
| Índice de torcida por clube | existe, mas não melhora a previsão de ganhadores (força +1,3) |
| Linha de gols para o empate; Pinnacle ou média das casas; margem pelo método de Shin | empatam nos jogos incertos (41,6% em todas) |
| Desdobres com garantia de 13 (código de cobertura); prêmio do 13; máxima chance de 13 | nenhum bate as combinações mais prováveis |
| Fugir das combinações populares pelo modelo de ganhadores (H10) | o retorno prometido é miragem: as combinações pouco jogadas acontecem menos do que a odd sugere |
| Gastar mais quando o prêmio é alto (R2, P2) | com freio, gasta acima do orçamento e perde 14 esperados; sem freio, gasta o dobro |
| Escolher semana pelo tipo (prêmio alto, público concentrado, grade difícil) | nenhum tipo de semana se paga (H7) |
| Proteger jogos com alerta de motivação | 13 ganhos × 21 perdas (H8) |

## O que esperar (com a R1 e o freio, 4,5 anos de teste)

| | R$ 200 fixos | R1 com freio |
|---|---|---|
| Gasto por semana | R$ 200 | R$ 230 |
| 14 por ano (esperado) | 0,51 | 0,86 |
| Bilhetes com 13 por ano (esperado) | 6,8 | 12,1 |
| Semanas jogadas | 100% | 72% |

- **14 por real gasto: 1,46× mais** com a R1 com freio.
- **O retorno médio continua abaixo de 100%.** Em semanas fáceis, o 14 sai mais, mas paga menos (centenas de
  ganhadores). A Loteca não se paga em média com nenhuma regra testada; a R1 faz o mesmo dinheiro render mais
  prêmios.
- Gestão de risco: orçamento anual fixo (R$ 200 × 52), registrar cada jogo na aba Banca, nunca repor perdas
  aumentando a aposta.
