"""
H12 — linha de gols (mais/menos 2,5) para prever o empate nos jogos incertos (pré-registro: motor/pre_registro.md).

Base: coleta/dados/fd (football-data, ligas europeias). Referência: probabilidade do motor (bet365 sem margem +
gama 1,04). A: recalibra o empate (a). B: empate ajustado por a + b·u, u = logit da chance de mais de 2,5 gols.
Teste no tempo por temporada; medida só nos jogos incertos (maior chance < 50%).
Saída: motor/lab_linha_gols.md e .json
"""
import csv
import glob
import json
import math
import os
import sys
from collections import defaultdict
from datetime import date

import numpy as np
from scipy.optimize import minimize

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402

FD = os.path.join(AQUI, "..", "coleta", "dados", "fd")
CORTE = date(2026, 11, 28)
PARES_OU = (("Avg>2.5", "Avg<2.5"), ("BbAv>2.5", "BbAv<2.5"), ("B365>2.5", "B365<2.5"))


def num(v):
    try:
        x = float(v)
        return x if x > 1 else None
    except (TypeError, ValueError):
        return None


def data(s):
    d, m, a = s.strip().split("/")
    a = int(a)
    return date(a + 2000 if a < 100 else a, int(m), int(d))


def carregar():
    J = []
    for arq in sorted(glob.glob(os.path.join(FD, "*.csv"))):
        temp = os.path.basename(arq)[:4]
        if not temp.isdigit():
            continue
        for r in csv.DictReader(open(arq, encoding="utf-8-sig", errors="replace")):
            if r.get("FTR") not in ("H", "D", "A") or not r.get("Date"):
                continue
            o = [num(r.get(k)) for k in ("B365H", "B365D", "B365A")]
            ou = None
            for a, b in PARES_OU:
                if num(r.get(a)) and num(r.get(b)):
                    ou = (num(r[a]), num(r[b]))
                    break
            if None in o or ou is None:
                continue
            try:
                d = data(r["Date"])
            except Exception:
                continue
            if d >= CORTE:
                continue
            p = np.asarray(c2.prob_mercado({"odd_1": o[0], "odd_x": o[1], "odd_2": o[2]}), float)
            pov = (1 / ou[0]) / (1 / ou[0] + 1 / ou[1])
            J.append({"temp": temp, "data": d, "liga": r.get("Div", ""), "p": np.clip(p, 1e-4, 1),
                      "lo": math.log(pov / (1 - pov)), "y": "HDA".index(r["FTR"])})
    return J


def ajusta(T, com_linha, mu):
    lp = np.log(np.array([j["p"] for j in T]))
    u = np.array([j["lo"] for j in T]) - mu
    y = np.array([j["y"] for j in T])

    def f(th):
        z = lp.copy()
        z[:, 1] += th[0] + (th[1] * u if com_linha else 0)
        z -= z.max(1, keepdims=True)
        lz = z - np.log(np.exp(z).sum(1, keepdims=True))
        return -lz[np.arange(len(y)), y].sum()
    return minimize(f, np.zeros(2), method="Nelder-Mead", options={"xatol": 1e-6, "fatol": 1e-6}).x


def prever(j, th, com_linha, mu):
    z = np.log(j["p"]).copy()
    z[1] += th[0] + (th[1] * (j["lo"] - mu) if com_linha else 0)
    z = np.exp(z - z.max())
    return z / z.sum()


