"""
S1 — semanas de sobra: dá para reconhecer antes do fechamento as semanas em que o prêmio em jogo passa do total
apostado? Pré-registro: motor/pre_registro.md (S1). Saída: motor/lab_semanas_sobra.md e .json
"""
import json
import os
import sys

import numpy as np
from scipy.stats import spearmanr

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402

INICIO, COFRE = 1150, 1287


def main():
    r = c2.rateio()
    L = []
    for c in sorted(r):
        if not (INICIO <= c < COFRE):
            continue
        R, ant = r[c], r.get(c - 1) or {}
        if not R.get("arrecadacao") or not R.get("pool_14") or R.get("pool_13") is None:
            continue
        passado = [r[k] for k in range(c - 4, c) if r.get(k, {}).get("arrecadacao")]
        p13 = [r[k]["pool_13"] / r[k]["arrecadacao"] for k in r if k < c and r[k].get("arrecadacao")
               and r[k].get("pool_13")]
        est = ant.get("estimado_proximo") or ant.get("acumulado_proximo") or 0
        if len(passado) < 2 or not est or not p13:
            continue
        A = float(np.median([x["arrecadacao"] for x in passado]))
        prev = (est + float(np.median(p13)) * A) / A
        real = (R["pool_14"] + R["pool_13"]) / R["arrecadacao"]
        pago = ((R.get("ganhadores_14") or 0) * (R.get("premio_14") or 0)
                + (R.get("ganhadores_13") or 0) * (R.get("premio_13") or 0)) / R["arrecadacao"]
        L.append({"c": c, "prevista": prev, "real": real, "pago": pago, "fim05": c % 5 == 0,
                  "ganhadores_14": R.get("ganhadores_14") or 0})
    prev = np.array([x["prevista"] for x in L])
    real = np.array([x["real"] for x in L])
    rho = float(spearmanr(prev, real).correlation)
    marc = [x for x in L if x["prevista"] >= 1.0]
    acerto = float(np.mean([x["real"] >= 0.9 for x in marc])) if marc else 0.0
    frac = len(marc) / len(L)
    passa = rho >= 0.7 and acerto >= 0.7 and frac >= 0.05

    def faixa(lo, hi):
        g = [x for x in L if lo <= x["prevista"] < hi]
        if not g:
            return None
        return (len(g), float(np.mean([x["real"] for x in g])), float(np.mean([x["pago"] for x in g])),
                float(np.mean([x["ganhadores_14"] == 0 for x in g])))
    faixas = [("abaixo de 0,5", 0, 0.5), ("0,5 a 0,8", 0.5, 0.8), ("0,8 a 1,0", 0.8, 1.0), ("1,0 ou mais", 1.0, 99)]
    f05 = [x["real"] for x in L if x["fim05"]]
    out = [x["real"] for x in L if not x["fim05"]]
    md = ["# S1 — semanas de sobra: dá para saber antes?", "",
          f"Pré-registro: `motor/pre_registro.md` (S1). {len(L)} concursos ({L[0]['c']} a {L[-1]['c']}).", "",
          "Razão = prêmio em jogo (14 + 13) ÷ total apostado na semana. Acima de 1,0, o prêmio em jogo é maior que "
          "o que foi apostado.", "",
          f"- Semanas com razão real ≥ 1,0: **{np.mean(real >= 1):.0%}**; ≥ 0,67: {np.mean(real >= 0.67):.0%}.",
          f"- Correlação de postos entre prevista e real: **{rho:.2f}** (régua 0,7).",
          f"- Semanas marcadas (prevista ≥ 1,0): **{len(marc)}** ({frac:.0%}; régua 5%); com real ≥ 0,9: "
          f"**{acerto:.0%}** (régua 70%).", "",
          "| Razão prevista | Semanas | Razão real média | Pago de fato ÷ apostado (média) | Semanas sem ganhador do 14 |",
          "|---|---|---|---|---|"]
    for nome, lo, hi in faixas:
        v = faixa(lo, hi)
        if v:
            md.append(f"| {nome} | {v[0]} | {v[1]:.2f} | {v[2]:.0%} | {v[3]:.0%} |")
    md += ["", f"Concursos de final 0 ou 5: razão real média {np.mean(f05):.2f} ({len(f05)} semanas) contra "
           f"{np.mean(out):.2f} nas outras ({len(out)}).", "",
           f"## Saída: **{'PASSA — as semanas de sobra são reconhecíveis antes; segue para a frente 2' if passa else 'NÃO PASSA'}**",
           ""]
    open(os.path.join(AQUI, "lab_semanas_sobra.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"rho": rho, "marcadas": len(marc), "acerto": acerto, "passa": passa, "linhas": L},
              open(os.path.join(AQUI, "lab_semanas_sobra.json"), "w"), indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
