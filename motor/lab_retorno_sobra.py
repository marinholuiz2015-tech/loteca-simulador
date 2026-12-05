"""
S2 — quanto rendem as montagens conforme a semana fica "de sobra" (pré-registro: motor/pre_registro.md, S2).
M1 = 100 mais prováveis; M3 = 100 de maior retorno esperado próprio entre as 1.296 mais prováveis. R$ 200.
Saída: motor/lab_retorno_sobra.md e .json
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import lab_gasto_flexivel as h11  # noqa: E402

INICIO, COFRE, K = 1150, 1287, 100
FAIXAS = [("abaixo de 0,5", 0, 0.5), ("0,5 a 0,8", 0.5, 0.8), ("0,8 a 1,0", 0.8, 1.0), ("1,0 ou mais", 1.0, 99)]


def razao_prevista(r, c):
    ant = r.get(c - 1) or {}
    passado = [r[k] for k in range(c - 4, c) if r.get(k, {}).get("arrecadacao")]
    p13 = [r[k]["pool_13"] / r[k]["arrecadacao"] for k in r if k < c and r[k].get("arrecadacao") and r[k].get("pool_13")]
    est = ant.get("estimado_proximo") or ant.get("acumulado_proximo") or 0
    if len(passado) < 2 or not est or not p13:
        return None
    A = float(np.median([x["arrecadacao"] for x in passado]))
    return (est + float(np.median(p13)) * A) / A


def main():
    r = c2.rateio()
    S = [w for w in h11.preparar() if INICIO <= w["c"] < COFRE]
    L = []
    for w in S:
        rp = razao_prevista(r, w["c"])
        R = r[w["c"]]
        if rp is None:
            continue
        pago = ((R.get("ganhadores_14") or 0) * (R.get("premio_14") or 0)
                + (R.get("ganhadores_13") or 0) * (R.get("premio_13") or 0)) / R["arrecadacao"]
        item = {"c": w["c"], "razao": rp, "medio": pago}
        for nome, sel in (("M1", np.arange(K)), ("M3", np.argsort(-w["ret"])[:K])):
            f14, f13 = int(w["h14"][sel].sum()), int(w["h13"][sel].sum())
            item[nome] = {"ev": float(w["ret"][sel].mean()), "real": (f14 * w["pr14"] + f13 * w["pr13"]) / (K * c2.PRECO),
                          "e13": float(w["p13"][sel].sum()), "f13": f13, "e14": float(w["p"][sel].sum()), "f14": f14}
        L.append(item)

    md = ["# S2 — quanto rendem as montagens conforme a semana fica \"de sobra\"", "",
          f"Pré-registro: `motor/pre_registro.md` (S2). {len(L)} concursos ({L[0]['c']}–{L[-1]['c']}), R$ 200 por semana, "
          "sempre dentro das 1.296 combinações mais prováveis.", "",
          "| Razão prevista | Semanas | Apostador médio recebeu | M1 esperado | M1 realizado | M3 esperado | M3 realizado | "
          "M3: bilhetes com 13 feitos (esperados) | M3: 14 feitos (esperados) |", "|---|---|---|---|---|---|---|---|---|"]
    for nome, lo, hi in FAIXAS:
        g = [x for x in L if lo <= x["razao"] < hi]
        if not g:
            continue

        def m(k, campo):
            return float(np.mean([x[k][campo] for x in g]))
        md.append(f"| {nome} | {len(g)} | {np.mean([x['medio'] for x in g]):.0%} | {m('M1', 'ev'):.0%} | "
                  f"{m('M1', 'real'):.0%} | {m('M3', 'ev'):.0%} | {m('M3', 'real'):.0%} | "
                  f"{sum(x['M3']['f13'] for x in g)} ({sum(x['M3']['e13'] for x in g):.1f}) | "
                  f"{sum(x['M3']['f14'] for x in g)} ({sum(x['M3']['e14'] for x in g):.2f}) |")
    alto = [x for x in L if x["razao"] >= 0.8]
    ev = float(np.mean([x["M3"]["ev"] for x in alto]))
    f13, e13 = sum(x["M3"]["f13"] for x in alto), sum(x["M3"]["e13"] for x in alto)
    d = np.array([x["M3"]["real"] - x["M3"]["ev"] for x in alto])
    forca = float(d.mean() / (d.std(ddof=1) / math.sqrt(len(d)))) if len(d) > 2 and d.std() > 0 else 0.0
    ok1, ok2 = ev >= 1.0, (e13 > 0 and f13 / e13 >= 0.7) and forca > -2
    md += ["", "## Veredito (semanas com razão prevista ≥ 0,8)", "",
           f"1. Retorno esperado médio da M3: **{ev:.0%}** (régua 100%): **{'sim' if ok1 else 'não'}**",
           f"2. Calibração: bilhetes com 13 feitos ÷ esperados = {f13 / e13 if e13 else 0:.2f} (régua 0,7); realizado − "
           f"esperado: força {forca:+.2f} (régua > −2): **{'sim' if ok2 else 'não'}**", "",
           f"## Saída: **{'SOMBRA' if ok1 and ok2 else 'DESCARTA'}**", ""]
    open(os.path.join(AQUI, "lab_retorno_sobra.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"ev_alto": ev, "f13": f13, "e13": e13, "forca": forca, "linhas": L},
              open(os.path.join(AQUI, "lab_retorno_sobra.json"), "w"), indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
