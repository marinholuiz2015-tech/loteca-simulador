# Ineficiências da Loteca — resultado da sessão de 03/12/2026

Fase 1 do Estudo Base Único. Pré-registro: `motor/pre_registro.md` (gravado no repositório antes dos testes).
Testes: `motor/lab_liquidez.py` → `motor/lab_liquidez.md` e `motor/lab_rodada.py` → `motor/lab_rodada.md`.

## 1. Hipóteses priorizadas

| # | Hipótese | Dado | Poder estatístico | Prioridade | Veredito |
|---|---|---|---|---|---|
| H1 | Odd menos eficiente em ligas de pouco volume (Série B/C, estaduais, copas) | sim, 5.194 jogos | bom no total (3.923 jogos no teste no tempo) | 1 | **Não vale** (força +0,31) |
| H5 | Resultados do mesmo concurso dependentes (zebras/empates em bloco) | sim, 299 concursos | detecta dispersão ≥ 1,23 | 2 | **Não vale** (D 0,91 e 1,04) |
| H1b | Empate subprecificado em jogos de clubes pequenos (exploratório) | sim, 697 jogos | — | — | **Promissor, não confirmado** (z +3,0 no histórico; força +0,93 no tempo) |
| H2 | Movimento quinta → fechamento e dispersão entre casas | parcial | médio | 3 | próxima sessão |
| H3 | Popularidade por combinação (rateio) | parcial | sem poder no dinheiro realizado | 4 | próxima sessão, com medida intermediária |
| H4 | Escolha da semana | sim | sem poder no dinheiro realizado | 5 | depois da H3 |

## 2. O que os testes mostraram

**H1 — Eficiência por liga.** Em todas as ligas, a odd de quinta promete o que entrega no favorito:
Série A 50,4% → 50,4%; Série B 47,1% → 47,3%; estaduais 57,0% → 55,5%; Europa 52,4% → 55,6% (nada passa no
controle de múltiplos testes). Recalibrar por liga, aprendendo só com o passado, não melhora o motor: força
+0,31 no total, nenhuma liga acima de +1,4. O mercado é tão eficiente na Série B e nos estaduais quanto na
Série A — pelo menos na odd que a Loteca recebe.

**H5 — Efeito de rodada.** Os 14 jogos de um concurso se comportam como independentes: a dispersão dos favoritos
que falham é 0,91 (faixa do acaso: 0,85 a 1,16) e a dos empates 1,04 (0,85 a 1,16). Concursos com 12+
favoritos certos: 4 observados × 4,1 previstos; com 6 ou menos: 101 × 103,5.

## 3. O que aprendemos que não sabíamos

1. **"Semana de zebra" não é padrão, é a conta normal.** Em 1 de cada 3 concursos (101 de 299) o favorito acerta
   6 jogos ou menos — exatamente o que as probabilidades preveem. E 12 ou mais favoritos certos só acontece em
   ~1,3% dos concursos. Quando a grade é equilibrada, errar muito é o esperado, não falha do motor.
2. **A chance de 14 que o motor calcula está certa.** Como os jogos são independentes, multiplicar jogo a jogo é o
   jeito correto; não há ganho em montar cartelas "contra rodadas de zebra".
3. **Liga de pouco volume não é mina de ouro.** A ideia (natural) de que o mercado erra mais na Série B ou nos
   estaduais não se confirma com 5 mil jogos.
4. **O único sinal novo é o empate em jogo de clube pequeno**: +5 pontos acima do prometido, repetido nos três
   períodos do histórico. Ainda não passa no teste no tempo, mas o duplo "favorito + empate" que o motor já usa
   aproveita exatamente esse lado. Fica em confirmação ao vivo (H1b), sem mexer no motor antes da prova.
5. **Conclusão de método:** depois de liga, rodada, indicadores de jogo e IA, a probabilidade do motor está no
   limite do que os dados conseguem provar. O que ainda pode render está no **dinheiro** (rateio e escolha da
   semana), onde a dificuldade é outra: poucos 14 no histórico — por isso o próximo teste precisa de uma medida
   intermediária com muitos dados.

## 4. Próxima sessão

**Tarefa:** H3 — viés do público jogo a jogo e o modelo de ganhadores, com medida que tenha poder.
- Medir, com ~3.900 jogos de enquete, quanto o público erra em relação à odd por tipo de resultado (favorito da
  casa, favorito visitante, empate, azarão) e se esse viés é estável no tempo.
- Testar o modelo de ganhadores no rateio oficial (540 concursos) pelo erro de previsão do número de ganhadores
  do 13 e do 14 (muitos dados), em vez do dinheiro realizado (poucos 14).

**Critério de aceite:** viés do público por tipo de resultado com intervalo de confiança e estabilidade nos três
períodos; erro do modelo de ganhadores com e sem o viés medido; veredito se a montagem por valor passa a ter
base para ser testada ao vivo.
