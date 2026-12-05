# CHANGELOG — loteca-simulador

## Estudo — 05/12/2026 (V1: VOVOPREVISÕES × nosso modelo — pré-registrado)
- `coleta/vovoteca_previsoes.py` (novo): lê pela API pública do WordPress da Vovoteca os posts de concurso e os comentários do próprio site com as VOVOPREVISÕES ("seguem vivas N apostas" depois de cada jogo e a previsão final de ganhadores do 14 e do 13). 1.826 publicações, 296 concursos → `coleta/dados/vovoteca_previsoes.csv`.
- `motor/lab_vovoprev.py` → `.md`: nos mesmos 175 concursos, o nosso M3 prevê os ganhadores melhor que a Vovoteca (força −1,37 no 14 e −1,96 no 13). **Não passa**: a contagem ao vivo dela não traz a informação que faltou no S2.

## Estudo — 04/12/2026 (S2: retorno das montagens nas semanas de sobra — pré-registrado)
- `motor/lab_retorno_sobra.py` → `.md`: 101 concursos. Nas semanas de sobra (razão prevista ≥ 0,8), a montagem pelo retorno esperado (M3) promete 210%, mas fez 0 dos 2,5 bilhetes com 13 esperados (força −5,85): miragem do H10 confirmada dentro das 1.296 mais prováveis. A montagem das mais prováveis (M1) espera 41% a 46%, abaixo do apostador médio nessas semanas (52% a 61%). **Descarta.** O que falta para empatar: a popularidade real de cada combinação (a Caixa não publica a distribuição das apostas).

## Estudo — 04/12/2026 (S1: semanas de sobra — pré-registrado)
- `motor/lab_semanas_sobra.py` → `.md`: 136 concursos (1150–1286). Em 11% das semanas o prêmio em jogo passou do total apostado. A razão prevista antes do fechamento acompanha a real (correlação 0,83). Nas semanas marcadas (prevista ≥ 1,0), o prêmio em jogo foi 98% do apostado e o apostador médio recebeu de fato 54%, contra 20% nas semanas fracas. **Não passa** na régua gravada (64% das marcadas com real ≥ 0,9; régua 70%). Régua para empatar: ~1,85× o apostador médio nas semanas marcadas, ~5× nas fracas.

## Estudo — 04/12/2026 (frente E: loterias de futebol no mundo × Loteca)
- `motor/mundo.md`: regras e devolução ao apostador (Loteca ~38%; Stryktipset 65%; privados suecos 80%; La Quiniela 55%; Vakio, Tipping, Totocalcio) e práticas dos profissionais (valor do resultado contra o público, sistemas reduzidos, jogar em jackpot, bolões), cada uma mapeada para o que já foi testado aqui.
- Conta com o nosso rateio (1150–1286): sem acúmulo, pool do 14 = 27,0% e do 13 = 5,8% da arrecadação; pago em média 32%. Para empatar, é preciso ser ~2,7× melhor que o apostador médio (Suécia: 1,5×).
- Nenhuma prática estrangeira nova e testável com os nossos dados: as que funcionam lá dependem da distribuição oficial do público, que a Caixa não publica. Ideia registrada para depois: variar o grau de "contra o público" pelo tamanho do pool (Clair e Letscher, 2007).

## v11.29.0 — 04/12/2026 (H16: a maneira completa de jogar — pré-registrado; freio na R1; guia `motor/como_jogar.md`)
- `motor/lab_jogo_completo.py` → `.md`: R1 + prêmio da semana com freio (P2) **descarta** (gastou R$ 255 por semana e perdeu 13% dos 14 esperados). Achado: a própria R1 gastou R$ 316 por semana nestas semanas (limite frouxo com a mudança das grades).
- **H16b (freio na R1):** gasto acumulado desde o 1287 ≤ 1,15 × R$ 200 × semanas; se passar, R$ 200 fixos. Gasto de R$ 230 por semana, 1,46× mais 14 esperados por real, 72% das semanas jogadas. **Substitui a R1 da sombra** (`motor/gasto_flexivel.py`; histórico em `motor/saida/gasto_flexivel_historico.json`); o painel avisa quando o freio segura.
- **`motor/como_jogar.md`:** as 6 decisões de cada semana (quanto, quais combinações, formato, qual odd, onde ter cuidado, leitura do Luiz), o que não ajuda e o que esperar.

