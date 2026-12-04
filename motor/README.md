# motor/ — Loteca Elite Pro

Arquitetura em camadas separadas (cada uma com o seu próprio teste):

| Camada | O que faz | Status |
|---|---|---|
| **1. Motor de previsão** (`camada1.py`) | Probabilidade 1/X/2 calibrada de cada jogo, confiança, ordem, classe seco/duplo/triplo e duplo sugerido | ✅ No ar (21/11/2026) |
| 2. Rateio | Quantos ganhadores e quanto paga cada resultado (odds + massa) | A construir |
| 3. Decisão | Jogo principal, desdobre, gavetas e quanto investir | A construir |

## Camada 1
- **Probabilidades:** odds bet365 (Arena) sem margem pelo método de potência + ajuste gama aprendido no histórico.
- **Validação no tempo** (`validar_camada1.py`, 280 concursos 998–1283, ajustes aprendidos só com o passado):

| | 14 | Top 10 | Top 8 | Top 6 | Top 4 | Brier | Calibração |
|---|---|---|---|---|---|---|---|
| Odds puras (potência) | 52,9% | 57,6% | 60,6% | 65,0% | 69,8% | 0,5805 | 1,07% |
| + ajuste de empate | 52,7% | 57,3% | 60,8% | 65,2% | 69,4% | 0,5808 | 1,63% ❌ |
| **+ gama (adotado)** | **52,9%** | **57,6%** | **60,6%** | **65,1%** | **69,8%** | **0,5805** | **0,87%** ✅ |
| + empate + gama | 52,8% | 57,3% | 60,8% | 65,4% | 69,3% | 0,5807 | 1,51% ❌ |

  O empate subestimado visto no histórico inteiro não se sustentou fora da amostra; ficou de fora.
- **Classe:** SECO se o favorito tem ≥ 60%; TRIPLO se os dois resultados mais prováveis somam < 70%; senão DUPLO (com o duplo dos dois mais prováveis). Jogos sem odds: frequência histórica, TRIPLO.
- **Grade:** API da Caixa → tabela do Guia da Loteria → imagem da Arena. As probabilidades da bolsa (Guia) ficam gravadas, ainda sem peso (precisam de semanas para validar).
- **Calendário (Brasília):** terça 09:17 = previsão **provisória**; quinta 09:47 (depois da atualização das 7h da Arena) e 19:23 = previsão **oficial**, a tempo dos especialistas e bolões; sábado 10:17 = **atualização**. Fora disso, nada é registrado.
- **Registro prospectivo** (`registro_previsoes.csv`, coluna `versao`): gravado pela coleta semanal; nunca é sobrescrito.
- **Placar ao vivo** (`placar.py` → `placar.md`): mede a última previsão **oficial** de cada concurso contra o resultado e as metas (14 = 56%, 10 = 60%, 8 = 62%, 6 = 65%, 4 = 70%), mais a chance de 14 da aposta mínima (13 secos + 1 duplo). A **atualização de sábado** é medida à parte, para saber se esperar mais informação melhora o acerto. Primeiro concurso: 1285.
- **Escada** (`escada.py`): chance de 14 da aposta mínima (R$4: 0,039%, 1 em 2.563) até R$8.192 (4,65%), acrescentando o duplo/triplo que mais compra chance por real.

Uso manual: `python motor/camada1.py 1285 --sem-registro` (gera a tabela em `motor/saida/` sem gravar no registro).

## Camada Sentinela (fatos do jogo) — automática

- `coleta/sentinela/coletar_sentinela.py aberto`: antes de cada previsão (terça, quinta, sábado), busca na FotMob cada jogo do concurso aberto e grava desfalques (quantidade, lesão/suspensão, valor de mercado), descanso (dias desde o último jogo, jogos em 14 dias), forma (pontos nos últimos 5) e clima no estádio (Open-Meteo). Arquivo `coleta/dados/sentinela_aberto.csv`, só acrescenta.
- `coleta/sentinela/coletar_sentinela.py historico`: os mesmos fatos para todos os jogos da base de odds (895 em diante); toda segunda acrescenta os jogos do concurso que acabou. `clima` completa a chuva/temperatura respeitando o limite da Open-Meteo.
- `motor/sentinela.py treinar` (toda segunda): teste no tempo do ajuste mercado + fatos. **Só liga se melhorar a perda logarítmica com folga (mais de 2 erros-padrão) e não piorar o acerto.** Resultado em `motor/sentinela_modelo.json` e `motor/sentinela_relatorio.txt`.
- `camada1.py` aplica o ajuste quando ligado e grava as duas probabilidades (`pm1/pmx/pm2` = mercado, `p1/px/p2` = final) e o estado da camada em cada jogo. O placar compara motor × só mercado ao vivo.

