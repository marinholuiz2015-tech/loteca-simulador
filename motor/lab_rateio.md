# H3 — Rateio: popularidade do público e fechamento por valor

Pré-registro: `motor/pre_registro.md` (seção H3). Jogos com enquete e odds: 3702. Concursos completos (enquete, odds e rateio): 153 (898–1284).

## H3a — o que o público marca × a chance real (pontos percentuais)

| Resultado | Jogos | Público − chance | z | 1º terço | 2º terço | 3º terço |
|---|---|---|---|---|---|---|
| Favorito mandante vence | 2720 | +6.5 | +28.4 | +7.3 | +6.7 | +5.5 |
| Favorito visitante vence | 980 | +0.7 | +1.5 | +1.8 | +0.7 | -0.5 |
| Empate | 3702 | +1.4 | +10.3 | +0.5 | +1.8 | +1.9 |
| Azarão vence | 3702 | -3.1 | -19.5 | -2.7 | -3.4 | -3.1 |

**H3a: VALE** — o viés do público é grande e estável.

## H3b — prever quantos vão ganhar (erro do log dos ganhadores, no tempo)

M0 = só a chance de mercado do resultado; M1 = + popularidade na enquete; M2 = + concentração e prêmio (modelo atual). Força = melhora sobre o M0 ÷ erro.

| Alvo | Modelo | Concursos testados | Erro M0 | Erro do modelo | Força sobre M0 |
|---|---|---|---|---|---|
| Ganhadores do 14 | M1 | 113 | 1.120 | 1.095 | +1.03 |
| Ganhadores do 14 | M2 | 113 | 1.120 | 0.818 | +4.20 |
| Ganhadores do 13 | M1 | 113 | 1.164 | 0.905 | +4.04 |
| Ganhadores do 13 | M2 | 113 | 1.164 | 0.870 | +4.30 |

**H3b: VALE** — a enquete do público prevê os ganhadores além do mercado.

## H3c — fechamento por valor × por chance (R$ 2.592, 113 concursos no tempo)

| Montagem | Chance de 14 média | 14 feitos (esperados) | 13 ou 14 feitos | Retorno esperado pelo modelo | Prêmio realizado líquido | Retorno realizado | Popularidade das combinações |
|---|---|---|---|---|---|---|---|
| Por chance | 4.43% | 3 (5.0) | 17 | 53% | R$ 40.300 | 14% | 8.965% |
| Por valor | 1.31% | 0 (1.5) | 9 | 157% | R$ 13.526 | 5% | 0.196% |

Diferença de retorno realizado (valor − chance): -9% por concurso apostado; intervalo de 95% por bootstrap: -23% a +1%.

Calibração do modelo de ganhadores no resultado real, por popularidade do resultado (resíduo médio do log; 0 = calibrado, negativo = o modelo previa ganhadores demais):

| Popularidade do resultado | Concursos | Resíduo médio (real − previsto) |
|---|---|---|
| baixa (zebras) | 37 | -0.62 ± 0.13 |
| média | 38 | -0.50 ± 0.26 |
| alta (favoritos) | 38 | -0.05 ± 0.39 |

## Veredito

- H3a (viés do público estável): sim
- H3b (enquete prevê ganhadores além do mercado): sim
- Modelo bem calibrado nas zebras (onde o valor escolhe): não
- Retorno esperado do valor maior que o da chance: sim

**Ainda não recomendado**: falta pelo menos um dos critérios pré-registrados.

O dinheiro realizado é relatado mas não decide: com ~100 concursos e poucos 14, a diferença cabe no acaso.

## O que aprendemos que não sabíamos

1. **A ineficiência da Loteca está no público, não no mercado.** O apostador marca o mandante favorito 6,5 pontos
   acima da chance real e o azarão 3,1 pontos abaixo — com força enorme (z +28 e −19) e o mesmo sinal nos três
   períodos. O empate o público marca até um pouco acima (+1,4). O favorito visitante, praticamente na chance.
2. **Dá para medir quantos vão acertar.** A enquete prevê os ganhadores do 13 bem melhor que o mercado sozinho
   (erro do log 1,16 → 0,91, força +4,0); para o 14 o modelo completo também melhora (força +4,2).
3. **O valor puro vai longe demais.** Escolhendo só pelo valor, a montagem foge tanto da massa (popularidade
   0,2% contra 9,0%) que a chance de 14 cai de 4,4% para 1,3%. O modelo promete 157% de retorno, mas em 113
   concursos fez 0 catorzes (1,5 esperados) e devolveu 5% contra 14% da montagem por chance — diferença ainda
   dentro do acaso (−23% a +1%).
4. **O modelo de ganhadores erra para mais nas zebras** (prevê ~1,8 vez mais ganhadores do que acontece nos
   resultados pouco populares e médios). Esse erro é a favor do valor (os prêmios seriam maiores que o previsto),
   mas pelo critério pré-registrado o modelo não está calibrado — e sem calibração o retorno esperado não é confiável.

## Próximo passo (H3d, a pré-registrar)

Recalibrar o modelo de ganhadores (arrecadação e preço atuais, resíduo por popularidade) e testar uma montagem
**intermediária**: manter a chance de 14 perto da máxima e trocar só as combinações mais populares (as que dividem
o prêmio com centenas de pessoas) por outras quase tão prováveis e menos jogadas. Ao vivo, lado a lado com a por
chance, na conferência do motor, sem dinheiro a mais. Critério de aceite: ganhadores previstos calibrados
(resíduo dentro do erro em todas as faixas) e retorno esperado maior com perda de chance de 14 menor que 20%.