## Estudo — 04/12/2026 (H15: desdobres robustos — pré-registrado)
- `motor/lab_desdobres.py` → `motor/lab_desdobres.md`: 277 concursos no tempo, mesmo dinheiro (R$ 200 e R$ 1.000). Máxima chance de 13+ (D2): +10% de semanas com prêmio esperadas, abaixo da régua (1,2×). Prêmio do 13 (D3): escolhe as mesmas combinações das mais prováveis. Fechamento clássico com garantia de 13 por código de cobertura (D4): 25% menos semanas com prêmio e menos da metade dos bilhetes com 13. **Descartam**: o desdobre atual (combinações mais prováveis) continua sendo o melhor.

## v11.28.0 — 04/12/2026 (Jogo da semana + Análise da Rodada no painel)
- **Jogo da semana** (aba Semana): a melhor estrutura de cartela para R$ 200 (secos, duplos e triplos escolhidos livremente pela conta), com chance de 14 e de 13; ao lado, o valor e o formato que a regra de frequência (R1, em sombra) jogaria. Com o mesmo custo da Arena, a estrutura livre fez +0,92 ponto por concurso em 361 concursos (força +10,9).
- **Análise da Rodada:** cada jogo com rótulo (seco firme, seco com risco, duplo, triplo) e o porquê; radar de zebras (os 3 azarões com mais chance real pela odd, com quanto o público marca e se estão cobertos); onde a Arena e a Vovoteca deixam de fora o nosso favorito; o que mudou no sábado (odd nova, favorito trocado, marcação que mudou); placar das últimas semanas contra a Arena com o mesmo custo.
- `motor/analise_rodada.py` (novo), chamado por `motor/painel_dados.py`. Nada muda na previsão.

## v11.27.0 — 04/12/2026 (H11: gasto flexível pela expectativa — pré-registrado; R1 em sombra no painel)
- `motor/lab_gasto_flexivel.py` → `motor/lab_gasto_flexivel.md`: 164 concursos no tempo, limites só com o passado. **R1 (frequência**: toda combinação com chance acima de um limite, teto R$ 1.000, média de R$ 200 por semana): 1,6× mais 14 esperados por real que os R$ 200 fixos, o dobro de bilhetes com 13, queda máxima R$ 13 mil (R0: R$ 32 mil), no máximo 18 semanas seguidas sem prêmio (R0: 45). R2 e R3 (custo-benefício pelo retorno 14 + 13) passaram nas regras, mas gastaram o dobro do orçamento e dependem do modelo de ganhadores: sombra só no relatório.
- **Painel (aba Semana):** card "Em teste (sombra)" com o valor que a R1 jogaria na semana, a chance de 14 e os bilhetes com 13 esperados (`motor/gasto_flexivel.py`, limite em `motor/gasto_flexivel.json`). Não muda a decisão da semana nem a banca até 10 concursos do cofre (1287+) confirmarem.

## Estudo — 04/12/2026 (H10: montagem pelo retorno do 14 + 13 — pré-registrado)
- `motor/lab_retorno_13.py` → `motor/lab_retorno_13.md`: escolhe as combinações pelo retorno esperado somando o 14 e o 13, líquido de IR, sem piso de chance. 114 concursos no tempo, R$ 2.592: 13 calibrado nas três faixas, retorno esperado +46 pontos sobre a intermediária, realizado −6,4% (força −1,38). **Sombra** pelas regras gravadas.
- **Alerta:** quanto menos jogadas as combinações, mais a chance do mercado exagera (13 feitos ÷ esperados: máxima chance 0,81; intermediária 0,58, força −2,4; H10 0,47, força −2,1). O retorno de 111% da H10 não é crível. Desvio registrado: sombra só no relatório, sem card no painel, até o H11 (corrigir a chance das combinações pela popularidade).

