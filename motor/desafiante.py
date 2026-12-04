"""
Placar dos desafiantes × motor, nos mesmos jogos, com a previsão gravada antes dos jogos.

Desafiantes hoje: IA (coleta/desafiante_ia.py, Opus 5.5) e odd mais recente de sábado (coleta/dados/
odds_quinta_sabado.csv, quando houver). Cada um é comparado com a previsão do motor que estava valendo quando ele
respondeu. Métricas: acerto do favorito, log-loss e Brier; força = ganho de log-loss ÷ erro (agrupado por concurso).
Regra: entra no motor só com força > 2 em 20 ou mais concursos (mesma régua dos KPIs).
Saída: motor/desafiante.md
"""
import csv
import json
import math
import os
from collections import defaultdict

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DADOS = os.path.join(RAIZ, "coleta", "dados")


def resultados():
    H = json.load(open(os.path.join(RAIZ, "data", "historico_cef.json"), encoding="utf-8"))["concursos"]
    out = {}
    for k, c in H.items():
        for j in c["jogos"]:
            a, b = j.get("nuGolEquipeUm"), j.get("nuGolEquipeDois")
            if a is not None and b is not None:
                out[(int(k), int(j["nuSequencial"]))] = 0 if a > b else (1 if a == b else 2)
    return out


def motor_em():
    """previsão do motor por (concurso, jogo, gerado_em)."""
    out = {}
    for r in csv.DictReader(open(os.path.join(AQUI, "registro_previsoes.csv"), encoding="utf-8")):
        out[(int(r["concurso"]), int(r["jogo"]), r["gerado_em_utc"])] = [float(r["p1"]), float(r["px"]), float(r["p2"])]
    return out


def desafiante_ia():
    arq = os.path.join(DADOS, "desafiante_ia.csv")
    out = {}
    if os.path.exists(arq):
        for r in csv.DictReader(open(arq, encoding="utf-8")):
            out[(int(r["concurso"]), int(r["jogo"]))] = ([float(r["p1"]), float(r["px"]), float(r["p2"])], r["previsao_motor_em_utc"])
    return out


def desafiante_sabado():
    arq = os.path.join(DADOS, "odds_quinta_sabado.csv")
    out = {}
    if os.path.exists(arq):
        for r in csv.DictReader(open(arq, encoding="utf-8")):
            try:
                out[(int(r["concurso"]), int(r["jogo"]))] = ([float(r["p1_sabado"]), float(r["px_sabado"]), float(r["p2_sabado"])],
                                                             [float(r["p1_quinta"]), float(r["px_quinta"]), float(r["p2_quinta"])])
            except (KeyError, ValueError):
                continue
    return out


def placar(pares):
    """pares: [(concurso, p_desafiante, p_motor, resultado)]."""
    if not pares:
        return None
    por = defaultdict(float)
    hd = hm = 0
    bd = bm = 0.0
    for c, pd, pm, y in pares:
        por[c] += math.log(max(pd[y], 1e-6)) - math.log(max(pm[y], 1e-6))
        hd += int(np.argmax(pd)) == y
        hm += int(np.argmax(pm)) == y
        o = np.eye(3)[y]
        bd += float(((np.array(pd) - o) ** 2).sum())
        bm += float(((np.array(pm) - o) ** 2).sum())
    n = len(pares)
    x = np.array(list(por.values()))
    w = np.array([sum(1 for c, *_ in pares if c == k) for k in por])
    m = x.sum() / n
    ep = math.sqrt(((x - m * w) ** 2).sum()) / n if len(x) > 1 else float("inf")
    return {"jogos": n, "concursos": len(por), "acerto_d": hd / n, "acerto_m": hm / n, "brier_d": bd / n, "brier_m": bm / n,
            "forca": m / ep if ep and ep != float("inf") else 0.0}


def main():
    res, mot = resultados(), motor_em()
    ia = [(c, p, mot[(c, j, em)], res[(c, j)]) for (c, j), (p, em) in desafiante_ia().items()
          if (c, j) in res and (c, j, em) in mot]
    sab = [(c, ps, pq, res[(c, j)]) for (c, j), (ps, pq) in desafiante_sabado().items() if (c, j) in res]
    md = ["# Desafiantes × motor (mesmos jogos, previsões gravadas antes dos jogos)", "",
          "Entra no motor só com força > 2 em 20 ou mais concursos.", "",
          "| Desafiante | Concursos | Jogos | Acerto do favorito: desafiante × motor | Brier: desafiante × motor | Força |",
          "|---|---|---|---|---|---|"]
    for nome, pares in (("IA (Opus 5.5) com os fatos da semana", ia), ("Odd mais recente de sábado", sab)):
        p = placar(pares)
        if not p:
            md.append(f"| {nome} | 0 | 0 | aguardando | — | — |")
            continue
        md.append(f"| {nome} | {p['concursos']} | {p['jogos']} | {p['acerto_d']:.1%} × {p['acerto_m']:.1%} | "
                  f"{p['brier_d']:.4f} × {p['brier_m']:.4f} | {p['forca']:+.2f} |")
    open(os.path.join(AQUI, "desafiante.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
