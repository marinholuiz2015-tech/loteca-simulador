# Pré-registro — ineficiências da Loteca (03/12/2026)

Escrito **antes** de olhar qualquer resultado dos testes abaixo. Só foram usados, para o cálculo de poder, os
tamanhos das amostras (quantos jogos por grupo), nunca os resultados. Qualquer mudança depois de ver os
resultados fica registrada como desvio no fim deste arquivo.

## Base comum
- Jogos com odds de quinta da Arena e resultado oficial: 5.204 jogos, 383 concursos (895–1286).
- Probabilidade de referência = a do motor: `camada2.prob_mercado` (bet365 sem margem + gama 1,04).
- Grupo de liga: pela liga do jogo na sentinela (FotMob/ESPN). 4.504 jogos com liga identificada.

## Poder estatístico (efeito mínimo detectável, 80% de poder, 5% bilateral: 2,8 × erro-padrão)

| Grupo | Jogos | Diferença mínima detectável no acerto do favorito |
|---|---|---|
| Série A (Brasil) | 1.631 | 3,5 pontos |
| Série B (Brasil) | 735 | 5,2 pontos |
| Europa (ligas principais) | 666 | 5,4 pontos |
| Continentais | 401 | 7,0 pontos |
| Estaduais e regionais | 395 | 7,0 pontos |
| Copa do Brasil | 145 | 11,6 pontos |
| Série C (Brasil) | 127 | 12,4 pontos |
| Outros / sem liga | 1.104 | 4,2 pontos |

## Hipóteses e prioridade

| # | Hipótese | Magnitude plausível | Dado | Poder | Prioridade |
|---|---|---|---|---|---|
| H1 | Eficiência por liquidez: a odd de quinta é menos calibrada em ligas de pouco volume (Série B/C, estaduais, copas), com viés favorito-azarão ou empate mal precificado | 2–5 pontos por faixa | sim (5.204 jogos) | bom na Série A/B e no total; fraco em Série C e Copa do Brasil | **1** |
| H5 | Efeito de rodada: os resultados de um concurso não são independentes (zebras e empates em série na mesma rodada) | dispersão 1,1–1,3 | sim (383 concursos) | detecta dispersão ≥ 1,23 | **2** |
| H2 | Movimento quinta → fechamento prevê o resultado além da odd final; dispersão entre casas indica onde proteger | pequeno | parcial (football-data fora do repositório; Odds API só desde nov/2026) | médio | 3 |
| H3 | Popularidade por combinação (rateio): combinações com chance alta e popularidade baixa pagam mais | grande no dinheiro, raro | parcial (enquete em ~300 concursos) | **sem poder no dinheiro realizado**: ~9 catorzes em 300 concursos; só dá para medir o viés do público jogo a jogo | 4 |
| H4 | Escolha da semana: prever concursos "fácil + prêmio alto + poucos ganhadores" | grande, raro | sim | sem poder no dinheiro realizado (poucos eventos) | 5 |

## Testes pré-registrados

### H1 — `motor/lab_liquidez.py`
1. **Descritivo por grupo** (acerto do favorito × prometido; empate × prometido): diferença e valor-p;
   correção de Benjamini-Hochberg sobre todos os grupos × medidas (FDR 10%).
2. **Teste no tempo (o que decide)**: recalibração por grupo, `p'_k ∝ p_k^γ · e^{δ·[k=X]}`
   (γ = viés favorito-azarão, δ = empate), com encolhimento para o global (penalidade quadrática), aprendida
   só com concursos anteriores em blocos de 20, a partir do concurso 995.
   Métrica: ganho de log-loss sobre o motor, erro agrupado por concurso. **Sucesso: força > 2 no total e
   acerto do favorito não pior.** Também RPS e Brier.

### H5 — `motor/lab_rodada.py`
1. Dispersão dos favoritos que falham por concurso: D = Σ(X−E)² / ΣVar, com X = favoritos que não
   venceram, E e Var pela distribuição de Poisson-binomial do motor. Valor-p por simulação (10.000 concursos
   simulados com as mesmas probabilidades, independentes). Mesma coisa para o número de empates.
2. Correlação dos resíduos entre jogos do mesmo concurso (permutação entre concursos).
3. Consequência prática: frequência observada de concursos com ≥ 12 e ≤ 6 favoritos × prevista.
   **Sucesso (dependência real): valor-p < 0,05 na dispersão de favoritos ou de empates, com D ≥ 1,15.**

## Desvios em relação ao pré-registro
- 03/12/2026, depois dos testes: análise **exploratória** do grupo "Outros / sem liga" (o único com efeito que
  sobreviveu ao controle de múltiplos testes). Achado: empate subprecificado nos jogos de clubes pequenos que a
  FotMob não achava (26,1% → 31,1%, 697 jogos, consistente nos três períodos); no tempo, força +0,93 (não passa).
  Registrado em `motor/lab_liquidez.md` como exploratório.

## Confirmação pré-registrada para os próximos concursos (H1b)
- Hipótese: em jogo de clube fora da Série A/B do Brasil e das ligas principais da Europa (Série C/D, estaduais
  do interior, regionais), o empate acontece mais que a odd de quinta promete.
- Medida: empate prometido × acontecido nesses jogos, a partir do concurso 1287, sem ajuste nenhum.
- Critério: depois de 300 jogos novos (efeito mínimo detectável ~7 pontos), z > 2 → testar o ajuste de empate
  no motor pelo framework de KPIs; senão, descartar.

---

# Pré-registro H3 — rateio: popularidade do público e fechamento por valor (03/12/2026, 23h30)

Escrito antes de rodar os testes abaixo. Amostras (só contagem): 155 concursos com enquete completa do público
(Vovoteca), odds dos 14 jogos e rateio oficial (898–1284); ~3.900 linhas de enquete jogo a jogo.

## H3a — viés do público jogo a jogo (`motor/lab_rateio.py`, parte 1)
- Medida: participação do público (enquete) − probabilidade do motor, por tipo de resultado: vitória do favorito
  mandante, vitória do favorito visitante, empate, vitória do azarão. Erro agrupado por concurso.
- Estabilidade: o mesmo sinal nos três terços do tempo.
- Poder: com ~3.000 jogos, detecta diferenças de ~1 ponto.
- Sucesso: |z| > 3 e mesmo sinal nos três terços → o viés do público é mensurável e estável.

## H3b — o público prevê os ganhadores além do mercado? (parte 2)
- Modelos do log(ganhadores por aposta), aprendidos só com o passado (blocos de 20 concursos):
  M0 = só o mercado (soma do log da chance do resultado); M1 = M0 + popularidade do resultado na enquete;
  M2 = M1 + concentração (lq²) + prêmio (o modelo atual da camada 2).
- Alvos: ganhadores do 14 e ganhadores do 13 (o 13 tem muito mais dado: quase nunca é zero).
  Para o 13, a popularidade é a das 28 combinações a 1 erro do resultado.
- Métrica: erro quadrático médio do log, M1 e M2 contra M0, erro agrupado por concurso.
- Sucesso: M1 melhor que M0 com força > 2 em pelo menos um dos alvos → a popularidade acrescenta informação
  ao mercado e o fechamento por valor tem base.

## H3c — fechamento por valor × por chance (parte 3)
- R$ 2.592 (1.296 combinações), universo completo de 3^14 combinações, sem base fixa.
- Por chance: as 1.296 combinações mais prováveis. Por valor: as 1.296 de maior
  chance × prêmio ÷ (ganhadores previstos + 1), com ganhadores pelo modelo M2 aprendido só com o passado.
