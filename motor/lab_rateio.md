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
| Por chance | 4.43% | 3 (5.0) | 17 | 56% | R$ 40.300 | 14% | 8.965% |
| Por valor | 1.16% | 0 (1.3) | 6 | 186% | R$ 11.693 | 4% | 0.140% |

Diferença de retorno realizado (valor − chance): -10% por concurso apostado; intervalo de 95% por bootstrap: -23% a +1%.

Calibração do modelo de ganhadores no resultado real, por popularidade do resultado (resíduo médio do log; 0 = calibrado, negativo = o modelo previa ganhadores demais):

| Popularidade do resultado | Concursos | Resíduo médio (real − previsto) |
|---|---|---|
| baixa (zebras) | 37 | +0.12 ± 0.19 |
| média | 38 | -0.09 ± 0.28 |
| alta (favoritos) | 38 | +0.06 ± 0.39 |

## Veredito

- H3a (viés do público estável): sim
- H3b (enquete prevê ganhadores além do mercado): sim
- Modelo bem calibrado nas zebras (onde o valor escolhe): sim
- Retorno esperado do valor maior que o da chance: sim

**Recomendado testar ao vivo** o fechamento por valor (lado a lado com o por chance, sem dinheiro a mais).

O dinheiro realizado é relatado mas não decide: com ~100 concursos e poucos 14, a diferença cabe no acaso.

## O que aprendemos que não sabíamos

1. **A ineficiência da Loteca está no público, não no mercado.** O apostador marca o mandante favorito 6,5 pontos
   acima da chance real e o azarão 3,1 abaixo (z +28 e −19), com o mesmo sinal nos três períodos.
2. **Dá para medir quantos vão acertar.** A enquete prevê os ganhadores do 13 bem além do mercado (força +4,0) e o
   modelo completo melhora o do 14 (força +4,2). Com a medida corrigida (ver desvio no pré-registro), o modelo de
   ganhadores está calibrado em todas as faixas de popularidade.
3. **O valor puro vai longe demais.** Ele foge tanto da massa que a chance de 14 cai de 4,4% para 1,2%: o modelo
   promete 186% de retorno, mas em 113 concursos fez 0 catorzes (1,3 esperados). Por isso o que vai ao vivo é a
   montagem **intermediária** (H3d, `motor/lab_rateio_h3d.md`), que perde no máximo 20% da chance de 14.