## KPIs (substitui o ajuste da Sentinela)

`motor/kpis.py` reúne todos os indicadores do jogo num só lugar: desempenho (forma, sequência sem perder, confronto direto), situacional (descanso, calendário, rodízio, desfalques), ambiente (altitude, viagem, clássico, chuva), massa, especialistas, notícias (crise, técnico, reservas, desfalques) e movimento da odd.

- `python motor/kpis.py medir` (toda segunda): mede cada KPI sozinho no tempo (força = ganho/erro) e todos juntos com pesos aprendidos. Escreve o placar em `motor/kpis.md` e o modelo em `motor/kpis_modelo.json`. Os KPIs juntos só entram na previsão com força acima de 2 e sem perder acerto.
- Pesos do Luiz: copiar `motor/kpis_pesos_luiz.exemplo.json` para `motor/kpis_pesos_luiz.json` e ajustar. São testados do mesmo jeito e usados se superarem o mercado e os pesos aprendidos.
- KPIs sem histórico (notícias, movimento da odd) ficam "coletando" até 20 concursos.
- A previsão (`motor/saida/concurso_N.md`) mostra a nota de cada KPI por jogo.

## Classe e duplo (correção de 22/11/2026)

- **Classe pela cartela padrão (6+4+4):** os jogos mais incertos viram triplo, os do meio duplo e os mais firmes seco, escolhidos para maximizar a chance de 14 (antes eram limites fixos por jogo, e o jogo mais incerto podia sair como duplo). A cartela padrão muda com `DUPLOS`/`TRIPLOS`.
- **Duplo = favorito + empate, em qualquer jogo.** Estudo em 5.152 jogos: em todas as faixas de probabilidade, com mandante ou visitante favorito, favorito + empate foi o par que mais acertou, nos três períodos (o 1-2 nunca foi o melhor). Ex.: visitante favorito com 40% a 50%: 76,8% contra 71,2% da regra antiga. Nas cartelas (238 concursos) o acerto dos duplos subiu em todas as estruturas (6+4+4: 76,2% → 77,5%; 8+6+0: 71,1% → 74,4%). O empate é subestimado pelo mercado (27,7% x 25,9%; nos equilibrados 33,7% x 29,3%).

## Varredura semanal de nuances

`motor/varredura.py` (toda segunda): cruza tipos de jogo com sinais do jogo e compara com as odds. Descobre só nos concursos antigos, exige força e repetição nas duas metades, e **confere no último terço, que a descoberta nunca viu**. Só fica o que se repete. Resultado em `motor/nuances.md`; a previsão mostra "Alertas de nuance" nos jogos da semana em que alguma nuance confirmada se aplica. Nuances novas entram e as que param de funcionar saem sozinhas.
## Camada 2 — rateio (jogo por valor)

`motor/camada2.py` (terça, quinta e sábado, depois da camada 1):
- Massa: enquete parcial da Vovoteca quando existe; senão, modelo da massa pelas odds (a massa exagera no favorito).
- Ganhadores previstos de cada combinação: `log(ganhadores+0,5) = a + log(apostas) + b·log(chance pela massa) + c·log(chance pelo mercado)`, ajustado com o rateio oficial (`coleta/dados/rateio_caixa.csv`, atualizado toda segunda). Correlação 0,75 (concurso deixado de fora).
- Para cada orçamento (R$ 1.296, 2.592, 3.888): cartela cheia × jogo por valor (chance × prêmio ÷ ganhadores previstos), com a chance de 14, o retorno esperado e os volantes em CSV (`motor/saida/concurso_N_valor_R<orçamento>.csv`).
- Teste (145 concursos com enquete e rateio): retorno esperado do 14 por valor 58–66% × cartela cheia 46–52%. Retorno real: cartela cheia na frente por causa de **um** concurso (1152, R$ 124 mil, 1 ganhador). Por isso a camada 2 é mostrada lado a lado; a decisão final fica para a camada 3 e para a prova ao vivo.