- Medidas: 14 e 13 feitos × esperados; prêmio realizado líquido (IR), entrando como mais um ganhador; bootstrap
  por concurso da diferença de retorno.
- Poder: SEM poder para o dinheiro realizado (155 concursos, poucos 14). Por isso o veredito usa também uma
  medida com poder: a calibração dos ganhadores previstos nas combinações escolhidas (se o modelo erra
  justamente nas combinações que o valor escolhe, o "valor" é ilusão).
- Sucesso para recomendar teste ao vivo: H3b com sucesso + ganhadores bem calibrados nas combinações escolhidas
  + retorno esperado do valor maior que o da chance. O dinheiro realizado é relatado, não decide.

---

# Pré-registro H3d — modelo de ganhadores recalibrado e montagem intermediária (03/12/2026, 23h40)

Escrito antes dos testes. Mesma base do H3 (153 concursos com enquete, odds e rateio; teste no tempo em blocos de
20 depois dos 40 primeiros).

## Recalibração do modelo de ganhadores (M3)
- O M2 prevê ~1,8 vez ganhadores demais nos resultados pouco populares. Causa provável: o número de apostas entrava
  como "deslocamento" fixo (coeficiente 1) e o preço/arrecadação mudaram no tempo.
- M3: log(ganhadores + 0,5) com o log das apostas do concurso anterior como variável livre, mais popularidade
  (lq), mercado (lp), lq², prêmio e prêmio × lq; ajustado JUNTO com os ganhadores do 13 (as 28 combinações a
  1 erro), com um indicador de faixa — o 13 dá muito mais dado sobre a popularidade.
- Critério: resíduo médio do 14 (real − previsto) dentro do erro de 95% nas três faixas de popularidade.

## Montagem intermediária
- Nota de cada combinação = log(chance) − β · log(ganhadores previstos + 1). β = 0 é a montagem por chance; β = 1, o
  valor puro. Em cada concurso, usa o MAIOR β (grade 0; 0,05; ...; 1) cuja chance de 14 fique em pelo menos 80% da
  chance de 14 da montagem por chance.
- Critérios para ir ao vivo (lado a lado, sem dinheiro a mais): M3 calibrado (acima) E retorno esperado (pelo M3)
  da intermediária maior que o da por chance. O dinheiro realizado é relatado, não decide.

## Desvio H3/H3d (03/12/2026, 23h55) — correção de erro de medida, não de critério
Na calibração, o modelo prevê log(ganhadores + 0,5) e a comparação somava 0,5 de novo (log(W + 0,5)), o que cria um
viés falso para baixo justamente nos resultados com poucos ganhadores (zebras). No retorno esperado, o divisor
era W + 1 (≈ ganhadores + 1,5) em vez de ganhadores + 1. Corrigido nos dois testes (`lab_rateio.py` e
`lab_rateio_h3d.py`) e rodado de novo; critérios, base e β iguais aos pré-registrados. Os números antigos ficam no
histórico do git.
---

# Pré-registro Fase 2 — regra semanal de jogo e meta do Luiz (04/12/2026, 00h30)

Escrito antes de rodar. Base: 231 concursos de teste (1000–1284) com odds dos 14 jogos e rateio oficial; tudo
aprendido só com concursos anteriores. Popularidade: enquete quando existe; senão, modelo da massa pelas odds
(ajustado só com concursos anteriores ao teste). Ganhadores: modelo M3 (H3d), reaprendido em blocos de 20.

## Sinais conhecidos antes do fechamento
Prêmio estimado (ou acumulado) do concurso, apostas do concurso anterior, final zero/cinco, dificuldade da grade
(derrotas esperadas do favorito) e ganhadores previstos pelo M3 para cada combinação.

## Montagens e valores
Máxima chance (as combinações mais prováveis) e valor moderado (H3d, perda máxima de 20% na chance de 14), em
R$ 200, 1.000, 2.592, 10.368 e 51.840 por semana; cartela 6+4+4 (R$ 2.592) como referência.

## Regras testadas
- A. Não jogar.
- B. R$ 200 toda semana, máxima chance.
- C. R$ 2.592 toda semana, cartela 6+4+4.
- D. Seletiva: R$ 2.592 no valor moderado só quando o retorno esperado do 14 pelo modelo for ≥ 100%; senão, nada.
- E. Seletiva + mínimo: como D, e R$ 50 de máxima chance nas outras semanas.
- F. Kelly com cofrinho: guarda R$ 200 por semana; cada semana escolhe o valor (0 a 51.840, máxima chance ou
  valor moderado) que maximiza o crescimento esperado do log do cofrinho (Kelly cheio e Kelly 1/4).

## Medidas
- Realizado (rateio oficial, IR de 30% acima da isenção, entrando como mais um ganhador): semanas jogadas, gasto,
  recebido, retorno, % de semanas com prêmio, % de meses (4 concursos) acima de R$ 5.000, prêmio do mês típico
  (mediana), maior mês, custo mensal. Intervalo por bootstrap de concursos.
- Pelo modelo (Monte Carlo com resultados sorteados das probabilidades calibradas e ganhadores pelo M3, para o 14
  e para o 13): as mesmas medidas, chance de lucro em 52 semanas e pior caminho provável (5%).
- Meta do Luiz (pergunta 6): custo mensal para chegar a 50% e a 80% dos meses acima de R$ 5.000, por montagem.

## Critérios
- Regra recomendada: a de maior crescimento esperado do cofrinho, desde que o retorno esperado das semanas
  jogadas seja ≥ 100% e o modelo de ganhadores siga calibrado nas semanas escolhidas.
- Meta do Luiz atingida se alguma regra tiver ≥ 50% dos meses acima de R$ 5.000 com retorno esperado ≥ 100%.
  Senão, reportar a regra mais próxima com menor custo e risco.

---

# Pré-registro H4 — loterias externas como banco de prova (Svenska Spel) (04/12/2026, 10h40)

Escrito antes de rodar qualquer teste, com a coleta ainda em andamento (só contagem de rodadas). Objetivo: testar
nas loterias de prognóstico suecas, com amostra muito maior, as mesmas regras de rateio que na Loteca não tinham
poder estatístico (H3c/H3d e a regra seletiva da Fase 2). Só o que passar lá fora E não piorar na Loteca entra.

## Base
- Stryktipset (rodadas 4720–4981, ~262) e Europatipset (2051–2630, ~580): 13 jogos 1X2, linha de 1 coroa, prêmios
  para 13, 12, 11 e 10 acertos. API pública `api.spela.svenskaspel.se` (rodada e rateio).
- Por jogo: distribuição OFICIAL do público no fechamento (`svenskaFolket`, ref), odds de abertura (`startOdds`),
  placar final. Por rodada: arrecadação líquida e ganhadores/prêmio de cada faixa.
- Chance real: odds sem margem pelo método de potência (o mesmo da camada 1). Jogo sem odds ou cancelado: rodada fora.
- Teste no tempo: rodadas em ordem de fechamento (os dois produtos juntos), blocos de 40 depois das 120 primeiras;
  tudo aprendido só com rodadas anteriores. Erro e intervalos por bootstrap de rodadas.

## H4a — o viés do público é o mesmo da Loteca?
- Público − chance por tipo de resultado (favorito mandante, favorito visitante, empate, azarão), erro agrupado por rodada.
- Sucesso: |z| > 3 e mesmo sinal nos três terços. Replica a Loteca se o favorito mandante for supermarcado e o azarão
  submarcado.