## Estudo — 04/12/2026 (H9: índice de torcida por clube — protocolo v2, pré-registrado)
- **Protocolo v2** gravado em `motor/pre_registro.md`: teste em escada, medida que sai toda semana (o dinheiro realizado só confere), cofre intocado a partir do 1287 e três saídas (entra, sombra, descarta).
- `motor/lab_torcida.py` → `motor/lab_torcida.md`: índice por clube somado à popularidade pela odd. 9a (prever a enquete, 3.243 jogos no tempo): força +5,92, o efeito existe (Palmeiras, Flamengo, Fluminense, Corinthians acima da odd). 9b (prever quantos ganham, 107 concursos com jogos sem enquete): força +1,31 (14: −0,17; 13: +1,90). **Descarta** — o efeito é real, mas pequeno demais para mudar a conta dos ganhadores. Próximo degrau (H10, retorno do 14 + 13) roda com a popularidade atual.

## Estudo — 04/12/2026 (frente C: sinais fracos somados com encolhimento — pré-registrado)
- `motor/lab_encolhimento.py` → `motor/lab_encolhimento.md`: os 17 KPIs medidos somados com encolhimento escolhido só com o passado (C1) e com pesos por grupo de competição (C2), 3.512 jogos no tempo. Força −0,67 e −0,93; Brier, RPS e acerto seletivo iguais aos do mercado. A validação interna escolheu o encolhimento máximo em 20 e 24 de 27 re-treinos: o melhor peso desses sinais é quase zero. **Não entra.**
- Frente A do prompt de melhoria já estava no ótimo (combinação ideal = combinações mais prováveis) e a B já tinha sido testada (H1, H1b): registrado no pré-registro.

## v11.26.0 — 04/12/2026 (gaps de dados que travavam o amadurecimento)
- **Fatos dos jogos encerrados voltaram a entrar** (base dos indicadores e das ideias em observação, parada no 1284 desde a queda da FotMob). `coletar_sentinela.py` testa a FotMob uma vez no início e, fora do ar, vai direto pela ESPN; a altitude reaproveita a dos estádios já conhecidos e não espera quando o Open-Meteo limita; com `SEM_CLIMA=1` o clima fica para o passo próprio. Resultado: 28 jogos (1285 e 1286) em menos de 2 min (antes: 11 em 2,5 min). Agora roda também todo dia na rotina de resultados.
- **Enquete da massa antes do fechamento:** o coletor reconhece o concurso aberto pelo motor (antes podia gravar a enquete de um concurso encerrado) e aceita a final quando o site não publica parcial; as três rodadas de sábado (até 12h23, a Loteca fecha às 15h) procuram parcial nova antes de refazer a decisão; a decisão usa a parcial mais nova do concurso aberto.
- **Pistas medidas toda semana** (`motor/pistas.py` → `motor/pistas.json` → placar): contagem ao vivo do empate em jogo de clube pequeno desde o 1287 (H1b, decide com 300 jogos); mandante na luta com visitante favorito (28,4% × 25,4% da odd, 669 jogos, força −0,01 no tempo) e empate nos jogos equilibrados (30,4% × 29,4%, 16 mil jogos, força 0,1).

## v11.25.0 — 04/12/2026 (Diário do Luiz + placar das ideias em observação)
- **Diário do Luiz** (aba Diário; anotação na aba Semana): para cada jogo, a leitura do Luiz (1, X ou 2), se é "forte" e o porquê. Só pode ser anotada, trocada ou apagada **antes do início do jogo** (o servidor recusa depois; horário de cada jogo agora em `painel.json`). Grava em `apostas/diario.json` no ramo `banca`, com a chance que o mercado dava no momento. A aba confere sozinha com o resultado: acertos × o que o mercado esperava, em todas as leituras, nas contra o favorito e nas marcadas como forte, com z a partir de 30 leituras.
- **Ideias em observação** (aba Desempenho): `motor/observacao.py` junta tudo o que foi testado e não entrou no motor (18 indicadores, motivação, pilares, empate de clube pequeno, nuances, redução sueca, proteção, tipo de semana) com a força mais recente e quanto falta para o critério (2). Atualiza toda semana na coleta, depois dos testes de segunda. Nada aqui muda a previsão.
- `app.py`: leitura e gravação no ramo `banca` generalizadas (`_ramo_ler`, `_ramo_gravar`); banca inalterada.

