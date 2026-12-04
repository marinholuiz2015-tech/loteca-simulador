"""
H5 — Efeito de rodada (pré-registro: motor/pre_registro.md).

Os 14 resultados de um concurso são independentes, como o motor supõe ao calcular a chance de 14 e de 13?
Se zebras ou empates vierem "em bloco" na mesma rodada, a chance de 14 está errada e a montagem das cartelas
(e quanto investir) muda.

1. Dispersão por concurso: D = Σ(X−E)²/ΣVar para favoritos que falham e para empates; valor-p por simulação
   (10.000 rodadas com as mesmas probabilidades, independentes).
2. Correlação dos resíduos entre jogos do mesmo concurso × entre concursos diferentes (permutação).
3. Consequência prática: concursos com 12+ favoritos e com 6 ou menos, observado × previsto.
Saída: motor/lab_rodada.md
"""
import os
import sys
from collections import defaultdict

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lab_liquidez as base  # noqa: E402  (mesma base de jogos e probabilidades)

N_SIM = 10000
rng = np.random.default_rng(20261203)


def concursos():
    por = defaultdict(list)
    for j in base.base():
        por[j["c"]].append(j)
    return {c: js for c, js in por.items() if len(js) == 14}


def dispersao(C, evento):
    """evento(j) -> (prob do evento, aconteceu 0/1). D observado e D simulado sob independência."""
    X, E, V, P = [], [], [], []
    for js in C.values():
        pr = np.array([evento(j)[0] for j in js])
        ac = np.array([evento(j)[1] for j in js])
        X.append(ac.sum())
        E.append(pr.sum())
        V.append((pr * (1 - pr)).sum())
        P.append(pr)
    X, E, V = np.array(X), np.array(E), np.array(V)
    D = ((X - E) ** 2).sum() / V.sum()
    Pm = np.array(P)  # concursos x 14
    sims = np.empty(N_SIM)
    for s in range(N_SIM):
        xs = (rng.random(Pm.shape) < Pm).sum(1)
        sims[s] = ((xs - E) ** 2).sum() / V.sum()
    return D, float((sims >= D).mean()), np.percentile(sims, [2.5, 97.5]), X, Pm


def correlacao(C):
    """resíduo de cada jogo = [favorito venceu] − p(favorito). Média do produto entre pares do mesmo concurso
    × pares de concursos diferentes (permutação dos concursos)."""
    R = np.array([[(j["y"] == int(np.argmax(j["p"]))) - j["p"].max() for j in js] for js in C.values()])
    def media_pares(M):
        s = M.sum(1)
        return float(((s ** 2 - (M ** 2).sum(1)) / (14 * 13)).mean())
    obs = media_pares(R)
    nulos = []
    for _ in range(2000):
        Mp = np.array([rng.permutation(R[:, k]) for k in range(14)]).T  # embaralha cada posicao entre concursos
        nulos.append(media_pares(Mp))
    nulos = np.array(nulos)
    return obs, float((np.abs(nulos) >= abs(obs)).mean()), nulos.std()


def cauda(X_fav_falha, Pm_fav):
    """concursos com 12+ favoritos certos (2 ou menos falhas) e com 6 ou menos (8+ falhas)."""
    sims = (rng.random((N_SIM,) + Pm_fav.shape) < Pm_fav).sum(2)  # falhas simuladas
    out = {}
    for nome, f in (("12 ou mais favoritos certos", lambda x: x <= 2), ("6 ou menos favoritos certos", lambda x: x >= 8)):
        out[nome] = (int(f(X_fav_falha).sum()), float(f(sims).sum(1).mean()), np.percentile(f(sims).sum(1), [2.5, 97.5]))
    return out


def main():
    C = concursos()
    fav = lambda j: (1 - j["p"].max(), int(j["y"] != int(np.argmax(j["p"]))))  # noqa: E731  favorito falha
    emp = lambda j: (j["p"][1], int(j["y"] == 1))  # noqa: E731
    Df, pf, icf, Xf, Pf = dispersao(C, fav)
    De, pe, ice, Xe, Pe = dispersao(C, emp)
    rc, prc, sdc = correlacao(C)
    ca = cauda(Xf, Pf)
    md = ["# H5 — Efeito de rodada: os resultados de um concurso são independentes?", "",
          f"Concursos com os 14 jogos com odds: {len(C)}. Probabilidades do motor. Simulação: {N_SIM} rodadas independentes "
          "com as mesmas probabilidades. Pré-registro: `motor/pre_registro.md`.", "",
          "## 1. Dispersão por concurso", "",
          "D = 1 quando os resultados se comportam como independentes; D > 1 = zebras/empates vêm em bloco.", "",
          "| Contagem por concurso | Média observada | Média prevista | D observado | Faixa de D se independente (95%) | Valor-p |",
          "|---|---|---|---|---|---|",
          f"| Favoritos que falham | {Xf.mean():.2f} | {Pf.sum(1).mean():.2f} | {Df:.3f} | {icf[0]:.3f} a {icf[1]:.3f} | {pf:.3f} |",
          f"| Empates | {Xe.mean():.2f} | {Pe.sum(1).mean():.2f} | {De:.3f} | {ice[0]:.3f} a {ice[1]:.3f} | {pe:.3f} |", "",
          "## 2. Correlação entre jogos do mesmo concurso", "",
          f"Média do produto dos resíduos (favorito venceu − chance) entre pares do mesmo concurso: {rc:+.5f} "
          f"(erro sob independência {sdc:.5f}; valor-p por permutação {prc:.3f}).", "",
          "## 3. Consequência prática", "",
          "| Tipo de concurso | Observado | Previsto se independente | Faixa (95%) |", "|---|---|---|---|"]
    for k, (o, e, ic) in ca.items():
        md.append(f"| {k} | {o} | {e:.1f} | {ic[0]:.0f} a {ic[1]:.0f} |")
    dep = (pf < 0.05 and Df >= 1.15) or (pe < 0.05 and De >= 1.15)
    md += ["", "## Veredito", "",
           ("**VALE**: há dependência dentro da rodada — a chance de 14/13 calculada como independente está errada." if dep else
            f"**NÃO VALE**: os resultados de um concurso se comportam como independentes (D favoritos {Df:.2f}, valor-p {pf:.2f}; "
            f"D empates {De:.2f}, valor-p {pe:.2f}). A chance de 14 e de 13 que o motor calcula multiplicando jogo a jogo "
            "está certa, e as \"semanas de zebra\" são o acaso esperado.")]
    open(os.path.join(AQUI, "lab_rodada.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