## H4b — modelo de ganhadores (análogo ao M3)
- log(ganhadores + 0,5) = f(log arrecadação, popularidade lq, mercado lp, lq², produto), ajustado junto para 13 e
  12 acertos (as 26 combinações a 1 erro), com indicador de faixa e de produto.
- Sucesso: resíduo médio do 13 dentro do erro de 95% nas três faixas de popularidade.

## H4c — montagens com o mesmo dinheiro (1.296 linhas por rodada, universo completo de 3^13)
1. Máxima chance: as 1.296 combinações mais prováveis.
2. Intermediária (H3d): nota = log(chance) − β·log(ganhadores previstos + 1), maior β com chance de 13 ≥ 80% da máxima.
3. Redução sueca "contra o público": das combinações em ordem de chance, só as que têm pelo menos m resultados
   diferentes do favorito do público; maior m com chance de 13 ≥ 80% da máxima (mesmo piso da intermediária).
- Prêmio realizado: em cada faixa acertada, prêmio da faixa × ganhadores ÷ (ganhadores + 1) (entra como mais um
  ganhador); faixa sem ganhador usa a fração mediana da arrecadação que essa faixa recebeu nas rodadas anteriores.
- Medida principal (com poder aqui, porque 10 a 12 acertos pagam com frequência): retorno realizado por coroa;
  diferença intermediária − máxima e sueca − máxima, intervalo de 95% por bootstrap.
- Sucesso de uma montagem: diferença > 0 com intervalo de 95% acima de zero.

## H4d — escolher a rodada pelo retorno esperado funciona?
- Retorno esperado pelo modelo (H4b) da montagem intermediária em cada rodada. Compara o retorno realizado no quartil
  de maior retorno esperado contra os outros três quartis, e a inclinação realizado × esperado.
- Sucesso: quartil de cima com retorno realizado maior, intervalo de 95% da diferença acima de zero.

## O que volta para a Loteca
- H4c com sucesso para a intermediária → o valor moderado passa de "lado a lado" para montagem recomendada nas
  semanas jogadas. Sucesso para a sueca e ela melhor que a intermediária → entra como montagem nova, testada na
  base da Loteca (não pode piorar o retorno realizado nem a chance de 14 além do piso).
- H4d com sucesso → reforça a regra seletiva da Fase 2; fracasso → a regra seletiva fica só em prova, sem destaque.

## Desvio H4 (04/12/2026, 11h15) — registro de transparência
- Antes da coleta terminar, o teste foi rodado uma vez com 558 rodadas, só para depurar o código. Critérios, base e
  montagens não mudaram depois disso; o resultado oficial é o da base completa (776 rodadas).
- 60 rodadas têm jogo adiado/interrompido decidido por sorteio (sem placar final): ficam fora, como "jogo cancelado".

# Pré-registro H4e — a redução "contra o público" na Loteca (04/12/2026, 11h20)

Escrito depois do H4 (a redução ganhou da máxima chance lá fora, sem ganhar da intermediária) e antes de rodar na
Loteca. Base e medida idênticas ao H3d (`motor/lab_rateio_h3d.py`): 113 concursos no tempo, universo 3^14, prêmio
líquido de IR entrando como mais um ganhador.
- Montagem: das combinações em ordem de chance, só as com pelo menos m resultados diferentes do favorito do público
  (enquete); maior m com chance de 14 ≥ 80% da máxima. Orçamentos R$ 2.592 (1.296 combinações) e R$ 200 (100).
- Critérios para ir ao vivo lado a lado (sem dinheiro a mais): ganhadores previstos (M3) menores que os da máxima
  chance E retorno realizado da redução não menor que o da máxima chance (diferença média ≥ 0 nos dois orçamentos).
  Sem poder para provar ganho na Loteca: a prova continua sendo a base sueca (H4c) mais a conferência ao vivo.

---

# Pré-registro H6 — o modelo de ganhadores nas semanas de prêmio alto (04/12/2026, 11h50)

Escrito antes do teste. Já visto (diagnóstico, registrado aqui por transparência): na Loteca, o resíduo do M3 para os
ganhadores do 14, no tempo, fica dentro do erro nos quatro quartis de prêmio estimado (quartil de cima, R$ 1,5–12,5
mi: +0,08 ± 0,29), e as apostas sobem ~25% nessas semanas. A suspeita é que o "prometeu R$ 80 mil, vieram R$ 17 mil"
da Fase 2 seja sorte (o valor esperado vem quase todo de 14 raros), e não erro do modelo.

## Loteca (`motor/lab_premio_alto.py`, mesma base e montagem da Fase 2: valor moderado R$ 2.592, concursos 1000+)
- H6a: nas semanas com retorno esperado ≥ 100%, separar o esperado em parte do 14 e parte do 13; número esperado de 14
  e chance de zero 14; chance, pelo modelo (sorteios independentes por semana), de o total recebido ficar no realizado
  ou abaixo (valor-p unilateral).
- H6b (com poder): parte do 13 — recebido × esperado em todas as semanas e no quartil de prêmio mais alto, com o
  percentil do realizado na distribuição do modelo.
- H6c: resíduo do log dos ganhadores do 14 e do 13 por quartil de prêmio estimado.

## Base sueca (`coleta/dados/svenska_rodadas.jsonl`, modelo do H4b no tempo)
- "Prêmio alto" = rodada logo depois de uma rodada do mesmo produto sem ganhador do 13 (o prêmio acumulou), informação
  conhecida antes. H6d: resíduo dos ganhadores do 13 nessas rodadas × nas outras; acertos de 13 da intermediária
  esperados × feitos nessas rodadas.

## Critérios e consequências
- Modelo mantido nas semanas de prêmio alto se: valor-p do H6a ≥ 0,05 E realizado do 13 (H6b) dentro do intervalo de
  95% do modelo no quartil de cima E resíduos (H6c e H6d) dentro do erro. Aí a regra seletiva continua, com o aviso
  do painel trocado pelo resultado deste teste.
- Se falhar: M4 = M3 + indicador de prêmio alto (quartil de cima, aprendido só com o passado), testado do mesmo jeito.
  Se o M4 também falhar, ou se com ele nenhuma semana passar de 100%, a regra seletiva sai do painel como
  recomendação e fica só em observação.

---

# Pré-registro H7 — existe um tipo de semana em que o sistema se paga? (04/12/2026, 13h30)

Escrito antes de rodar. Pergunta: juntando as três alavancas (prêmio acumulado, público concentrado nos favoritos,
grade difícil), existe um tipo de semana, conhecido ANTES dos jogos, em que a montagem do sistema devolve ≥ 100% do
que custa, de forma estável, na Loteca e na base sueca?

## Bases e montagem
- Loteca: concursos 1000+ (base da Fase 2 / H6), valor moderado de R$ 2.592, prêmio líquido de IR entrando como mais
  um ganhador (mesma conta do H6).
- Suécia: 776 rodadas (H4), intermediária com 1.296 linhas, prêmio das faixas 13 a 10 (mesma conta do H4c).
- Tudo aprendido só com o passado (modelos de ganhadores reajustados em blocos, como no H6 e no H4).

## Variáveis da semana (todas conhecidas antes dos jogos)
- Prêmio alto. Loteca: prêmio estimado ÷ arrecadação do concurso anterior. Suécia: rodada logo depois de uma sem
  ganhador do 13 (acumulou).
- Público concentrado: média, nos 14 (13) jogos, da maior fatia do público (enquete Vovoteca; sem enquete, a
  popularidade estimada que o motor já usa). Suécia: distribuição oficial.