## Estudo — 04/12/2026 (H8: proteção por motivação na montagem — pré-registrado)
- `motor/lab_protecao.py` → `motor/lab_protecao.md`: jogo com alerta de motivação (sem nada em jogo / luta contra o rebaixamento) deixa de ser seco e vira duplo, trocando com o duplo mais tranquilo (mesmo custo). 82 trocas em concursos antigos: 13 ganhos × 21 perdas (p = 0,94). **Descartada**: nada muda na montagem; o alerta continua aparecendo no painel como informação.

## Estudo — 04/12/2026 (H7: existe um tipo de semana em que o sistema se paga? — pré-registrado)
- `motor/lab_tipo_semana.py` → `motor/lab_tipo_semana.md`: 8 tipos de semana (prêmio alto, público concentrado, grade difícil e combinações), escolhidos no treino (60%) e provados no teste (40%), na Loteca (233 semanas) e na Suécia (656 rodadas). **Sem caminho**: o escolhido no treino não se destacou no teste em nenhuma das bases (Loteca 11% × 12% de todas; Suécia 35% × 45%).
- Leitura complementar: na Loteca o sistema acertou o 14 perto do previsto (7 × 10), mas os 14 caíram em semanas fáceis e pagaram pouco: retorno realizado 9% (esperado 38%), contra ~30% do apostador médio. Nada muda no motor.

## v11.24.0 — 04/12/2026 (painel enxuto como padrão + banca)
- `/painel` passa a abrir o painel enxuto (Semana, Ao vivo, Desempenho, Banca, Histórico). O painel antigo, com todas as ferramentas, fica em `/painel/completo` ("Painel completo →"). Links antigos (`#enviar` do Marcador Loteca, `#conferencia`) vão para o painel completo.
- Aba **Banca** nova: investido, recebido (prêmio líquido de IR, pela cota) e lucro; cada aposta conferida sozinha pelo resultado e pelo rateio (pontos, jogos errados, prêmio, saldo). Usa a mesma banca do servidor (`/painel/api/banca`).
- Decisão da semana: botão **"Já paguei este jogo"** registra os volantes da decisão na banca como pagos.
- Decisão do 1287 gerada (não saía desde a pane da Caixa por falta do prêmio estimado; corrigido pelo rateio de reserva): semana comum, retorno esperado 21%.

## v11.23.0 — 04/12/2026 (gravação segura e alarme que distingue bloqueio de falta de dado)
- `scripts/push_seguro.sh`, usado pelas 7 rotinas que gravam no repositório. Antes, quando duas rotinas gravavam ao mesmo tempo e o conflito não se resolvia sozinho, as tentativas seguintes também falhavam e a rodada inteira se perdia (coleta de quinta, 03/12 23:43 UTC). Agora junta as mudanças e, em conflito de arquivo gerado, fica a versão da rodada atual. Testado com edição simultânea e com apagar × alterar.
- O bloqueio da Caixa deixa de deixar vermelhas "Baixar histórico completo" e "Atualizar cache" (a reserva cobre): vira aviso. Assim o alarme diário volta a mostrar só problemas novos.
- Alarme (`scripts/saude.py`): avisa quando o **resultado** (36 h depois do último jogo) ou o **rateio** (60 h) de um concurso encerrado não chegou por nenhuma fonte. A data de vencimento da chave da IA saiu do código para `coleta/dados/chave_ia_vence.txt`.

## v11.22.0 — 04/12/2026 (rateio de reserva ligado)
- A Caixa recusa pedidos dos servidores do GitHub desde 27/11, e o rateio parou no 1284. O coletor de reserva `coleta/rateio_mega.py` (Mega Loterias, conferido com a Caixa em 24 concursos: todos os números iguais) existia, mas não estava em nenhuma rotina. Agora roda na conferência de resultados (antes do placar e da conferência), na coleta de quinta (antes das camadas 2 e 3 e da decisão da semana) e no sábado. Também grava o prêmio estimado do concurso aberto (`coleta/dados/premio_estimado.csv`), que a decisão da semana já lia.
- 1285 e 1286 entraram (1285: sem ganhador do 14, acumulou R$ 1,4 mi; 1286: 1.328 ganhadores do 14). A conferência do motor passa a mostrar os prêmios: no 1286, os jogos de R$ 200 fizeram 13 (R$ 11) e a máxima chance de R$ 2.592 fez 14 (R$ 1.953, prêmio muito dividido).
- `coleta/rateio_caixa.py` reconfere os 10 últimos concursos: quando a Caixa voltar a responder, o valor oficial substitui o da reserva.

