"""
H16 — a maneira completa de jogar: P0 (R$ 200 fixos), P1 (= R1, frequência) e P2 (R1 + prêmio estimado da semana,
com freio de orçamento). Pré-registro: motor/pre_registro.md (H16). Cofre (1287+) fora.
Saída: motor/lab_jogo_completo.md e .json
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import camada3 as c3  # noqa: E402
import lab_rateio as h3  # noqa: E402

COFRE, TOPO, MIN_PASSADO = 1287, 500, 30
PRECO, MEDIA = c2.PRECO, 100
POTV = np.array(h3.POTV)
G = np.arange(14)


def semanas():
    odds, rat = c2.odds_por_concurso(), c2.rateio()
    S = []
    for c in sorted(odds):
        if c >= COFRE or len(odds[c]) != 14:
            continue
        r = [odds[c][j].get("resultado") for j in range(1, 15)]
        R, ant = rat.get(c) or {}, rat.get(c - 1) or {}
        pool = max(ant.get("estimado_proximo") or 0, ant.get("acumulado_proximo") or 0)
        if any(x not in ("1", "X", "2") for x in r) or pool <= 0 or not R.get("pool_14") or not R.get("pool_13") \
                or R.get("ganhadores_13") is None:
            continue
        P = np.array([np.clip(c2.prob_mercado(odds[c][j]), 1e-4, 1) for j in range(1, 15)])
        P = P / P.sum(1, keepdims=True)
        LP = h3.universo(P)
        top = np.argpartition(-LP, TOPO)[:TOPO]
        top = top[np.argsort(-LP[top])]
        D = (top[:, None] // POTV[None, :]) % 3
        res = np.array(["1X2".index(x) for x in r])
        dist = (D != res[None, :]).sum(1)
        p = np.exp(LP[top])
        S.append({"c": c, "p": p, "p13": p * ((1 - P) / P)[G, D].sum(1), "pool": pool,
                  "h14": (dist == 0).astype(int), "h13": (dist == 1).astype(int),
                  "pr14": float(c3.liquido(R["pool_14"] / (R["ganhadores_14"] + 1))),
                  "pr13": float(c3.liquido(R["pool_13"] / (R["ganhadores_13"] + 1)))})
    return S


def k_de(w, regra, tau):
    nota = w["p"] if regra == "P1" else w["p"] * w["pool"]
    return int(min((nota >= tau).sum(), 1000 // PRECO))


def calibra(passado, regra):
    lo, hi = 0.0, max(float((w["p"] if regra == "P1" else w["p"] * w["pool"]).max()) for w in passado) + 1
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if np.mean([k_de(w, regra, m) for w in passado]) > MEDIA else (lo, m)
    return hi


def main():
    S = semanas()
    L, gasto2 = [], 0.0
    for t in range(MIN_PASSADO, len(S)):
        w, item = S[t], {"c": S[t]["c"]}
        t1, t2 = calibra(S[:t], "P1"), calibra(S[:t], "P2")
        n_jog = t - MIN_PASSADO + 1
        k2 = k_de(w, "P2", t2)
        freio = gasto2 + k2 * PRECO > 1.15 * 200 * n_jog
        if freio:
            k2 = k_de(w, "P1", t1)
        gasto2 += k2 * PRECO
        for nome, k in (("P0", MEDIA), ("P1", k_de(w, "P1", t1)), ("P2", k2)):
            f14, f13 = int(w["h14"][:k].sum()), int(w["h13"][:k].sum())
            item[nome] = {"gasto": k * PRECO, "e14": float(w["p"][:k].sum()), "e13": float(w["p13"][:k].sum()),
                          "bruto": float(w["p"][:k].sum()) * w["pool"], "f14": f14, "f13": f13,
                          "din": f14 * w["pr14"] + f13 * w["pr13"]}
        item["freio"] = bool(freio)
        L.append(item)
    relatorio(L)


def forca(d):
    d = np.asarray(d, float)
    return float(d.mean() / (d.std(ddof=1) / math.sqrt(len(d)))) if d.std() > 0 else 0.0


def risco(L, k):
    saldo = pico = queda = 0.0
    seca = sm = 0
    for x in L:
        y = x[k]
        saldo += y["din"] - y["gasto"]
        pico = max(pico, saldo)
        queda = max(queda, pico - saldo)
        if y["gasto"]:
            seca = 0 if y["din"] > 0 else seca + 1
            sm = max(sm, seca)
    return queda, sm


def relatorio(L):
    n = len(L)
    T = {k: {c: sum(x[k][c] for x in L) for c in ("gasto", "e14", "e13", "bruto", "f14", "f13", "din")}
         for k in ("P0", "P1", "P2")}
    anos = n / 52
    nomes = {"P0": "P0 — R$ 200 fixos", "P1": "P1 — R1 (mais nas grades fáceis)",
             "P2": "P2 — R1 + prêmio da semana, com freio"}
    md = ["# H16 — a maneira completa de jogar", "",
          f"Pré-registro: `motor/pre_registro.md` (H16). {n} concursos testados no tempo (~{anos:.1f} anos), limites "
          f"só com o passado, cofre (1287+) fora. Freio acionado em {sum(x['freio'] for x in L)} semanas.", "",
          "| Regra | Gasto por semana | 14 por ano: esperado (feitos no total) | Bilhetes com 13 por ano: esperado "
          "(feitos no total) | Prêmio bruto esperado por real | Retorno realizado | Maior queda | Maior seca |",
          "|---|---|---|---|---|---|---|---|"]
    for k, t in T.items():
        q, sm = risco(L, k)
        md.append(f"| {nomes[k]} | R$ {t['gasto'] / n:,.0f} | {t['e14'] / anos:.2f} ({t['f14']}) | "
                  f"{t['e13'] / anos:.1f} ({t['f13']}) | {t['bruto'] / t['gasto']:.2f} | {t['din'] / t['gasto']:.0%} | "
                  f"R$ {q:,.0f} | {sm} semanas |".replace(",", "."))
    g2 = T["P2"]["gasto"] / n
    r_bruto = (T["P2"]["bruto"] / T["P2"]["gasto"]) / (T["P1"]["bruto"] / T["P1"]["gasto"])
    r14 = T["P2"]["e14"] / T["P1"]["e14"]
    S1, S2 = T["P1"]["gasto"], T["P2"]["gasto"]
    fd = forca([(x["P2"]["din"] / S2 - x["P1"]["din"] / S1) * n for x in L])
    ok = 170 <= g2 <= 230 and r_bruto >= 1.2 and r14 >= 0.9 and fd > -2
    md += ["", "## Veredito (P2 contra P1)", "",
           f"1. Gasto médio de P2: R$ {g2:.0f} por semana (régua R$ 170 a R$ 230): **{'sim' if 170 <= g2 <= 230 else 'não'}**",
           f"2. Prêmio bruto esperado por real: {r_bruto:.2f}× a P1 (régua 1,2×); 14 esperados {r14:.2f}× (régua ≥ 0,9): "
           f"**{'sim' if r_bruto >= 1.2 and r14 >= 0.9 else 'não'}**",
           f"3. Dinheiro realizado por real: força {fd:+.2f} (régua > −2): **{'sim' if fd > -2 else 'não'}**", "",
           f"## Saída: **{'SOMBRA' if ok else 'DESCARTA — a maneira de jogar fica P1 (R1)'}**", ""]
    open(os.path.join(AQUI, "lab_jogo_completo.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"totais": T, "ok": ok, "linhas": L}, open(os.path.join(AQUI, "lab_jogo_completo.json"), "w"),
              indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