- Grade difícil: soma da entropia das chances do mercado nos jogos.

## Segmentos (fixos, definidos aqui)
S0 todas · S1 prêmio alto · S2 público concentrado · S3 grade difícil · S4 S1∩S2 · S5 S1∩S3 · S6 S2∩S3 · S7 S1∩S2∩S3.
"Alto/concentrado/difícil" = terço de cima, com os cortes calculados SÓ nas rodadas de treino (Suécia: prêmio alto
é o indicador de acumulou).

## Treino e teste
- Rodadas em ordem de tempo: 60% iniciais = treino, 40% finais = teste (em cada base).
- No treino escolhe-se o segmento de maior retorno realizado, entre os que têm ≥ 15 rodadas de treino.
- No teste mede-se esse segmento: retorno realizado, e a diferença para S0 com IC 95% por bootstrap de rodadas.
- Também reportado: "multiplicador" = retorno do sistema ÷ retorno do apostador médio (o que o prêmio pagou ÷
  arrecadação) no mesmo conjunto de rodadas.

## Critérios
- **Caminho encontrado:** no teste, o segmento escolhido devolve ≥ 100% nas DUAS bases, e a diferença para S0 tem
  IC 95% acima de zero em pelo menos uma delas. → a regra da semana passa a usar o segmento (pré-registro de
  implementação separado, medido ao vivo).
- **Melhora sem fechar:** diferença para S0 com IC acima de zero, mas retorno < 100%. → o segmento vira informação no
  painel (onde a semana se situa), sem mudar a regra.
- **Sem caminho:** nenhuma das duas. → o teto fica documentado com números; a regra atual continua.
- Os outros segmentos no teste são exploratórios (não decidem nada).

---

# Pré-registro H8 — proteção por motivação na montagem (04/12/2026, 14h10)

Escrito antes de rodar. Pedido do Luiz: transformar em jogo a leitura de motivação (Flamengo já campeão, times na luta
contra o rebaixamento). Não mexe na probabilidade do motor (o sinal tem força 1,8 < 2, `motor/motivacao.md`): muda só
ONDE a cartela gasta a cobertura.

## Regra
- "Jogo com alerta" = pela tabela de antes do jogo (mesma lógica de `motor/motivacao.py`, football-data, 10 rodadas
  ou menos): um time sem nada em jogo e o outro não, OU um time na luta contra o rebaixamento.
- Proteção: jogo com alerta marcado como SECO vira DUPLO (favorito + empate; se o favorito for o empate, empate + o
  mais provável dos outros). Para manter o preço, o DUPLO sem alerta de maior chance do favorito vira SECO no
  favorito. Sem duplo sem alerta para trocar, aquele jogo fica como estava.
- Cartelas testadas (estrutura fixa, mesmo custo): 6+4+4 (R$ 2.592) e 4 duplos + 5 triplos (R$ 7.776), montadas
  como na conferência (`camada2.cartela`, odds de antes do jogo).

## Base
Concursos da Loteca com odds dos 14 jogos e resultado; cada jogo casado com o football-data pela data (±2 dias) e
pelos nomes (semelhança ≥ 0,8 nos dois times). Só entram na medida os concursos em que a regra muda a cartela.

## Medida principal (com poder: conta jogo a jogo)
Em cada troca: GANHO se o resultado do jogo com alerta foi a opção acrescentada; PERDA se o resultado do jogo
rebaixado foi a opção retirada. Teste do sinal (binomial) entre ganhos e perdas.
- **Aprovada** se ganhos > perdas com p < 0,05 (unilateral) somando as duas cartelas sem contar a mesma troca duas
  vezes (cada par de jogos conta uma vez), E o retorno realizado (rateio, líquido de IR) da cartela protegida não for
  menor que o da original nos concursos alterados.
- Aprovada → entra na montagem do jogo da semana (aviso no painel em cada jogo protegido) e é medida ao vivo.
- Ganhos > perdas sem significância → fica em observação, mostrada no painel como sugestão, sem mudar a cartela.
- Caso contrário → descartada (documentada).

---

# Pré-registro C — sinais fracos somados com encolhimento (04/12/2026, 20h)

Escrito antes de rodar. Frentes A e B do prompt de melhoria: A já está no ótimo (a combinação ideal escolhe as
combinações mais prováveis; nenhuma montagem do mesmo valor tem chance de 14 maior — `motor/combinacao_ideal.py`);
B já foi testada (H1: odd tão eficiente nos estaduais e na Série B quanto na Série A, força +0,31; H1b em contagem
ao vivo). Esta é a frente C.

## Por que de novo
O teste "todos os KPIs juntos" (`motor/kpis.md`, força −2,5) usou ridge fixo e fraco (λ = 3) em todos os KPIs
medidos, inclusive os que atrapalham. Nunca foi testado: intensidade do encolhimento escolhida só com o passado, nem
pesos por grupo de competição com encolhimento para um peso comum.

## Base e medida
- Mesma base e mesmo teste no tempo de `motor/kpis.py` (arena_odds + sentinela_jogos; calibração da odd e pesos
  reaprendidos a cada 10 concursos só com concursos anteriores; teste a partir de 1/3 dos concursos).
- Grupo de competição pelo código da liga (sentinela): Brasileirão A/B/C; estaduais e copas nacionais; Europa;
  copas internacionais e seleções; sem liga.
- **C1:** todos os KPIs medidos, λ escolhido em {3, 30, 100, 300, 1000} em cada re-treino por validação interna
  no tempo (últimos 25% dos concursos do treino), e re-ajuste com o λ escolhido em todo o treino.
- **C2:** como C1, mais desvios por grupo (peso = comum + desvio do grupo), com o desvio encolhido pelo mesmo λ
  escolhido × 3.
- Medidas contra o mercado (odd de quinta calibrada): força (ganho de log-loss ÷ erro), acerto do favorito, Brier,
  RPS e acerto seletivo (top 4, 6, 8 e 10 jogos mais confiáveis de cada concurso).

## Critério (dois testes → correção de Bonferroni)
- Entra no motor a variante com **força ≥ 2,24** e acerto do favorito ≥ o do mercado (mesma regra de ligar de
  `kpis.py`). Se as duas passarem, a de maior força. Senão, nada muda e o resultado vai para o placar de observação.

---

# Protocolo v2 — como as próximas frentes são decididas (04/12/2026, 20h40)

Aprovado pelo Luiz. Vale daqui em diante; não muda nenhum veredito anterior.

1. **Regra gravada antes** (como sempre).
2. **Teste em escada:** quando uma sessão tem mais de uma ideia, a ordem é gravada antes; cada degrau só é testado
   se o anterior passar (ou é testado com o modelo antigo, se assim estiver gravado). Cada degrau usa força ≥ 2,
   sem correção de Bonferroni, porque a escada controla o erro.
3. **Medida que sai toda semana:** o que decide é uma medida com poder (erro na previsão de ganhadores, log-loss,
   retorno esperado no modelo calibrado, 13 feitos). O dinheiro realizado vai no relatório só como conferência.
4. **Cofre:** os concursos a partir do **1287** não entram em nenhum ajuste nem em nenhuma escolha de regra. São a
   confirmação final.
5. **Três saídas:** **entra** (força ≥ 2 no histórico e confirmação no cofre, com pelo menos 10 concursos e
   efeito no mesmo sentido); **sombra** (passou no histórico, cofre ainda curto: roda no painel ao lado da
   montagem atual, sem dinheiro a mais); **descarta**.

# Pré-registro H9 — índice de torcida por clube (04/12/2026, 20h40)

