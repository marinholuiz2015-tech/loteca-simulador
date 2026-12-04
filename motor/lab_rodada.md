# H5 — Efeito de rodada: os resultados de um concurso são independentes?

Concursos com os 14 jogos com odds: 299. Probabilidades do motor. Simulação: 10000 rodadas independentes com as mesmas probabilidades. Pré-registro: `motor/pre_registro.md`.

## 1. Dispersão por concurso

D = 1 quando os resultados se comportam como independentes; D > 1 = zebras/empates vêm em bloco.

| Contagem por concurso | Média observada | Média prevista | D observado | Faixa de D se independente (95%) | Valor-p |
|---|---|---|---|---|---|
| Favoritos que falham | 6.68 | 6.71 | 0.908 | 0.850 a 1.162 | 0.874 |
| Empates | 3.88 | 3.63 | 1.041 | 0.852 a 1.161 | 0.291 |

## 2. Correlação entre jogos do mesmo concurso

Média do produto dos resíduos (favorito venceu − chance) entre pares do mesmo concurso: -0.00157 (erro sob independência 0.00140; valor-p por permutação 0.269).

## 3. Consequência prática

| Tipo de concurso | Observado | Previsto se independente | Faixa (95%) |
|---|---|---|---|
| 12 ou mais favoritos certos | 4 | 4.1 | 1 a 8 |
| 6 ou menos favoritos certos | 101 | 103.5 | 88 a 119 |

## Veredito

**NÃO VALE**: os resultados de um concurso se comportam como independentes (D favoritos 0.91, valor-p 0.87; D empates 1.04, valor-p 0.29). A chance de 14 e de 13 que o motor calcula multiplicando jogo a jogo está certa, e as "semanas de zebra" são o acaso esperado.