def main():
    J = carregar()
    temps = sorted({j["temp"] for j in J})
    res, params = [], []
    for t in temps[1:]:
        T = [j for j in J if j["temp"] < t]
        mu = float(np.mean([j["lo"] for j in T]))
        tA, tB = ajusta(T, False, mu), ajusta(T, True, mu)
        params.append((t, float(tA[0]), float(tB[0]), float(tB[1])))
        for j in J:
            if j["temp"] != t:
                continue
            pa, pb = prever(j, tA, False, mu), prever(j, tB, True, mu)
            res.append({"data": j["data"].isoformat(), "incerto": bool(j["p"].max() < 0.5), "y": j["y"],
                        "llA": -math.log(pa[j["y"]]), "llB": -math.log(pb[j["y"]]),
                        "brA": float(((pa - np.eye(3)[j["y"]]) ** 2).sum()),
                        "brB": float(((pb - np.eye(3)[j["y"]]) ** 2).sum()),
                        "eA": float(pa[1]), "eB": float(pb[1]), "lo": j["lo"]})

    def medir(R):
        por = defaultdict(list)
        for r in R:
            por[r["data"]].append(r["llA"] - r["llB"])
        n = len(R)
        m = sum(sum(v) for v in por.values()) / n
        ep = math.sqrt(sum((sum(v) - m * len(v)) ** 2 for v in por.values())) / n
        return {"jogos": n, "ll_A": float(np.mean([r["llA"] for r in R])), "ll_B": float(np.mean([r["llB"] for r in R])),
                "br_A": float(np.mean([r["brA"] for r in R])), "br_B": float(np.mean([r["brB"] for r in R])),
                "ganho": m, "forca": m / ep if ep else 0.0}
    inc = [r for r in res if r["incerto"]]
    mi, mt = medir(inc), medir(res)
    passa = mi["forca"] >= 2

    # leitura: empate real × previsto nos incertos, por terço da linha de gols
    inc_s = sorted(inc, key=lambda r: r["lo"])
    tercos = []
    for i, nome in enumerate(("poucos gols esperados", "meio", "muitos gols esperados")):
        parte = inc_s[i * len(inc_s) // 3:(i + 1) * len(inc_s) // 3]
        tercos.append((nome, len(parte), float(np.mean([r["y"] == 1 for r in parte])),
                       float(np.mean([r["eA"] for r in parte])), float(np.mean([r["eB"] for r in parte]))))

    md = ["# H12 — linha de gols para prever o empate nos jogos incertos", "",
          f"Pré-registro: `motor/pre_registro.md` (H12). Base: football-data, {len(J)} jogos europeus com odds de 1X2 "
          f"e linha de 2,5 gols; teste no tempo por temporada ({temps[1]} a {temps[-1]}).", "",
          "## Resultado", "",
          "| Jogos | Quantos | Log-loss A (só recalibra o empate) | Log-loss B (+ linha de gols) | Brier A | Brier B | Força |",
          "|---|---|---|---|---|---|---|",
          f"| **Incertos (maior chance < 50%)** | {mi['jogos']} | {mi['ll_A']:.4f} | {mi['ll_B']:.4f} | {mi['br_A']:.4f} | "
          f"{mi['br_B']:.4f} | **{mi['forca']:+.2f}** |",
          f"| Todos | {mt['jogos']} | {mt['ll_A']:.4f} | {mt['ll_B']:.4f} | {mt['br_A']:.4f} | {mt['br_B']:.4f} | "
          f"{mt['forca']:+.2f} |", "",
          "## Empate nos jogos incertos, por linha de gols", "",
          "| Linha de gols | Jogos | Empate real | Empate previsto (A) | Empate previsto (B) |", "|---|---|---|---|---|"]
    md += [f"| {n} | {k} | {e:.1%} | {a:.1%} | {b:.1%} |" for n, k, e, a, b in tercos]
    md += ["", "Coeficiente da linha de gols (b, por temporada de teste; negativo = menos gols esperados → mais empate): " +
           ", ".join(f"{t}: {b:+.2f}" for t, _, _, b in params), "",
           f"## Saída: **{'PASSA → 12b: coletar a linha de gols dos jogos da Loteca e rodar em sombra' if passa else 'DESCARTA'}**", ""]
    open(os.path.join(AQUI, "lab_linha_gols.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"incertos": mi, "todos": mt, "tercos": tercos, "params": params, "passa": passa},
              open(os.path.join(AQUI, "lab_linha_gols.json"), "w"), ensure_ascii=False, indent=1)
    print("\n".join(md))


if __name__ == "__main__":
    main()