Escrito antes de rodar. Primeiro degrau da escada H9 → H10 (H10 = montagem pelo retorno do 14 + 13; será testada
com o modelo de popularidade que sair daqui: o de torcida se H9 ficar em sombra ou entrar, o atual se descartar).

## Ideia
O público não marca só o favorito; marca o time de massa. Hoje, nos jogos sem enquete, a popularidade vem só da
odd (`camada2.massa_estimada`: q ∝ p^k · e^{b1 no 1, b2 no 2}). H9 acrescenta um índice por clube.

## Modelos
- **A (atual):** z = k·log p + (b1, 0, b2); q̂ = softmax(z).
- **B (torcida):** z = k·log p + (b1 + t[mandante], 0, b2 + t[visitante]); um único índice t por nome de clube
  (o mesmo em casa e fora), com penalidade L2 λ·Σt². λ escolhido em {1, 3, 10, 30, 100} em cada re-treino por
  validação interna no tempo (últimos 25% dos concursos do treino) e re-ajuste com o λ escolhido em todo o treino.
  Clube sem jogo no treino: t = 0. Nomes como na Arena (ATLETICO, BOTAFOGO etc. são ambíguos; fica como está).
- Ajuste por entropia cruzada com a enquete como rótulo suave (Σ q·log q̂), L-BFGS.

## Degrau 9a — prever a enquete jogo a jogo (portão)
- Base: jogos com enquete Vovoteca, odds de quinta e resultado (3.702 jogos, 290 concursos), só concursos < 1287.
- Teste no tempo: blocos de 20 concursos depois dos 40 primeiros; A e B reajustados só com concursos anteriores.
- Medida: Δ = entropia cruzada(A) − entropia cruzada(B) por jogo; força = média ÷ erro-padrão agrupado por concurso.
- **Passa se força ≥ 2.** Se não passar: H9 descartada e o 9b não roda.

## Degrau 9b — prever quantos ganham (o que decide)
- Base: concursos < 1287 com as 14 odds, resultado, rateio e prêmio/apostas do concurso anterior, em que **pelo
  menos um jogo não tem enquete** (é só aí que A e B diferem). Popularidade de cada jogo: enquete quando existe;
  senão A ou B (ajustados só com concursos anteriores).
- Ganhadores: modelo M3 (`lab_rateio_h3d`), coeficientes ajustados só com concursos anteriores de enquete completa;
  só testa concursos com pelo menos 40 desses no treino.
- Medida: por concurso, d = média, no 14 e no 13, de [erro²(A) − erro²(B)] do log(ganhadores + 0,5);
  força = média ÷ erro-padrão.
- **Passa se força ≥ 2.** O 14 e o 13 separados vão no relatório.

## Saída
- 9a e 9b passam → **sombra** (o cofre a partir do 1287 ainda não tem 10 concursos com rateio); entra quando o
  cofre confirmar.
- Qualquer degrau falha → **descarta**; H10 roda com a popularidade atual.

# Pré-registro H10 — montagem pelo retorno do 14 + 13 (04/12/2026, 20h50)

Escrito antes de rodar. Segundo degrau da escada H9 → H10. H9 foi descartada, então H10 usa a popularidade atual
(enquete; jogo sem enquete pela odd).

## Ideia
A montagem intermediária atual (H3d, ao vivo) só olha o 14 e usa uma regra fixa (perder no máximo 20% da chance de
14). Cada combinação jogada é uma aposta separada: paga o 14 se for o resultado e paga o 13 se estiver a um erro dele.
Então o retorno esperado é **somável por combinação**, e a montagem ótima é escolher as K de maior retorno:

- R(s) = p(s) · L(prêmio14 ÷ (W14(s) + ½)) + Σ_{o a um erro de s} p(o) · L(prêmio13 ÷ (W13(o) + ½))
- p = chance do mercado (motor); W14, W13 = ganhadores previstos pelo M3 (o mesmo do H3d; W13(o) usa a
  popularidade das 28 combinações a um erro de o); L = prêmio líquido de IR (`camada3.liquido`).
- prêmio14 estimado = o do M3 (estimado/acumulado do concurso anterior); prêmio13 estimado = mediana de
  (pool do 13 ÷ arrecadação) nos concursos de treino × arrecadação do concurso anterior.
- Sem piso de chance de 14: é a conta que decide.

## Base e teste
- Mesma base do H3d (`lab_rateio.carregar`: enquete completa, odds, rateio), só concursos < 1287 (cofre).
- Teste no tempo: blocos de 20 depois dos 40 primeiros; M3 e razão do 13 só com concursos anteriores.
- Montagens comparadas com o mesmo dinheiro: C (máxima chance), I (intermediária atual, H3d), **V (H10)**.
  Principal: **R$ 2.592** (mesma base do H3d). R$ 200 vai no relatório.

## Critério (os três para sair em sombra)
1. **Calibração do 13** (o termo novo de que V depende): resíduo médio do log dos ganhadores do 13
   (real − previsto pelo M3) dentro do erro de 95% nas três faixas de popularidade do resultado.
2. **Ganho no retorno esperado**, com a mesma conta (14 + 13, líquido) para todas: R(V) − R(I) ≥ **+10 pontos
   percentuais** do valor apostado, na média dos concursos testados, a R$ 2.592.
3. **Conferência no realizado:** diferença de retorno realizado V − I com força > −2 (não pode ser
   significativamente pior). 14 e 13 feitos vão no relatório.

## Saída
- Os três passam → **sombra** (o cofre ainda não tem 10 concursos): V roda no painel ao lado da intermediária,
  sem dinheiro a mais, e entra quando o cofre confirmar.
- Qualquer um falha → **descarta**; a intermediária atual continua.
- Limite conhecido: o retorno esperado de V é otimista (é o próprio critério que ela maximiza). O critério 1 e o
  realizado são as defesas contra isso.

## Desvio — H10 (04/12/2026, 21h10)
H10 saiu em sombra pelas regras gravadas. A conferência dos 13 feitos (que o pré-registro mandava reportar) mostrou
a chance do mercado inflada nas combinações pouco jogadas (H10: 47% dos 13 esperados, força −2,1; intermediária:
58%, força −2,4). Decisão: a H10 fica em sombra **só no relatório**, sem card no painel, até o teste H11 (corrigir a
chance das combinações pela popularidade). O veredito gravado não muda.

# Pré-registro H11 — gasto flexível pela expectativa (14 + 13), custo-benefício e risco (04/12/2026, 21h20)

Escrito antes de rodar. Pedido do Luiz: o teto da semana pode variar com a expectativa de ganho; o 13 entra na
conta e na contagem; regras flexíveis, com custo-benefício e risco medidos. Motivado por uma conta exploratória
(gastar mais nas grades fáceis, com o mesmo dinheiro total, dobrou os 14 esperados), feita com o limite escolhido
olhando o período todo; aqui o limite vem só do passado.

## Base
- Concursos < 1287 (cofre) com as 14 odds, resultado, rateio (pool do 14 e do 13) e rateio do concurso anterior:
  271 concursos. Testados: os que têm pelo menos 40 concursos de enquete completa antes (para o M3) e pelo menos
  30 concursos testáveis antes (para os limites).
- Popularidade: enquete quando existe; senão a popularidade pela odd (modelo A do H9), ajustada só com o passado.
- Ganhadores do 14 e do 13: M3 (H3d/H10), ajustado só com concursos anteriores; prêmio do 13 estimado como no H10.
- Combinações sempre escolhidas **dentro das 1.296 mais prováveis** (a região em que a chance do mercado se mostrou
  confiável no H10: 13 feitos = 81% do esperado, força −0,9). Cada combinação custa R$ 2.