## Estudo — 04/12/2026 (H6: modelo de ganhadores nas semanas de prêmio alto, pré-registrado)
- `motor/lab_premio_alto.py` → `motor/lab_premio_alto.md`: o "R$ 80 mil prometidos × R$ 17 mil recebidos" das 14 semanas boas da Fase 2 cabe na sorte (chance de 48%): 93% do esperado vem do 14; esperava ~1,2 catorze e saíram 2, em semanas muito divididas. Ganhadores do 14 e do 13 calibrados nas quatro faixas de prêmio da Loteca e nas rodadas suecas com prêmio acumulado; prêmio do 13 calibrado no quartil de prêmio alto. **Modelo mantido, sem ajuste.**
- Decisão da semana: o aviso "regra em prova, o modelo prometeu mais do que entregou" foi trocado pelo resultado do teste, com a faixa provável (14 semanas boas: mediana ~R$ 19 mil, de R$ 170 a R$ 380 mil). O texto vem de `motor/lab_premio_alto.json`.

## Estudo — 04/12/2026 (H4: loterias externas como banco de prova, pré-registrado)
- `coleta/svenska.py`: Stryktipset e Europatipset (Svenska Spel) rodada a rodada — distribuição oficial do público, odds, placar e rateio das faixas de 13 a 10 acertos. 776 rodadas (2021–2026) em `coleta/dados/svenska_rodadas.jsonl`; a coleta de terça acrescenta as novas.
- `motor/lab_externas.py` (H4, 656 rodadas no tempo): o viés do público é o mesmo da Loteca (favorito supermarcado +5 pontos, azarão −2,8; z +59 e −65) e o modelo de ganhadores do tipo M3 fica calibrado. Com o mesmo dinheiro, a redução "contra o público" (linhas com ≥ m resultados fora do favorito do público, perdendo no máximo 20% da chance) ganhou da máxima chance: +6,1% de retorno (IC +0,3% a +13,6%), mesmos 41 treze. A intermediária (+9,5%) e a escolha da rodada pelo retorno esperado (98% × 48%) foram na direção certa, sem prova.
- `motor/lab_externas_loteca.py` (H4e): na Loteca a redução empatou com a máxima chance (mesmos 14 e 13; retorno −0,4 e −0,6 ponto, dentro do acaso) → pelo critério pré-registrado **não entra**. Nada muda no motor nem no painel.

## v11.21.0 — 04/12/2026 (Fase 2: regra semanal e "Decisão da semana")
- `motor/lab_regra.py` (pré-registrado): 231 concursos, regras A–F e a meta do Luiz. Numa semana comum toda forma de jogar perde (~3% de chance de lucro no ano); só jogar nas ~3 semanas por ano de retorno esperado ≥ 100% (prêmio estimado ~R$ 3,5 mi) tem saldo médio positivo (+R$ 11 mil/ano pelo modelo, 17% de chance de lucro no ano). Nessas semanas o modelo prometeu mais do que entregou (R$ 80 mil × R$ 17 mil): regra em prova. Meta de > R$ 5 mil todo mês: inatingível sem perder (50% dos meses custaria ~R$ 125 mil/mês). Veredito em `motor/lab_regra_veredito.md`.
- `motor/decisao_semana.py` + card "Decisão da semana" no topo da Semana: semana boa → R$ 2.592 no valor moderado; semana comum → não jogar (no máximo ~R$ 50 na máxima chance). Roda na coleta e no sábado.

## v11.19.0 — 03/12/2026 (rateio: H3 + H3d pré-registrados, valor moderado ao vivo)
- `motor/lab_rateio.py` (H3): o público marca o mandante favorito +6,5 pontos acima da chance e o azarão −3,1 (z +28 e −19, estável) — a ineficiência da Loteca está no público. A enquete prevê os ganhadores do 13 além do mercado (força +4,0). O valor puro derruba a chance de 14 para 1,2%.
- `motor/lab_rateio_h3d.py` (H3d): modelo de ganhadores M3 calibrado nas três faixas de popularidade; montagem intermediária (perde no máximo 20% da chance de 14) dobra o retorno esperado (38% → 79%) e divide o prêmio com metade das pessoas. Passou nos critérios → vai ao vivo.
- `motor/valor_moderado.py`: a montagem ao vivo. Conferência do motor congela e confere lado a lado máxima chance de 14 × valor moderado (R$ 200 e R$ 2.592); card "Combinação ideal" ganha a linha de valor moderado com download.
- Corrigido erro de medida (0,5 somado duas vezes na calibração dos ganhadores), registrado como desvio no pré-registro.

