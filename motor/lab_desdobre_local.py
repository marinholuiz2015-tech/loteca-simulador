"""
H21b — busca local no desdobre de 13+ (pré-registro: motor/pre_registro.md, "Pré-registro H21b e H21c").

Parte do guloso (20.000 candidatas) e troca combinações enquanto a chance de 13+ sobe (até 300 trocas).
Mesmas semanas do H21. Saída: motor/lab_desdobre_local.md e .json
"""
import json
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import lab_desdobres as h15  # noqa: E402
import lab_rateio as h3  # noqa: E402
import lab_regra_luiz as h21  # noqa: E402

MAX_TROCAS = 300


def busca_local(cand, V, LPfull, sel):
    """melhora o conjunto sel (índices em cand) para a chance de pelo menos um 13+."""
    pv = np.exp(LPfull[V])                     # (n, 29)
    uniq, inv = np.unique(V, return_inverse=True)
    inv = inv.reshape(V.shape)
    cnt = np.zeros(len(uniq), int)
    dentro = np.zeros(len(cand), bool)
    dentro[sel] = True
    np.add.at(cnt, inv[sel].ravel(), 1)
    # vizinhanças repetem índices dentro da mesma linha só se a própria combinação coincidir: não acontece
    for _ in range(MAX_TROCAS):
        S = np.flatnonzero(dentro)
        excl = (pv[S] * (cnt[inv[S]] == 1)).sum(1)       # chance que só ela cobre
        k = S[np.argmin(excl)]
        perda = excl.min()
        np.add.at(cnt, inv[k], -1)
        dentro[k] = False
        fora = np.flatnonzero(~dentro)
        ganho = (pv[fora] * (cnt[inv[fora]] == 0)).sum(1)
        j = fora[np.argmax(ganho)]
        if ganho.max() > perda + 1e-12 and j != k:
            np.add.at(cnt, inv[j], 1)
            dentro[j] = True
        else:
            np.add.at(cnt, inv[k], 1)
            dentro[k] = True
            break
    return np.flatnonzero(dentro)


def main():
    base = {x["c"]: x for x in json.load(open(os.path.join(AQUI, "lab_regra_luiz.json")))["linhas"]}
    X = [x for x in h15.carregar() if x["c"] in base]
    linhas = []
    for x in X:
        LPfull = h3.universo(x["P"])
        cand = np.argpartition(-LPfull, h21.CAND)[:h21.CAND]
        cand = cand[np.argsort(-LPfull[cand])]
        Dc = (cand[:, None] // h15.POTV[None, :]) % 3
        V = h15.vizinhanca(Dc)
        item = {"c": x["c"]}
        for valor in (500, 1000):
            K = valor // c2.PRECO
            g = h15.d2_guloso(cand, V, LPfull, K)
            b = busca_local(cand, V, LPfull, g)
            item[f"G_{valor}"] = h15.avaliar_conj(cand[g], Dc[g], x, LPfull)
            item[f"L_{valor}"] = h15.avaliar_conj(cand[b], Dc[b], x, LPfull)
        linhas.append(item)
        print(x["c"], round(item["G_500"]["e_sem"], 4), round(item["L_500"]["e_sem"], 4), flush=True)
    relatorio(linhas)


def relatorio(L):
    out = ["# H21b — busca local no desdobre de 13+", "",
           f"Pré-registro: `motor/pre_registro.md` (H21b). {len(L)} semanas (as mesmas do H21), cofre fora.", "",
           "| Valor | Chance de 13+ média: guloso | busca local | ganho | 14 esperado: guloso / local | "
           "Semanas com prêmio feitas (esperadas): guloso | local |", "|---|---|---|---|---|---|---|"]
    res = {}
    for v in (500, 1000):
        g = np.mean([x[f"G_{v}"]["e_sem"] for x in L])
        lo = np.mean([x[f"L_{v}"]["e_sem"] for x in L])
        fg, eg = sum(x[f"G_{v}"]["f_sem"] for x in L), sum(x[f"G_{v}"]["e_sem"] for x in L)
        fl, el = sum(x[f"L_{v}"]["f_sem"] for x in L), sum(x[f"L_{v}"]["e_sem"] for x in L)
        e14g = sum(x[f"G_{v}"]["e14"] for x in L)
        e14l = sum(x[f"L_{v}"]["e14"] for x in L)
        res[v] = {"g": g, "l": lo, "ganho": lo / g - 1, "cal": fl / el}
        out.append(f"| R$ {v} | {g:.2%} | {lo:.2%} | {lo / g - 1:+.1%} | {e14g:.2f} / {e14l:.2f} | "
                   f"{fg} ({eg:.1f}) | {fl} ({el:.1f}) |")
    ok = res[500]["ganho"] >= 0.02 and res[500]["cal"] >= 0.7
    saida = "ENTRA (substitui o guloso)" if ok else "DESCARTA (o guloso fica)"
    out += ["", f"- Ganho a R$ 500: **{res[500]['ganho']:+.1%}** (régua +2%); feitas ÷ esperadas com a busca local: "
            f"**{res[500]['cal']:.2f}** (régua 0,7).", "", f"## Saída: **{saida}**"]
    with open(os.path.join(AQUI, "lab_desdobre_local.md"), "w") as f:
        f.write("\n".join(out) + "\n")
    with open(os.path.join(AQUI, "lab_desdobre_local.json"), "w") as f:
        json.dump({"saida": saida, "resumo": res, "linhas": L}, f, ensure_ascii=False)
    print("\n".join(out))


if __name__ == "__main__":
    main()