## Regras comparadas (orçamento médio = R$ 200 por semana nas regras flexíveis)
- **R0 (hoje):** R$ 200 toda semana, as 100 combinações mais prováveis.
- **R1 (frequência):** toda combinação com chance ≥ τ1; teto R$ 1.000. τ1 = o limite que, nos concursos testáveis
  anteriores, daria gasto médio de R$ 200.
- **R2 (custo-benefício):** toda combinação (entre as 1.296 mais prováveis) cujo retorno esperado próprio — 14 + 13,
  líquido de IR — seja ≥ τ2; teto R$ 2.592. τ2 escolhido do mesmo jeito (gasto médio de R$ 200 no passado).
- **R3 (custo-benefício com risco):** R2 com teto de R$ 1.000 na semana.

## Medidas (por regra, nas mesmas semanas)
- Gasto total; 14 esperados e feitos; bilhetes com 13 esperados e feitos; semanas com algum prêmio; retorno
  esperado (M3) e realizado.
- **Risco:** maior queda acumulada (dinheiro), maior sequência de semanas jogadas sem prêmio, maior gasto numa
  semana, % de semanas jogadas.

## Critério (contra R0, por real gasto)
- **R1 em sombra** se: 14 esperados por real ≥ **1,5×** os de R0 **e** (14 + bilhetes com 13) feitos por real não
  significativamente piores que R0 (força > −2, diferença por semana normalizada pelo gasto total).
- **R2 e R3 em sombra** se: retorno esperado por real ≥ R0 **+ 10 pontos** **e** retorno realizado não
  significativamente pior (força > −2) **e** bilhetes com 13 feitos ≥ 70% dos esperados (defesa contra a
  miragem do H10).
- Nenhuma entra sem o cofre (10+ concursos a partir do 1287). Sombra = aparece no painel como sugestão de gasto da
  semana, ao lado da R$ 200 fixa, sem dinheiro a mais até o cofre confirmar.

## Desvio — H11 (04/12/2026, 21h40)
R1, R2 e R3 saíram em sombra pelas regras gravadas. Só a R1 vai ao painel (sugestão de valor da semana, sem dinheiro
a mais): R2 e R3 gastaram o dobro do orçamento previsto (o limite tirado do passado não segurou a média em R$ 200) e
dependem do retorno do modelo de ganhadores, que mostrou otimismo no H10. Ficam em sombra só no relatório.

# Pré-registro H15 — desdobres robustos (04/12/2026, 22h35)

Escrito antes de rodar. Pedido do Luiz: desdobres mais robustos. O que já se sabe: as combinações mais prováveis são
o máximo para a chance de 14 (`combinacao_ideal`); a máxima chance de 13 ou 14 já existe e empatou com ela em 306
concursos (`combinacao_ideal_historico.md`). Aqui entram três desdobres novos.

## Base
- Concursos < 1287 com as 14 odds e resultado; dinheiro só onde há rateio (pool e ganhadores do 14 e do 13).
- Chance de cada combinação = produto das chances do motor (`camada2.prob_mercado`). Nada de popularidade.
- Mesmo dinheiro para todos: **R$ 200 (100 combinações, principal)** e R$ 1.000 (500, no relatório).

## Desdobres
- **D1 (referência):** as K combinações mais prováveis (máxima chance de 14).
- **D2:** máxima chance de terminar com pelo menos um 13 ou 14 (guloso, entre as 20.000 mais prováveis).
- **D3 (prêmio do 13):** as K de maior p(s)·A14 + p13(s)·A13, em que p13(s) = chance de a combinação fazer 13
  e A14, A13 = medianas dos prêmios líquidos do 14 e do 13 nos concursos anteriores (só o passado).
- **D4 (garantia de 13):** secos no favorito e um código de cobertura (raio 1, guloso) nos n jogos mais incertos;
  n = o maior que cabe no valor. Garante 13 se os secos baterem e o resultado cair nos jogos cobertos.

## Medidas
- Por concurso: 14 feitos e esperados; bilhetes com 13 feitos e esperados; semana com prêmio (13+) feita e
  esperada; dinheiro realizado (14 + 13, líquido de IR). Risco: maior seca de prêmio e maior queda.

## Critério (cada desdobre contra D1, a R$ 200)
1. **Ganho no que é frequente:** semanas com prêmio esperadas ≥ **1,2×** D1 **ou** bilhetes com 13 esperados
   ≥ **1,3×** D1.
2. **Realizado confere:** semanas com prêmio feitas ÷ esperadas ≥ 0,7.
3. **Não perde no realizado:** força > −2 nas semanas com prêmio e no dinheiro, em pares por concurso contra D1.
- Os três → **sombra** (painel mostra o desdobre ao lado do jogo da semana, sem dinheiro a mais, até 10 concursos
  do cofre). Senão, **descarta**. Três desdobres: a régua de ganho é de tamanho, não de significância; as forças
  de conferência valem para os três.

# Pré-registro H16 — a maneira completa de jogar: R1 + prêmio da semana, com freio de orçamento (04/12/2026, 22h50)

Escrito antes de rodar. O que já está decidido pelos testes: **formato** = combinações mais prováveis (H15: nenhum
desdobre bate); **quanto** = R1, mais nas grades fáceis (H11, sombra); **odd** = a mais recente disponível
(`hora_da_odd.md`: média do mercado no fechamento, força +2,85). Falta o que a R2 tentou e não conseguiu por falta
de freio: gastar mais quando o prêmio da semana é grande.

## Regras (mesmas semanas, todas escolhendo as combinações mais prováveis)
- **P0:** R$ 200 fixos.
- **P1 (= R1):** toda combinação com chance ≥ τ1; teto R$ 1.000.
- **P2 (R1 + prêmio):** toda combinação com chance × prêmio estimado da semana (estimado/acumulado divulgado antes
  do concurso) ≥ τ2; teto R$ 1.000; **freio:** se o gasto acumulado passar de 1,15 × R$ 200 × semanas jogáveis
  até ali, a semana joga pela P1.
- τ1 e τ2 escolhidos só com o passado (gasto médio de R$ 200), a partir de 30 semanas de histórico.

## Base
Concursos < 1287 com as 14 odds, resultado, rateio do concurso e prêmio estimado do anterior.

## Critério (P2 contra P1)
1. Freio funciona: gasto médio de P2 entre R$ 170 e R$ 230 por semana.
2. Prêmio bruto esperado por real (Σ chance × prêmio estimado ÷ gasto) ≥ **1,2×** o da P1, sem perder mais de 10%
   dos 14 esperados.
3. Dinheiro realizado por real com força > −2 contra a P1.
- Os três → **sombra**; senão, **descarta** e a maneira de jogar fica P1. Limite conhecido: prêmio bruto não
  desconta a divisão com outros ganhadores (semanas de prêmio alto também atraem mais apostadores); por isso o
  dinheiro realizado é conferido.

## H16b — freio na própria R1 (04/12/2026, 23h00, escrito depois do H16 e antes de rodar o H16b)
O H16 mostrou que a R1 (P1), com o limite tirado de todo o passado, gastou R$ 316 por semana em média nestas
semanas (no H11, R$ 238): as grades mudaram com o tempo e o limite antigo ficou frouxo. Teste do conserto:
- **P1j:** limite τ1 tirado só das **últimas 52 semanas** (janela móvel), teto R$ 1.000.
- **P1f:** P1 com o freio do H16 (gasto acumulado ≤ 1,15 × R$ 200 × semanas; se passar, joga R$ 200 fixos).
- Critério para substituir a R1 do painel: gasto médio entre R$ 170 e R$ 230 **e** 14 esperados por real ≥ 1,3× os
  de P0. Se as duas passarem, a de mais 14 esperados por real. Se nenhuma, a R1 continua em sombra com o aviso de
  que gasta acima do orçamento.