## v11.18.0 — 03/12/2026 (combinação ideal)
- `motor/combinacao_ideal.py`: para cada valor (R$ 200, 500, 1.000, 2.592), o conjunto de volantes de R$ 4 de **máxima chance de 14** (as combinações mais prováveis entre as 4,8 milhões, sem base fixa) e o de **máxima chance de 13 ou 14**, com chances exatas e arquivo TXT para o SpeedLoto. Roda na coleta e no sábado; painel › Semana › "Combinação ideal" (com botão de baixar).
- No 1287: R$ 2.592 → 6,19% de chance de 14 (a 6+4+4 tem 3,73%); R$ 200 → 1,04% (a cartela única tem 0,74%).
- Histórico (`motor/combinacao_ideal_historico.md`): R$ 2.592 de máxima chance fez 11 catorzes e 51 treze-ou-catorze (6+4+4: 9 e 47), mas recebeu menos (11% × 60%): acerta nas semanas de prêmio dividido. Ganhar dinheiro exige pesar o rateio (próximo estudo).

## Estudo — 03/12/2026 (ineficiências da Loteca, pré-registrado)
- `motor/pre_registro.md` (gravado antes dos testes), `motor/lab_liquidez.py` (H1, eficiência por liga), `motor/lab_rodada.py` (H5, dependência dentro do concurso) e o resumo `motor/lab_ineficiencias.md`.
- H1 não vale (força +0,31): a odd é tão calibrada na Série B e nos estaduais quanto na Série A. H5 não vale: os 14 jogos são independentes (a chance de 14 do motor está certa). Exploratório: empate +5 pontos em jogos de clubes pequenos, em confirmação ao vivo (H1b). Nada muda no motor.

## v11.17.0 — 03/12/2026 (odd mais recente perto do jogo)
- **Perto do jogo, vale a odd mais recente** (`camada1.usar_odd_recente`): até 36 h antes do primeiro jogo e com retrato da The Odds API de menos de 12 h, a probabilidade sai da Pinnacle (ou da média das casas) e não mais da bet365 de quinta. É a única melhoria nos palpites comprovada no histórico (`motor/hora_da_odd.md`, 2.127 jogos): a média do fechamento acerta mais que a bet365 de quinta (força +2,85; nos 106 jogos em que o favorito muda, 42 acertos × 32).
- **Sábado registra a atualização**: o workflow de sábado (3 rodadas até 12h23) passa a rodar a camada 1 e o desdobre com a odd nova, e o jogo indicado congelado na conferência é o da última odd antes dos jogos.
- **Painel monta as cartelas com a odd de sábado por padrão** quando ela existe (dá para desmarcar).
- **Sentinela não perde mais a rodada no limite de tempo**: grava jogo a jogo, espera no máximo 5 s quando a Open-Meteo limita pedidos e, perto do limite, segue sem clima/altitude. (Na coleta do 1287 a ESPN entrou, mas a rodada parou em 600 s e nada foi gravado; no teste local, 14/14 jogos em 81 s.)

## v11.16.0 — 03/12/2026 (Conferência do motor: o fato a verificar)
- **Jogos indicados congelados** (`motor/conferencia.py registrar`, em toda previsão registrada): aposta mínima, jogo perfeito até R$ 200, desdobre espalhado R$ 200, cartela 6+4+4 e as marcas do painel (4 duplos + 5 triplos) ficam gravados em `motor/apostas/indicados.csv` antes dos jogos (só acrescenta, nunca reescreve). O 1285 e o 1286 foram reconstruídos das previsões registradas antes dos jogos.
- **Conferência** (`motor/conferencia.py`, depois de cada resultado): pontos de cada jogo indicado, volantes com 13+, prêmio pelo rateio oficial. Mais o **simulado** do mesmo motor em 304 concursos antigos (só odds de antes do jogo): pontos médios, quantas vezes fez 13 e 14, gasto, prêmios líquidos (entrando como mais um ganhador, com IR) e retorno.
- **Painel › Estudos › Conferência do motor**: ao vivo concurso a concurso + simulado (resumo e tabela de todos os concursos).