## Odd de fechamento e motivação pela tabela (football-data.co.uk)
- `coleta/futebol_data.py`: resultados + odds de abertura e fechamento (Pinnacle, Betfair, bet365, média) do Brasileirão e ligas europeias (fora do git, em `coleta/dados/fd/`).
- `coleta/pesquisa/fechamento.py` → `motor/fechamento.md`: a odd de quinta perde muito pouco para o fechamento (log-loss −0,4%, acerto igual). Por isso a previsão continua saindo na quinta.
- `motor/motivacao.py` → `motor/motivacao.md`: tabela antes de cada jogo; "sem nada em jogo", luta contra o rebaixamento, briga pelo título. Visitante sem nada em jogo vence menos que a odd indica (21,2% × 24,6%, 1.055 jogos; mesmo sinal em todos os anos), mas ainda não passa na prova no tempo (força +1,2) — entra como **alerta** na previsão; entra na probabilidade só com força > 2.

## Camada 3 — decisão da semana (`motor/camada3.py`)
- Para cada orçamento (R$ 1.296 a 11.664, cartela cheia): chance de 14, chance de 13 e **retorno esperado** contando a divisão do prêmio. Usa o prêmio estimado pela Caixa (acerta o real com correlação 0,99), a arrecadação prevista **pelo prêmio** (prêmio alto atrai mais apostas) e o modelo de ganhadores com o termo de concentração (lq²; sem ele, 992 previa 13 ganhadores e foram 1.339).
- Teste (176 concursos, só passado): chance de 14 e de 13 calibradas (R$ 2.592: 5,6 × 6 de 14; 20,3 × 21 de 13). Retorno esperado ~27% numa semana normal; só 4 semanas passaram de 100% (prêmios de R$ 3,5 a 12,5 mi). `motor/camada3.md`.
- Decisão: semana fraca → mínimo; média → orçamento base; boa/forte/excepcional → sobe até o teto, sempre dentro do orçamento mensal (`motor/camada3_config.json`). Saída `motor/saida/concurso_N_decisao.md`; jogo recomendado em `motor/apostas/recomendadas.csv`.
- Segunda: `python motor/camada3.py conferir` → `motor/placar_financeiro.md` (recomendadas e, se registradas, `motor/apostas/jogadas.csv`), com o rateio oficial.

## Rodízio previsto (`motor/rodizio.py`)
A escalação real só sai ~1h antes do jogo, depois que a Loteca fecha. O rodízio é previsto na quinta pelo descanso, jogos em 14 dias e o costume do time de poupar (AUC 0,70; previsão ≥ 50% → poupou 70%, base 28%). A nuance "visitante poupa e mandante não" tem sempre o mesmo sinal, mas no teste no tempo não melhora a previsão de forma comprovada (rodízio previsto força +0,4; escalação real −0,5) → só alerta (visitante ≥ 45% e mandante < 30%). Reajustado toda segunda.

### Modo cofrinho (padrão desde 22/11, pedido do Luiz: no máximo R$ 200, o jogo tem que se pagar)
Guarda R$ 200 por semana e só aposta quando o retorno esperado de alguma cartela que cabe no saldo passa de 100% (`retorno_minimo`). Histórico (176 concursos): apostando R$ 200 toda semana nenhuma cartela se paga (retorno esperado 12–27%; R$ 144 9+3+2 faz 13 ou 14 ~2 vezes por ano); no cofrinho houve 4 apostas de R$ 2.592 (gasto R$ 10.368, prêmios R$ 15.176, um 14 no 1210). Amostra pequena — é o único caminho que se paga em média, não garantia. `"modo": "semanal"` volta ao orçamento mensal.

## Desdobre espalhado (`motor/desdobre.py`)
Volantes de 1 duplo (mínimo da Caixa) escolhidos para cobrir o máximo de resultados a até 1 erro, numa base 4+4+6. Com R$ 200 no 1284: cartela simples (jogo perfeito 10+0+4, R$ 162) 14 = 2,09% / 13+ = 12,2%; espalhado (50 volantes) 2,57% / 14,6%. O "desdobre com garantia de 13" perde em todo orçamento (a garantia só vale se todos os secos baterem). Gerado toda quinta para o orçamento padrão (R$ 200): `motor/saida/concurso_N_desdobre_R200.{csv,md}`.