# Pré-registro S1 — semanas de sobra: dá para saber antes? (04/12/2026, 23h25)

Escrito antes de rodar. Frente 1 de `claude/prompt_retorno_100.md`.

## Ideia
Em parte das semanas o prêmio em jogo (pool do 14 + pool do 13) passa do total apostado, por causa do acúmulo.
Nessas semanas a régua para empatar cai. Antes de testar como jogar nelas (frente 2), é preciso saber se dá para
reconhecê-las **antes** do fechamento.

## Base
Concursos 1150 a 1286 (cofre fora) com rateio do concurso e do anterior.

## Medidas
- **Razão real** = (pool do 14 + pool do 13) ÷ arrecadação do concurso.
- **Razão prevista** (só com o que se sabe antes): (prêmio estimado do 14 divulgado no concurso anterior + 5,8% ×
  arrecadação prevista) ÷ arrecadação prevista; arrecadação prevista = mediana das 4 anteriores; 5,8% = mediana do
  pool do 13 sobre a arrecadação nos concursos anteriores (recalculada só com o passado).
- Correlação de postos (Spearman) entre prevista e real; entre as semanas marcadas (prevista ≥ 1,0): quantas
  tiveram real ≥ 0,9; quantas semanas são marcadas.

## Critério para seguir para a frente 2
Spearman ≥ 0,7 **e** pelo menos 70% das semanas marcadas com razão real ≥ 0,9 **e** pelo menos 5% das semanas
marcadas. Senão: as semanas de sobra não são previsíveis com o que se sabe antes, e a frente 2 muda de desenho.
Fica só no relatório (sem dinheiro, sem painel): é um estudo de reconhecimento.

# Pré-registro S2 — quanto rendem as montagens conforme a semana fica "de sobra" (04/12/2026, 23h35)

Escrito antes de rodar. Frente 2 de `claude/prompt_retorno_100.md`, com o desenho novo pedido pelo S1 (razão
prevista como número contínuo, agrupada nas mesmas faixas do S1, gravadas antes).

## Base
Concursos 1150 a 1286 com o modelo de ganhadores disponível (40+ concursos de enquete completa antes), as 14 odds,
resultado e rateio. Razão prevista = a do S1 (só com o que se sabe antes).

## Montagens (R$ 200 por semana, sempre dentro das 1.296 combinações mais prováveis)
- **M1:** as 100 mais prováveis.
- **M3:** as 100 de maior retorno esperado próprio (14 + 13, líquido, modelo M3 com a popularidade atual), entre
  as 1.296 mais prováveis (a região em que a chance do mercado se mostrou confiável).

## Medidas por faixa de razão prevista (abaixo de 0,5; 0,5 a 0,8; 0,8 a 1,0; 1,0 ou mais)
Retorno esperado pelo modelo; retorno realizado; bilhetes com 13 feitos × esperados; o que o apostador médio
recebeu de fato.

## Critério (semanas com razão prevista ≥ 0,8)
1. Retorno esperado médio da M3 ≥ **100%**.
2. Calibração: bilhetes com 13 feitos ÷ esperados ≥ 0,7 nessas semanas **e** dinheiro realizado − esperado com
   força > −2 (o modelo não pode prometer mais do que entrega).
- Os dois → **sombra**: o painel passa a mostrar "semana de sobra: jogar a M3" quando a razão prevista passar de
  0,8, sem dinheiro a mais até o cofre (10 semanas de sobra a partir do 1287). Senão, **descarta** e o relatório
  diz quanto falta.

# Pré-registro V1 — as VOVOPREVISÕES preveem os ganhadores melhor que o nosso modelo? (04/12/2026, 23h59)

Escrito antes de olhar os números coletados (a coleta roda enquanto este texto é gravado).

## Por que importa
A Vovoteca calcula as previsões a partir das cédulas inteiras da enquete dela (cada voto tem os 14 jogos). Isso
captura algo que nós não temos: como as escolhas do público andam juntas entre os jogos. Se a previsão dela
acerta mais que o nosso M3, esse dado tem valor; as contagens de "vivas" jogo a jogo viram a fonte para corrigir
a popularidade das combinações pouco jogadas (o que faltou no S2).

## Base
`coleta/dados/vovoteca_previsoes.csv` (posts e comentários do próprio site, API pública), previsão final de cada
concurso (depois do 14º jogo; se houver mais de uma, a última publicada antes do rateio... na prática, a última
do concurso). Rateio oficial de `camada2.rateio()`. Concursos < 1287.

## Comparação
- Vovoteca: meio da faixa publicada; "acima de N" → N; "acumulado" → 0.
- Nosso: M3 no resultado real, ajustado só com concursos anteriores (40+ de enquete completa); popularidade =
  enquete quando existe, senão a popularidade pela odd (modelo A do H9).
- Medida: erro² de log(ganhadores + 0,5), por faixa (14 e 13), nos mesmos concursos; força = média da diferença
  (nosso − Vovoteca) ÷ erro-padrão.

## Critério
- **Vovoteca melhor no 13 com força ≥ 2** (o 13 é o mais frequente e o que decide): o dado dela tem valor →
  próximo passo é usar as "vivas" jogo a jogo para calibrar como as escolhas do público andam juntas.
- Caso contrário: as previsões dela não acrescentam ao nosso modelo, e a peça que falta continua indisponível.
- O 14 vai no relatório.

## Desvio — V1 (05/12/2026, 00h30)
O leitor das VOVOPREVISÕES tinha um erro (em "14 ACERTOS: 3 A 5 APOSTAS ... 13 ACERTOS: ENTRE 80 E 120", lia a
faixa do 13 para o 14; e não lia "0A 1"). Corrigido e os textos já gravados foram relidos, sem nova coleta.
Resultado antes: −6,47 (14) e −1,97 (13); depois: −1,37 e −1,96. Veredito igual: não passa.

# Pré-registro H21 — Regra do Luiz: cartão perfeito como termômetro + desdobre de 13+ só nas semanas de chance (05/12/2026, 17h)

Escrito antes de rodar `motor/lab_regra_luiz.py`. Pedido do Luiz: banca de risco de R$ 1.000; jogar só quando a
semana tiver chance; o cartão perfeito diz se a semana vale; o desdobre é assertivo (13+ ou 14); formato e valor
mudam com a semana (nada de R$ 200 fixo nem 6+4+4 fixa).

## Transparência (o que já foi visto antes deste texto)
Em 05/12 à tarde, numa conversa, rodei uma conta exploratória com os números do H15 (`lab_desdobres.json`):
jogando só quando a chance de prêmio do D2 estava entre as 10% maiores das semanas anteriores, o D2 a R$ 200 teria
devolvido 210% (33 semanas, 10 com prêmio; sem o maior prêmio, 1210, 45%) e o D1 7%. Este teste **não é cego** a
essa conta. Por isso: o termômetro aqui é outro (o cartão perfeito), o desdobre é outro (guloso entre 20.000, não
3.000), os critérios ficam gravados agora, e a palavra final é do cofre (1287+).

