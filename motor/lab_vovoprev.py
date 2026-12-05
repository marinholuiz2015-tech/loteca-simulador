"""
V1 — as VOVOPREVISÕES (previsão final de ganhadores publicada pela Vovoteca) preveem melhor que o nosso M3?
Pré-registro: motor/pre_registro.md (V1). Saída: motor/lab_vovoprev.md e .json
"""
import csv
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import lab_rateio as h3  # noqa: E402
import lab_rateio_h3d as h3d  # noqa: E402
import lab_torcida as h9  # noqa: E402

COFRE = 1287
ARQ = os.path.join(AQUI, "..", "coleta", "dados", "vovoteca_previsoes.csv")


def vovo_final():
    por = defaultdict(list)
    for r in csv.DictReader(open(ARQ, encoding="utf-8")):
        if r["final"] != "1":
            continue
        por[int(r["concurso"])].append(r)
    out = {}
    for c, L in por.items():
        r = sorted(L, key=lambda x: x["data"])[-1]

        def meio(a, b):
            if a in ("", None):
                return None
            a = float(a)
            return (a + float(b)) / 2 if b not in ("", None) else a
        v14 = 0.0 if r["acumulado_previsto"] == "1" else meio(r["p14_min"], r["p14_max"])
        v13 = meio(r["p13_min"], r["p13_max"])
        out[c] = (v14, v13)
    return out


def nosso():
    odds, massa, rat = c2.odds_por_concurso(), c2.massa_por_concurso(), c2.rateio()
    J = h9.jogos_enquete(odds, massa)
    _, completos = h3.carregar()
    completos = [y for y in completos if y["c"] < COFRE]
    out, cache = {}, {}
    for c in sorted(rat):
        if c >= COFRE or len(odds.get(c, {})) != 14:
            continue
        res = [odds[c][j]["resultado"] for j in range(1, 15)]
        R, ant = rat[c], rat.get(c - 1) or {}
        pool = max(ant.get("estimado_proximo") or 0, ant.get("acumulado_proximo") or 0)
        if any(x not in ("1", "X", "2") for x in res) or pool <= 0 or not ant.get("arrecadacao") \
                or R.get("ganhadores_13") is None or R.get("ganhadores_14") is None:
            continue
        tr = [y for y in completos if y["c"] < c]
        if len(tr) < 40:
            continue
        k = len(tr) // 20
        if k not in cache:
            T = [l for y in tr for l in h3d.linhas_m3(y)]
            coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
            cache = {k: (coef, h9.Pop([j for j in J if j["c"] < c]))}
        coef, A = cache[k]
        P = np.array([np.clip(c2.prob_mercado(odds[c][j]), 1e-4, 1) for j in range(1, 15)])
        Q = []
        for i in range(14):
            q = massa.get(c, {}).get(i + 1)
            Q.append(np.clip(np.asarray(q, float), 1e-3, 1) if q is not None else
                     np.clip(A.prever(P[i], odds[c][i + 1]["mandante"].strip().upper(),
                                      odds[c][i + 1]["visitante"].strip().upper()), 1e-3, 1))
        x = {"P": P, "r": ["1X2".index(s) for s in res], "R": R, "pool_prev": pool,
             "apostas_prev": ant["arrecadacao"] / c2.PRECO}
        e14, e13 = h9.erros(coef, x, np.array(Q))
        y14, y13 = math.log(R["ganhadores_14"] + 0.5), math.log(R["ganhadores_13"] + 0.5)
        out[c] = (y14 + e14, y13 + e13, y14, y13, R["ganhadores_14"], R["ganhadores_13"])
    return out


def forca(d):
    d = np.asarray(d, float)
    return float(d.mean() / (d.std(ddof=1) / math.sqrt(len(d)))) if len(d) > 2 and d.std() > 0 else 0.0


def main():
    V, N = vovo_final(), nosso()
    linhas = []
    for c in sorted(set(V) & set(N)):
        v14, v13 = V[c]
        p14, p13, y14, y13, g14, g13 = N[c]
        linhas.append({"c": c, "g14": g14, "g13": g13, "vovo14": v14, "vovo13": v13,
                       "nosso14": math.exp(p14) - 0.5, "nosso13": math.exp(p13) - 0.5,
                       "ev14": None if v14 is None else (math.log(v14 + 0.5) - y14) ** 2,
                       "ev13": None if v13 is None else (math.log(v13 + 0.5) - y13) ** 2,
                       "en14": (p14 - y14) ** 2, "en13": (p13 - y13) ** 2})
    res = {}
    for f in ("14", "13"):
        L = [x for x in linhas if x["ev" + f] is not None]
        d = [x["en" + f] - x["ev" + f] for x in L]
        res[f] = {"n": len(L), "rmse_vovo": math.sqrt(np.mean([x["ev" + f] for x in L])) if L else None,
                  "rmse_nosso": math.sqrt(np.mean([x["en" + f] for x in L])) if L else None, "forca": forca(d) if L else 0}
    passa = res["13"]["forca"] >= 2
    md = ["# V1 — VOVOPREVISÕES × nosso modelo de ganhadores", "",
          f"Pré-registro: `motor/pre_registro.md` (V1). Concursos com previsão final da Vovoteca e com o nosso M3: "
          f"{len(linhas)} (cofre fora).", "",
          "| Faixa | Concursos | Erro do log — Vovoteca | Erro do log — nosso M3 | Força (positivo = Vovoteca melhor) |",
          "|---|---|---|---|---|"]
    for f in ("14", "13"):
        r = res[f]
        if r["n"]:
            md.append(f"| {f} | {r['n']} | {r['rmse_vovo']:.3f} | {r['rmse_nosso']:.3f} | {r['forca']:+.2f} |")
    md += ["", "Últimos concursos (ganhadores reais × previstos):", "",
           "| Concurso | 14 real | 14 Vovoteca | 14 nosso | 13 real | 13 Vovoteca | 13 nosso |", "|---|---|---|---|---|---|---|"]
    for x in linhas[-12:]:
        def fm(v):
            return "—" if v is None else f"{v:,.0f}".replace(",", ".")
        md.append(f"| {x['c']} | {fm(x['g14'])} | {fm(x['vovo14'])} | {fm(x['nosso14'])} | {fm(x['g13'])} | "
                  f"{fm(x['vovo13'])} | {fm(x['nosso13'])} |")
    md += ["", f"## Saída: **{'VOVOTECA MELHOR NO 13 — o dado tem valor; próximo passo: calibrar com as vivas' if passa else 'NÃO PASSA — as previsões dela não acrescentam ao nosso modelo'}**", ""]
    open(os.path.join(AQUI, "lab_vovoprev.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"res": res, "passa": passa, "linhas": linhas}, open(os.path.join(AQUI, "lab_vovoprev.json"), "w"),
              indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