## Painel oficial (GitHub Pages, pasta `docs/`)
Página única que lê `docs/dados/painel.json` (gerado por `motor/painel_dados.py` a cada rodada da coleta) e `docs/dados/ao_vivo.json` (placar da FotMob a cada 15 minutos durante os jogos, `coleta/ao_vivo.py`, workflow `ao_vivo.yml`). Abas: Ao vivo, Jogo da semana (decisão do cofrinho + jogo perfeito + alertas + placar financeiro), Desdobre (volantes + CSV), Histórico (303 concursos, jogo a jogo), Onde erramos (secos por confiança, liga e lado; tipo de erro; tendência; lições automáticas), Sites e KPIs.
Desdobre espalhado no histórico completo (303 concursos, R$ 200/semana): 13 ou 14 em 14 concursos (previsto 15,0), dois 14 (1123, 1154); jogo perfeito: 7 e nenhum. Prêmios pequenos quando acerta (1154: 14 pagou R$ 2.422) — por isso a regra de quando apostar continua sendo o cofrinho.
Acesso com senha: o painel abre em `/painel/` do app do Render (rotas em `app.py`), com usuário e senha das variáveis de ambiente `PAINEL_USUARIO` (padrão `luiz`) e `PAINEL_SENHA`. Os dados vêm de `docs/dados` no GitHub, com cache de 60 s. O GitHub Pages fica desligado.

## Resultados e aprendizado contínuo (03/12/2026)
- **Resultado oficial**: `scripts/fetch_historico_cef.py` (Caixa). **Reserva**: `coleta/resultados_espn.py` (placar da ESPN, só grava com 14/14 encerrados, marcado provisório; o oficial substitui). **Último recurso**: workflow "Resultado manual da Loteca".
- **Ciclo**: previsão registrada (`registro_previsoes.csv`, nunca sobrescrita) → resultado (oficial ou reserva) → `placar.md` (acerto, prometido × entregue, empate × zebra) → segunda: KPIs, nuances, motivação e rodízio reaprendidos → alertas da ficha acendem/apagam pela força medida.
- **Letra A-E** (painel): é da marca da cartela — A/B seco (A 65%+), C/D duplo (C 80%+), E triplo. **⚠** só para indicador com força ≥ 0,5 (`ficha.FORCA_ALERTA`); os demais fatos ficam na ficha como informativos. Nada disso muda a probabilidade: um indicador só entra na chance com força acima de 2 (regra dos KPIs).

## Fontes de reserva e calendário (03/12/2026)
- **Fatos do jogo**: FotMob primeiro; se não responder (3 falhas), `coleta/sentinela/espn_fatos.py` gera a mesma linha pela ESPN + Open-Meteo. `FOTMOB=0` força a ESPN.
- **Calendário** (`motor/calendario.py`): versão pela distância até o primeiro jogo do concurso (oficial ≤ 60 h, atualização ≤ 8 h, nada depois do início); sem horário, regra do dia da semana.
- **Garantia** (`scripts/garantia_previsao.py`, workflow "Garantia da previsao"): várias vezes ao dia confere se a versão que vale agora já está no registro; se não estiver, dispara a coleta (`treino=nao`).

## Conferência do motor (03/12/2026)
`motor/conferencia.py registrar` congela os jogos indicados da última previsão do concurso aberto (`motor/apostas/indicados.csv`); `motor/conferencia.py` confere com o resultado (oficial ou provisório) e o rateio, e roda o simulado em todo o histórico → `motor/conferencia.md`, `docs/dados/conferencia.json` e a aba "Conferência do motor" do painel.

## Banco de prova externo — Svenska Spel (H4, 04/12/2026)
A Loteca tem pouca amostra para provar regras de rateio (~110 concursos com enquete, poucos 14). As loterias suecas
de prognóstico têm o mesmo formato (1X2, prêmio dividido entre os acertadores) e publicam o que o público marcou.
- Coleta: `coleta/svenska.py` → `coleta/dados/svenska_rodadas.jsonl` (Stryktipset desde 4720, Europatipset desde 2051;
  terça, no workflow dos pilares).
- Teste: `motor/lab_externas.py` → `motor/lab_externas.md` (pré-registro H4). Resultado oficial de 04/12/2026: viés do
  público igual ao da Loteca; redução "contra o público" ganha da máxima chance lá fora (+6,1%), mas empata na
  Loteca (`motor/lab_externas_loteca.md`, H4e) e por isso não entrou. A rodada semanal do H4 é acompanhamento: uma
  mudança de veredito com mais dados vira um pré-registro novo antes de mexer no motor.

## Semanas de prêmio alto (H6, 04/12/2026)
`motor/lab_premio_alto.py` → `motor/lab_premio_alto.md`: o modelo de ganhadores (M3) está calibrado nas semanas de
prêmio alto, na Loteca e na base sueca. A diferença entre o prometido e o recebido nas semanas boas da Fase 2 cabe na
sorte. O aviso da "Decisão da semana" é gerado de `motor/lab_premio_alto.json`.