## Base
Concursos < 1287 com as 14 odds e resultado (`lab_desdobres.carregar`); dinheiro só onde há rateio. Chance de cada
combinação = produto das chances do motor (`camada2.prob_mercado`). Teste no tempo: cada semana só compara com as
anteriores (mínimo 40 semanas de histórico).

## Termômetro (cartão perfeito)
T = maior chance de o resultado cair inteiro dentro de um cartão de secos, duplos e triplos com no máximo 7.776
combinações (o tamanho de 4 secos + 5 duplos + 5 triplos). O formato é o melhor da semana (programação dinâmica,
duplo = os dois resultados mais prováveis), não fixo.
**Semana liberada:** T ≥ percentil 90 de T nas semanas anteriores. (Percentil 80 vai no relatório, sem decidir.)

## Valor e desdobre
- Valor: R$ 1.000 se T ≥ percentil 95 do passado; R$ 500 se entre 90 e 95. Teto R$ 1.000 (a banca).
- Desdobre principal: máxima chance de pelo menos um 13+ (guloso entre as 20.000 combinações mais prováveis).
  Comparação no relatório: as mais prováveis (máxima chance de 14), mesmo valor, mesmas semanas.

## Banca (relatório, na ordem real dos concursos)
R$ 1.000 iniciais; se a banca não paga o valor da semana, joga o maior valor que cabe entre R$ 500 e R$ 200; abaixo
de R$ 200, para. 50% de cada prêmio líquido volta para a banca, 50% vai para o bolso. Mostrar saldo, bolso, maior
queda e onde pararia.

## Medidas e critério
1. **A seleção funciona:** com o mesmo desdobre e valor (D2, R$ 500), a taxa de semanas com prêmio **feitas** nas
   semanas liberadas é ≥ 1,5× a das não liberadas, com força ≥ 2 (comparação de proporções).
2. **Realizado confere:** semanas com prêmio feitas ÷ esperadas nas liberadas ≥ 0,7.
3. Dinheiro realizado e o mesmo sem o maior prêmio: só no relatório (amostra pequena; não decide).
- 1 e 2 → **sombra** (painel avisa a semana liberada, mostra o desdobre e a banca do Luiz; dinheiro real só com
  10+ semanas liberadas no cofre no mesmo sentido). Senão → **descarta**, e a conta exploratória acima fica
  registrada como sorte de um concurso.
- Próximo degrau já previsto (H21b, gravado à parte quando chegar a vez): busca local no desdobre de 13+.

# Pré-registro H21b e H21c — desdobre de 13+ com busca local; termômetro de valor (05/12/2026, 17h30)

Escrito antes de rodar `motor/lab_desdobre_local.py` e `motor/lab_termometro_valor.py`. Continuação do H21 (sombra:
o termômetro de chance acerta 4× mais semanas com prêmio, mas elas pagam pouco). Os dois degraus são
independentes; a ordem fica gravada: H21b primeiro, H21c depois (o H21c usa o desdobre que ele mesmo declara, sem
depender do H21b).

## H21b — busca local no desdobre de 13+ (`motor/lab_desdobre_local.py`)
- Base: as mesmas 259 semanas do H21 (concursos < 1287, 40+ semanas de histórico), R$ 500 e R$ 1.000.
- Ponto de partida: o guloso do H21 (20.000 candidatas). Busca local: tira a combinação que cobre menos chance
  sozinha e põe a candidata que mais acrescenta; aceita só se a chance de 13+ sobe; até 300 trocas por semana.
- Medida principal (com poder, porque é conta exata semana a semana): chance esperada de semana com prêmio (13+).
- **Entra no lugar do guloso** se a chance esperada média subir ≥ 2% (relativo) a R$ 500 e as semanas com prêmio
  feitas ÷ esperadas continuarem ≥ 0,7. Senão, **descarta** (o guloso fica).

## H21c — termômetro de valor (`motor/lab_termometro_valor.py`)
- Base: semanas com o modelo de ganhadores calibrado só com o passado (`lab_gasto_flexivel.preparar`, M3 com a
  enquete ou a popularidade pela odd, prêmio e apostas previstos antes do concurso), concursos < 1287.
- Valor da semana V = retorno esperado (prêmio líquido do 14 + 13, já dividido pelos ganhadores previstos) das 250
  combinações mais prováveis (R$ 500), ÷ R$ 500. Usar só as mais prováveis evita a miragem das combinações raras
  (H10/S2).
- **Semana liberada:** V ≥ percentil 90 de V nas semanas anteriores (mínimo 30). Relatório: liberadas pelos dois
  termômetros (chance do H21 e valor) ao mesmo tempo.
- Desdobre: as 250 mais prováveis (o mesmo do cálculo de V).
- Critério: (1) retorno esperado médio nas liberadas ≥ 100%; (2) calibração: bilhetes com 13 feitos ÷ esperados
  nas liberadas ≥ 0,7 e prêmio realizado ÷ esperado ≥ 0,5 no conjunto das liberadas.
  (1) e (2) → **sombra**. Só (1) → miragem de novo, **descarta**. O dinheiro realizado vai no relatório.

# Pré-registro H22 — fechamento mínimo (código de cobertura) e garantia de 13 com viés para o 14 (05/12/2026, 18h)

Escrito antes de rodar `motor/lab_fechamento_minimo.py`. Pedido do Luiz: desdobre "praticamente perfeito" que torne
viável uma base cara (ex.: 5 duplos + 5 triplos + 4 secos). Achado de 05/12: o nosso gerador guloso de garantia de 13
usa mais combinações que tabelas comerciais (3T+4D: 56 × 48; 4T+4D: 162 × 144) e fica longe do mínimo teórico
(5D+5T: 824 × ≥ 486). Na literatura isto é o "football pool problem" (códigos de cobertura de raio 1).

## Parte A — gerador (sem dado de futebol)
- Busca local com recozimento simulado (método clássico do problema): para um tamanho M fixo, troca combinações até
  cobrir tudo; diminui M enquanto conseguir. Ponto de partida: o guloso.
- Bases: 4T, 5T, 6T, 3T+4D, 4T+4D, 5D+5T, 4D+6T. Comparar com o guloso, com o mínimo teórico (limite da esfera) e,
  onde existir, com o melhor valor conhecido (4T = 9, 5T = 27, 6T ≤ 73).
- Sucesso da parte A: menor que o guloso em todas as bases e igual ao melhor conhecido em 4T e 5T.

## Parte B — viés para o 14
- A garantia de 13 não muda se trocarmos, em cada jogo, qual resultado corresponde a qual símbolo. Escolher, jogo a
  jogo, a troca que mais aumenta a chance de 14 das combinações do fechamento (guloso sobre as permutações).

## Parte C — vale mais que o desdobre de 13+ com o mesmo dinheiro?
- Base: as 259 semanas do H21 (cofre fora); relatório separado para as 47 semanas liberadas pelo termômetro.
- Fechamento F: dentre os cartões cujo fechamento mínimo cabe em R$ 1.000, o de maior chance de o resultado cair
  dentro; viés para o 14 aplicado. Comparação: desdobre de 13+ (guloso, H21) com exatamente o mesmo número de
  combinações.
- Medida principal (conta exata por semana): chance de 13+ e chance de 14. Diferença em pares por semana.
- **Sombra** se F tiver chance de 13+ maior que o desdobre de 13+ com força ≥ 2, **ou** chance de 14 maior com força
  ≥ 2 sem perder mais de 10% na chance de 13+. Senão, **descarta** (o fechamento mínimo fica como ferramenta do
  painel para quem quiser a garantia, sem ser a recomendação). Realizado e dinheiro: só relatório.
