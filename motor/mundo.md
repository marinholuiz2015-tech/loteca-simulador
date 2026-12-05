# Frente E — loterias de futebol no mundo × Loteca (04/12/2026)

Pesquisa de regras oficiais e de práticas de apostadores, mais a conta da economia da Loteca com o nosso próprio
rateio (`coleta/dados/rateio_caixa.csv`). Fontes na conversa e no PR.

## 1. Quanto cada jogo devolve ao apostador

| Jogo | País | Jogos | Devolve em prêmios | Faixas | O público é publicado? |
|---|---|---|---|---|---|
| **Loteca** | Brasil | 14 | **~38% da arrecadação** (prêmio bruto 37,61%: 70% ao 14, 15% ao 13, resto reservado para concursos de final 0 ou 5) | 14 e 13 | **Não** (só enquetes de sites, como a Vovoteca) |
| Stryktipset / Europatipset | Suécia | 13 | 65% | 13, 12, 11 e 10 | **Sim**, oficial e ao vivo ("streck") |
| 1X2-tipset / Expekt-Tipset | Suécia (privados) | 8 a 13 | 80% | 11 a 13 | Varia |
| La Quiniela | Espanha | 14 + pleno ao 15 | 55% | pleno, 14, 13, 12, 11 e 10 | Não |
| Vakio | Finlândia | 13 | faixa legal de 55% a 80% (prêmio de 13 com valor garantido em muitas rodadas) | 13 a 10 | **Sim** (percentual por resultado nos boletins) |
| Tipping | Noruega | 12 | divisão parecida entre 12, 11 e 10 acertos, com bônus para quem fica sozinho no 12 | 12 a 10 | — |
| Totocalcio | Itália | 14 | prêmio por faixa, acumula se não houver ganhador | 14, 13, 12 | — |

**Nossa conta (concursos 1150 a 1286, 137 com rateio):** sem acúmulo no concurso anterior, o pool do 14 é a
mediana de **27,0%** da arrecadação e o do 13, **5,8%**. Na média, o que foi efetivamente pago foi **32%** do
arrecadado (o resto acumulado é pago mais tarde). Bate com os 37,61% de prêmio bruto.

**O que isso significa:** para empatar (retorno de 100%), quem joga a Loteca precisa ser **~2,7× melhor que o
apostador médio**. Na Suécia, 1,5×; na Espanha, 1,8×. A Loteca é, de longe, a mais difícil de se pagar entre as
que conferimos. Isso explica por que nenhuma regra nossa passou de 100%: a régua começa muito mais longe.

**Onde estamos contra o apostador médio da Loteca (~38%):** R$ 200 fixos, 2% realizado (sem 14 no período);
R1 com freio, 37% realizado; R1 sem freio, 42% a 78% conforme o período. Em prêmios esperados por real, a R1 com
freio rende ~1,5× a aposta fixa.

## 2. O que os apostadores profissionais fazem lá fora — e onde isso fica aqui

| Prática | Onde | Situação no nosso projeto |
|---|---|---|
| **Valor do resultado** ("spelvärde"): chance pela odd ÷ % do público; ir contra favoritos marcados demais | Suécia, todos os guias | Testado. Funciona na Suécia (redução contra o público: +6,1%, IC +0,3 a +13,6) e **empata na Loteca** (H4e). Diferença-chave: lá o público é oficial e ao vivo; aqui, só enquete. |
| Spikar e garderingar (secos e proteções) escolhidos pelo valor, sistema maior em rodada difícil | Suécia | Testado: estrutura livre pela conta (+0,92 contra a Arena) e R1 (mais dinheiro nas grades fáceis). |
| Sistemas reduzidos ("reducerade system", U-tecken, garantias) | Suécia, Finlândia | Testado (H15): as garantias rendem menos que escolher combinação por combinação. |
| Jogar só em rodada com jackpot ou prêmio garantido | Suécia, Finlândia | Testado (H7, H16): na Loteca, prêmio alto não paga mais (o público também cresce). |
| Jogar em grupo ("andelsspel", bolão) | Todos | A chance por real é igual ou pior em aposta maior (a primeira combinação é sempre a mais provável). Bolão divide custo e prêmio; não melhora a conta, só o tamanho. |
| Escolher o pool com maior devolução (80% nos privados suecos) | Suécia | Não se aplica: no Brasil, a Loteca é a única opção legal desse tipo. |
| Modelo do comportamento do público para maximizar retorno, com mais zebras em pools maiores (Clair e Letscher, 2007) | Literatura | Parcial: o modelo de ganhadores M3 faz isso; a montagem intermediária está ao vivo, e o H10 mostrou que a chance das combinações pouco jogadas está inflada. Variar o grau de "contra o público" pelo tamanho do pool ainda não foi testado. |
| Desconfiar do longshot: em mercados de rateio, o público supervaloriza zebras | Literatura | Confere: as zebras apontadas pela Vovoteca dão certo 17,7%, contra 21,5% pela odd. |

## 3. Conclusão da frente E

- **Não achamos nenhuma prática estrangeira que seja nova e testável com os nossos dados.** As principais já
  foram testadas aqui, e as que funcionam lá dependem de algo que a Caixa não publica: a distribuição oficial das
  apostas do público.
- **O achado mais importante é econômico:** a Loteca devolve cerca de 38% do que arrecada, contra 55% a 80% nos
  jogos parecidos. Por isso nenhuma regra se paga, e o objetivo realista é render mais prêmios por real (R1,
  formato livre), não lucro.
- **Uma ideia nova, registrada para depois:** variar o quanto se joga "contra o público" pelo número de apostas do
  concurso (Clair e Letscher). Só vale testar depois de corrigir a chance das combinações pouco jogadas (H10),
  com o protocolo v2.
