"""
H4e — a redução "contra o público" (aprovada na base sueca, H4c) na Loteca.
Pré-registro: motor/pre_registro.md (H4e). Mesma base e medida do H3d (lab_rateio_h3d.py).
Saída: motor/lab_externas_loteca.md
"""
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada3 as c3  # noqa: E402
import lab_rateio as h3  # noqa: E402
import lab_rateio_h3d as h3d  # noqa: E402

PISO = 0.80
ORC = {2592: 1296, 200: 100}
rng = np.random.default_rng(20261204)


def contra_publico(Q):
    """número de jogos em que a combinação foge do favorito do público (vetor do universo 3^14)."""
    v = np.zeros(1, np.int8)
    for i in range(14):
        f = int(np.argmax(Q[i]))
        v = (v[:, None] + np.array([0 if k == f else 1 for k in range(3)], np.int8)[None, :]).ravel()
    return v


def reducao(LP, p, contra, k):
    chance = np.argpartition(-LP, k)[:k]
    alvo = PISO * p[chance].sum()
    esc, m = chance, 0
    for mm in range(1, 15):
        ok = contra >= mm
        if ok.sum() < k:
            break
        s = np.argpartition(-np.where(ok, LP, -np.inf), k)[:k]
        if p[s].sum() >= alvo:
            esc, m = s, mm
        else:
            break
    return chance, esc, m


def main():
    _, conc = h3.carregar()
    L = {o: [] for o in ORC}
    for b in range(h3.INICIO_N, len(conc), h3.BLOCO):
        treino = conc[:b]
        T = [l for x in treino for l in h3d.linhas_m3(x)]
        coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
        for x in conc[b:b + h3.BLOCO]:
            LP, LQ = h3.universo(x["P"]), h3.universo(x["Q"])
            W3 = np.exp(h3d.prever_m3(coef, math.log(x["apostas_prev"]), LQ, LP, math.log(x["pool_prev"])))
            p = np.exp(LP)
            contra = contra_publico(x["Q"])
            ri, vz, R = h3.indice(x["r"]), h3.viz_idx(x["r"]), x["R"]
            g = R["ganhadores_14"]
            p14 = float(c3.liquido(R["pool_14"] / (g + 1)))
            p13 = float(c3.liquido(R["pool_13"] / (R["ganhadores_13"] + 1)))
            for orc, k in ORC.items():
                chance, red, m = reducao(LP, p, contra, k)
                item = {"c": x["c"], "m": m}
                for nome, s in (("chance", chance), ("reducao", red)):
                    ss = set(s.tolist())
                    n14, n13 = int(ri in ss), sum(v in ss for v in vz)
                    item[nome] = {"p14": float(p[s].sum()), "fez14": n14, "fez13": int(n14 or n13 > 0),
                                  "premio": n14 * p14 + n13 * p13, "w14": float(np.median(W3[s])),
                                  "ev": float((p[s] * x["pool_prev"] / (W3[s] + 0.5)).sum()) / orc}
                L[orc].append(item)
    md = ["# H4e — redução \"contra o público\" na Loteca", "",
          f"Pré-registro: `motor/pre_registro.md` (H4e). {len(L[2592])} concursos no tempo (mesma base do H3d).", "",
          "| Orçamento | Montagem | m médio | Chance de 14 média | 14 feitos (esperados) | 13 ou 14 feitos | Ganhadores previstos (mediana) | Retorno esperado (M3) | Retorno realizado |",
          "|---|---|---|---|---|---|---|---|---|"]
    passa = True
    difs = []
    for orc, Lo in L.items():
        n = len(Lo)
        for nome, rot in (("chance", "Máxima chance"), ("reducao", "Contra o público")):
            s = lambda c: sum(x[nome][c] for x in Lo)  # noqa: E731
            mm = f"{np.mean([x['m'] for x in Lo]):.1f}" if nome == "reducao" else "—"
            md.append(f"| R$ {orc:,} | {rot} | {mm} | {s('p14') / n:.2%} | {s('fez14')} ({s('p14'):.1f}) | {s('fez13')} | "
                      f"{np.median([x[nome]['w14'] for x in Lo]):,.0f} | {s('ev') / n:.0%} | {s('premio') / (orc * n):.0%} |"
                      .replace(",", "X").replace(".", ",").replace("X", "."))
        d = np.array([x["reducao"]["premio"] - x["chance"]["premio"] for x in Lo]) / orc
        bs = [rng.choice(d, len(d)).mean() for _ in range(5000)]
        lo, hi = np.percentile(bs, [2.5, 97.5])
        menos_gente = np.median([x["reducao"]["w14"] for x in Lo]) < np.median([x["chance"]["w14"] for x in Lo])
        passa = passa and d.mean() >= 0 and menos_gente
        difs.append(f"- R$ {orc:,}: diferença de retorno realizado (contra o público − máxima) {d.mean():+.1%} "
                    f"(IC 95% {lo:+.1%} a {hi:+.1%}); divide com menos gente: {'sim' if menos_gente else 'não'}"
                    .replace(",", "X").replace(".", ",").replace("X", ".") + ".")
    md += [""] + difs + ["", "## Veredito", "",
                         ("**VAI AO VIVO, lado a lado** com a máxima chance (sem dinheiro a mais)." if passa else
                          "**NÃO vai ao vivo**: piorou o retorno realizado na Loteca em algum orçamento.")]
    open(os.path.join(AQUI, "lab_externas_loteca.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
