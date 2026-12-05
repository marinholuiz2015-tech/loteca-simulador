"""
H13 (casa mais precisa nos jogos incertos) e H14 (margem pelo método de Shin) — pré-registro: motor/pre_registro.md.

Base football-data (coleta/dados/fd), teste no tempo por temporada, medida só nos jogos incertos (maior chance < 50%
pela referência). Toda variante leva o ajuste do empate (a) aprendido com as temporadas anteriores.
Saída: motor/lab_fonte_margem.md e .json
"""
import csv
import glob
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np
from scipy.optimize import brentq, minimize_scalar

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import lab_linha_gols as h12  # noqa: E402


def shin(odds):
    pi = 1 / np.asarray(odds, float)
    S = pi.sum()

    def probs(z):
        return (np.sqrt(z * z + 4 * (1 - z) * pi * pi / S) - z) / (2 * (1 - z))
    try:
        z = brentq(lambda z: probs(z).sum() - 1, 0.0, 0.4)
    except ValueError:
        return pi / S
    p = probs(z)
    return p / p.sum()


def carregar():
    J = []
    for arq in sorted(glob.glob(os.path.join(h12.FD, "*.csv"))):
        temp = os.path.basename(arq)[:4]
        if not temp.isdigit():
            continue
        for r in csv.DictReader(open(arq, encoding="utf-8-sig", errors="replace")):
            if r.get("FTR") not in ("H", "D", "A") or not r.get("Date"):
                continue
            b = [h12.num(r.get(k)) for k in ("B365H", "B365D", "B365A")]
            pn = [h12.num(r.get(k)) for k in ("PSH", "PSD", "PSA")]
            av = [h12.num(r.get(k)) for k in ("AvgH", "AvgD", "AvgA")]
            if None in av:
                av = [h12.num(r.get(k)) for k in ("BbAvH", "BbAvD", "BbAvA")]
            if None in b:
                continue
            try:
                d = h12.data(r["Date"])
            except Exception:
                continue
            if d >= h12.CORTE:
                continue

            def motor(o):
                return np.clip(np.asarray(c2.prob_mercado({"odd_1": o[0], "odd_x": o[1], "odd_2": o[2]}), float), 1e-4, 1)
            J.append({"temp": temp, "data": d.isoformat(), "y": "HDA".index(r["FTR"]), "ref": motor(b),
                      "shin": np.clip(shin(b), 1e-4, 1),
                      "pin": motor(pn) if None not in pn else None, "med": motor(av) if None not in av else None})
    return J


def a_empate(T, chave):
    lp = np.log(np.array([j[chave] for j in T]))
    y = np.array([j["y"] for j in T])

    def f(a):
        z = lp.copy()
        z[:, 1] += a
        z -= z.max(1, keepdims=True)
        lz = z - np.log(np.exp(z).sum(1, keepdims=True))
        return -lz[np.arange(len(y)), y].sum()
    return minimize_scalar(f, bounds=(-1, 1), method="bounded").x


def prob(j, chave, a):
    z = np.log(j[chave]).copy()
    z[1] += a
    z = np.exp(z - z.max())
    return z / z.sum()


def comparar(J, chaves):
    temps = sorted({j["temp"] for j in J})
    R = []
    for t in temps[1:]:
        T = [j for j in J if j["temp"] < t]
        a = {k: a_empate(T, k) for k in ("ref",) + chaves}
        for j in J:
            if j["temp"] != t or j["ref"].max() >= 0.5:
                continue
            pr = prob(j, "ref", a["ref"])
            item = {"data": j["data"], "ll_ref": -math.log(pr[j["y"]]), "ac_ref": int(pr.argmax() == j["y"])}
            for k in chaves:
                pk = prob(j, k, a[k])
                item["ll_" + k] = -math.log(pk[j["y"]])
                item["ac_" + k] = int(pk.argmax() == j["y"])
            R.append(item)
    out = {}
    for k in chaves:
        por = defaultdict(float)
        cnt = defaultdict(int)
        for r in R:
            por[r["data"]] += r["ll_ref"] - r["ll_" + k]
            cnt[r["data"]] += 1
        n = len(R)
        m = sum(por.values()) / n
        ep = math.sqrt(sum((por[d] - m * cnt[d]) ** 2 for d in por)) / n
        out[k] = {"jogos": n, "ll_ref": float(np.mean([r["ll_ref"] for r in R])),
                  "ll": float(np.mean([r["ll_" + k] for r in R])), "ac_ref": float(np.mean([r["ac_ref"] for r in R])),
                  "ac": float(np.mean([r["ac_" + k] for r in R])), "forca": m / ep if ep else 0.0}
    return out


def main():
    J = carregar()
    h13 = comparar([j for j in J if j["pin"] is not None and j["med"] is not None], ("pin", "med"))
    h14 = comparar(J, ("shin",))
    melhor = max(("pin", "med"), key=lambda k: h13[k]["forca"])
    passa13 = h13[melhor]["forca"] >= 2.24
    passa14 = h14["shin"]["forca"] >= 2
    nome = {"pin": "Pinnacle", "med": "Média das casas", "shin": "bet365 pelo método de Shin"}
    md = ["# H13 e H14 — casa mais precisa e margem pelo método de Shin, nos jogos incertos", "",
          "Pré-registro: `motor/pre_registro.md` (H13 e H14). Base: football-data, ligas europeias, teste no tempo por "
          "temporada. Jogos incertos = maior chance < 50% pela referência (bet365 sem margem + gama 1,04, o motor).", "",
          "| Teste | Variante | Jogos incertos | Log-loss referência | Log-loss variante | Acerto referência | "
          "Acerto variante | Força | Régua |", "|---|---|---|---|---|---|---|---|---|"]
    for k in ("pin", "med"):
        v = h13[k]
        md.append(f"| H13 | {nome[k]} | {v['jogos']} | {v['ll_ref']:.4f} | {v['ll']:.4f} | {v['ac_ref']:.1%} | "
                  f"{v['ac']:.1%} | **{v['forca']:+.2f}** | 2,24 |")
    v = h14["shin"]
    md.append(f"| H14 | {nome['shin']} | {v['jogos']} | {v['ll_ref']:.4f} | {v['ll']:.4f} | {v['ac_ref']:.1%} | "
              f"{v['ac']:.1%} | **{v['forca']:+.2f}** | 2 |")
    md += ["", "## Saída", "",
           f"- **H13:** {'PASSA (' + nome[melhor] + ') → sombra na Loteca' if passa13 else 'DESCARTA'}",
           f"- **H14:** {'PASSA → sombra no motor' if passa14 else 'DESCARTA'}", ""]
    open(os.path.join(AQUI, "lab_fonte_margem.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"h13": h13, "h14": h14, "passa13": passa13, "passa14": passa14},
              open(os.path.join(AQUI, "lab_fonte_margem.json"), "w"), ensure_ascii=False, indent=1)
    print("\n".join(md))


if __name__ == "__main__":
    main()