## v11.15.1 — 03/12/2026 (correções da primeira rodada real)
- **Concurso aberto também pelo Guia da Loteria** (`camada1.concurso_aberto`): a Arena ainda não tinha o 1287 e o motor dizia "1286 já encerrado: nada a prever" — a previsão oficial do 1287 não saía. Agora vale o concurso mais novo entre Arena e Guia (odds da bolsa do Guia como fonte enquanto a Arena não publica). Sentinela, notícias, Cartola e influenciadores usam a mesma regra.
- **Gravação sem conflito**: a coleta e o histórico gravaram o `historico_cef.json` ao mesmo tempo e a coleta perdeu tudo no `git pull --rebase`. Todos os robôs passam a usar `-X theirs` (fica a versão recém-gerada) e desfazem o rebase antes de tentar de novo.
- Garantia não redispara se uma coleta terminou há menos de 90 min.

## v11.15.0 — 03/12/2026 (sem depender da FotMob, do relógio do GitHub e do fim de semana)
- **Sentinela pela ESPN** (`coleta/sentinela/espn_fatos.py`): a FotMob parou de responder (a coleta do 1286 parava no limite de tempo com 0 jogos). Agora, depois de 3 falhas seguidas, a FotMob é desligada na rodada e cada jogo vem da ESPN, nas mesmas colunas: horário, liga, descanso, jogos em 14 dias, forma, invicto, confronto direto, rodízio (titulares trocados desde o jogo anterior), estádio, chuva, temperatura e altitude. Os nomes dos times são gravados como já estão no histórico, para os KPIs de viagem, altitude e clássico continuarem funcionando; jogo em campo neutro usa a cidade real do estádio. Teste no 1286: 14 de 14 jogos em ~2,5 min. Desfalques ficam vazios (a ESPN não publica; o Cartola cobre os brasileiros).
- **Calendário pelo primeiro jogo** (`motor/calendario.py`): a versão da previsão sai das horas até o primeiro jogo do concurso — até 60 h antes = oficial, até 8 h = atualização, jogos começados = não registra. Num fim de semana fica igual a antes; num concurso de quarta a oficial sai na segunda/terça.
- **Garantia da previsão** (`scripts/garantia_previsao.py` + workflow, 11 vezes por dia, ~1 min): se a previsão que o calendário pede ainda não foi registrada (horário pulado pelo GitHub ou concurso de meio de semana), dispara a coleta na hora, sem o treino pesado de segunda. Teste em 03/12: achou o 1287 sem a oficial de quinta e dispararia a coleta.
- Coleta semanal ganhou a opção `treino` (sim/não) no disparo manual.

## v11.14.0 — 03/12/2026 (aprendizado contínuo destravado + painel coerente)
- **Resultados de reserva (ESPN)** — `coleta/resultados_espn.py`. Desde 27/11 a Caixa devolve 403 para o GitHub e nenhum resultado entrava: o 1285 e o 1286 não foram conferidos, o placar ao vivo ficou "aguardando" e os testes de segunda (KPIs, nuances, motivação) pararam de aprender. Agora, para cada concurso previsto sem resultado, o placar final de cada jogo vem da ESPN (mesma data e mesmos times; prorrogação/pênaltis = empate no tempo normal). Só grava com os 14 jogos encerrados, no `data/historico_cef.json`, marcado `provisorio` + `fonte`. Quando a Caixa voltar, `fetch_historico_cef.py` baixa de novo e o oficial substitui. Roda todo dia (workflow do histórico) e na coleta semanal. Testado: 1285 e 1286, 28 de 28 jogos casados.
- **Resultado manual** (último recurso): Actions › "Resultado manual da Loteca" › concurso + 14 letras.
- **Placar ao vivo sem FotMob**: a FotMob parou de responder; `coleta/ao_vivo.py` usa a ESPN quando ela falha e pega a grade do registro quando a FotMob não achou o concurso novo.
- **Placar com aprendizado** (`motor/placar.py`): por concurso, favoritos certos × esperado pelo motor (azar da grade ou erro do motor?), erros por empate × zebra, secos errados por tipo e a tabela prometido × entregue por faixa. Concurso de meio de semana (sem a previsão de quinta) passa a ser medido pela última previsão antes dos jogos.
- **Letra, número e marca coerentes** (painel, "Os 14 jogos"): a letra vinha da classe 6+4+4 da camada 1 rebaixada por alertas, e as marcas da base 4 duplos + 5 triplos — por isso Chelsea "B" aparecia com duplo e Bragantino 64 era "D" enquanto Chelsea 63 era "B". Agora letra e número são da marca mostrada: A/B seco (A = 65%+), C/D duplo (C = cobre 80%+), E triplo; número = chance de a marca acertar.
- **Alerta ⚠ só com força comprovada** (`motor/ficha.py`): o alerta só acende se o indicador do fato tem força ≥ 0,5 no teste no tempo (lida toda semana de `kpis_modelo.json` e `motivacao.json`). Notícias (força negativa), desfalques (≈0) e chuva (+0,3) viram "outros fatos" na ficha. Motivação só alerta no caso testado (visitante sem nada em jogo). No 1286: de 11 jogos com alerta para 1. Quando um indicador passar a funcionar, os alertas dele acendem sozinhos.

## v11.13.0 — 21/11/2026 (Fase 1 do Estudo Base Único: dados confiáveis)
- **Base histórica oficial nova: tabela `jogos_cef`**, carregada de `data/historico_cef.json` (coleta completa da Caixa pelo GitHub Actions: 1.283 concursos, 17.952 jogos). Proteção `UNIQUE(concurso, sequencial)`: importar duas vezes não duplica.
- **Chave de time = NOME-UF** (ou NOME-PAÍS para estrangeiros). Separa ATLETICO-MG/GO, AMERICA-MG/RN/RJ/SP, BOTAFOGO-RJ/SP/PB e outros 45 nomes homônimos. Acaba com os jogos `-INDEFINIDO`. Seleções sem código em concursos antigos recebem o código de país único (BRASIL → BRASIL-BRA).
- A grade ao vivo usa a mesma regra de chave (`mandante_chave`/`visitante_chave`), igual ao backtest.
- `/api/importar-historico-cef`: simula por padrão; `?aplicar=1` grava.
- Sincronização automática: antes de recalcular o Elo (no máximo a cada 6 h), o app grava concursos novos do arquivo. O workflow "Baixar historico completo" passa a rodar 1 vez por dia.
- Elo com ordem fixa dentro do concurso (`concurso, sequencial`), para resultado reproduzível.
- `/health` mostra a base em uso; `/api/db-info` mostra concursos distintos, primeiro e último.
- `BASE_HISTORICA=antiga` (variável no Render) volta para a tabela antiga, só para comparação.
- Teste local (SQLite, 21/11/2026): 1.283 concursos e 17.952 jogos importados; reimportação sem duplicar; backtest avaliou 1.283 concursos; 0 nomes -INDEFINIDO.
- Nenhuma mudança na fórmula do motor (K, mando, bucket e α iguais).

## v11.12.2 — 21/11/2026 (Fase 0 do Estudo Base Único)
- Blend de odds **pausado por flag**: `ODDS_BLEND_ATIVO` (variável de ambiente, padrão desligado). Com a flag desligada, as probabilidades são 100% do motor (Elo + bucket bayesiano) e a fonte aparece como `modelo_puro_blend_pausado`.
- `/health` passa a mostrar `blend_odds_ativo`; a versão vem da constante `VERSAO_APP`.
- `/api/grade-automatica` informa `blend_ativo` e o peso efetivo do modelo (1,0 com o blend pausado).
- Nenhuma mudança na fórmula do motor.

## v11.12.1 — estado do main em 20/11/2026 (commit 380b367)
- app.py com 1.691 linhas; motor Elo iterativo (K=30, mando 75) + bucket empírico (α=30); fallback Dixon-Coles só sem banco.
- Blend de odds com peso fixo de 0,65 ativo sempre que havia odds (nunca calibrado).
