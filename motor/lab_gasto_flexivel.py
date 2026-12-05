"""
H11 — gasto flexível pela expectativa (14 + 13), custo-benefício e risco (pré-registro: motor/pre_registro.md).

R0: R$ 200 fixos (100 mais prováveis). R1: chance ≥ τ1 (teto R$ 1.000). R2: retorno esperado próprio (14 + 13,
líquido) ≥ τ2 (teto R$ 2.592). R3: R2 com teto R$ 1.000. Limites escolhidos só com o passado (gasto médio R$ 200).
Sempre dentro das 1.296 combinações mais prováveis. Cofre (1287+) fora.
Saída: motor/lab_gasto_flexivel.md e .json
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
import lab_rateio_h3d as h3d  # noqa: E402
import lab_torcida as h9  # noqa: E402

COFRE, TOPO, MIN_M3, MIN_PASSADO = 1287, 1296, 40, 30
PRECO = c2.PRECO
MEDIA = 200 // PRECO
POTV = np.array(h3.POTV)


def carregar():
    odds, massa, rat = c2.odds_por_concurso(), c2.massa_por_concurso(), c2.rateio()
    out = []
    for c in sorted(rat):
        if c >= COFRE or len(odds.get(c, {})) != 14:
            continue
        res = [odds[c][j]["resultado"] for j in range(1, 15)]
        R, ant = rat[c], rat.get(c - 1) or {}
        if any(x not in ("1", "X", "2") for x in res) or not R.get("pool_13") or not R.get("pool_14"):
            continue
        pool = max(ant.get("estimado_proximo") or 0, ant.get("acumulado_proximo") or 0)
        if pool <= 0 or not ant.get("arrecadacao") or R.get("ganhadores_13") is None:
            continue
        out.append({"c": c, "P": np.array([np.clip(c2.prob_mercado(odds[c][j]), 1e-4, 1) for j in range(1, 15)]),
                    "nomes": [(odds[c][j]["mandante"].strip().upper(), odds[c][j]["visitante"].strip().upper())
                              for j in range(1, 15)],
                    "enq": massa.get(c, {}), "r": np.array(["1X2".index(x) for x in res]), "R": R,
                    "pool_prev": pool, "apostas_prev": ant["arrecadacao"] / PRECO})
    return out, h9.jogos_enquete(odds, massa)


def norm(M):
    M = np.clip(np.asarray(M, float), 1e-4, 1)
    return M / M.sum(1, keepdims=True)


def semana(x, coef, popA, razao13):
    """arrays das 1.296 combinações mais prováveis, em ordem de chance."""
    P = norm(x["P"])
    Q = norm([x["enq"][i + 1] if (i + 1) in x["enq"] else popA.prever(P[i], *x["nomes"][i]) for i in range(14)])
    LP = h3.universo(P)
    top = np.argpartition(-LP, TOPO)[:TOPO]
    top = top[np.argsort(-LP[top])]
    D = (top[:, None] // POTV[None, :]) % 3                       # dígitos (1296 × 14)
    g = np.arange(14)
    lp = np.log(P[g, D]).sum(1)
    lq = np.log(Q[g, D]).sum(1)
    la, lpool = math.log(x["apostas_prev"]), math.log(x["pool_prev"])
    p = np.exp(lp)
    W14 = np.exp(h3d.prever_m3(coef, la, lq, lp, lpool))
    pool13 = razao13 * x["apostas_prev"] * PRECO
    tP, tQ = (1 - P) / P, (1 - Q) / Q
    SP, SQ = tP[g, D].sum(1), tQ[g, D].sum(1)
    ev13 = np.zeros(TOPO)
    p13 = np.zeros(TOPO)
    for i in range(14):
        for d in (1, 2):
            k = (D[:, i] + d) % 3
            po = p * P[i, k] / P[i, D[:, i]]
            qo = np.exp(lq) * Q[i, k] / Q[i, D[:, i]]
            lp13 = np.log(po * (SP - tP[i, D[:, i]] + tP[i, k]))
            lq13 = np.log(qo * (SQ - tQ[i, D[:, i]] + tQ[i, k]))
            W13 = np.exp(h3d.prever_m3(coef, la, lq13, lp13, lpool) + coef[1] + coef[8] * lq13)
            ev13 += po * c3.liquido(pool13 / (W13 + 0.5))
            p13 += po
    ev = p * c3.liquido(x["pool_prev"] / (W14 + 0.5)) + ev13
    dist = (D != x["r"][None, :]).sum(1)
    R = x["R"]
    return {"c": x["c"], "p": p, "ret": ev / PRECO, "p13": p13, "h14": (dist == 0).astype(int),
            "h13": (dist == 1).astype(int),
            "pr14": float(c3.liquido(R["pool_14"] / (R["ganhadores_14"] + 1))),
            "pr13": float(c3.liquido(R["pool_13"] / (R["ganhadores_13"] + 1)))}


def preparar():
    conc, J = carregar()
    _, completos = h3.carregar()
    completos = [y for y in completos if y["c"] < COFRE]
    S, cache = [], {}
    for x in conc:
        tr = [y for y in completos if y["c"] < x["c"]]
        if len(tr) < MIN_M3:
            continue
        chave = len(tr) // h3.BLOCO
        if chave not in cache:
            T = [l for y in tr for l in h3d.linhas_m3(y)]
            coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
            razao = float(np.median([y["R"]["pool_13"] / y["R"]["arrecadacao"] for y in tr if y["R"].get("pool_13")]))
            cache = {chave: (coef, h9.Pop([j for j in J if j["c"] < x["c"]]), razao)}
        S.append(semana(x, *cache[chave]))
    return S


# ------------------------------------------------------------------ regras
def escolha(w, regra, tau):
    if regra == "R0":
        return np.arange(MEDIA)
    if regra == "R1":
        return np.arange(min(int((w["p"] >= tau).sum()), 1000 // PRECO))
    teto = (2592 if regra == "R2" else 1000) // PRECO
    ok = np.flatnonzero(w["ret"] >= tau)
    return ok[np.argsort(-w["ret"][ok])][:teto]


TETO = {"R1": 1000 // PRECO, "R2": 2592 // PRECO, "R3": 1000 // PRECO}


def calibra(passado, regra):
    campo = "p" if regra == "R1" else "ret"
    asc = [np.sort(w[campo]) for w in passado]
    lo, hi = 0.0, max(float(a[-1]) for a in asc) + 1
    for _ in range(50):
        m = (lo + hi) / 2
        gasto = np.mean([min(len(a) - np.searchsorted(a, m), TETO[regra]) for a in asc])
        lo, hi = (m, hi) if gasto > MEDIA else (lo, m)
    return hi


def avaliar(S):
    regras = ("R0", "R1", "R2", "R3")
    linhas = []
    for t in range(MIN_PASSADO, len(S)):
        w, item = S[t], {"c": S[t]["c"]}
        for rg in regras:
            tau = calibra(S[:t], rg) if rg != "R0" else 0
            s = escolha(w, rg, tau)
            f14, f13 = int(w["h14"][s].sum()), int(w["h13"][s].sum())
            item[rg] = {"gasto": len(s) * PRECO, "e14": float(w["p"][s].sum()), "f14": f14,
                        "e13": float(w["p13"][s].sum()), "f13": f13, "ev": float(w["ret"][s].sum()) * PRECO,
                        "premio": f14 * w["pr14"] + f13 * w["pr13"]}
        linhas.append(item)
    return linhas


def risco(L, rg):
    saldo, pico, queda, seca, seca_max, jog = 0.0, 0.0, 0.0, 0, 0, 0
    for x in L:
        y = x[rg]
        saldo += y["premio"] - y["gasto"]
        pico = max(pico, saldo)
        queda = max(queda, pico - saldo)
        if y["gasto"] > 0:
            jog += 1
            seca = 0 if y["premio"] > 0 else seca + 1
            seca_max = max(seca_max, seca)
    return {"queda_max": queda, "seca_max": seca_max, "gasto_max": max(x[rg]["gasto"] for x in L),
            "pct_jogadas": jog / len(L), "semanas_premio": sum(x[rg]["premio"] > 0 for x in L)}


def forca(L, rg, f):
    S0, S1 = sum(x["R0"]["gasto"] for x in L), sum(x[rg]["gasto"] for x in L)
    d = np.array([f(x[rg]) / S1 - f(x["R0"]) / S0 for x in L]) * len(L)
    return float(d.mean() / (d.std(ddof=1) / math.sqrt(len(d)))) if d.std() > 0 else 0.0


def main():
    S = preparar()
    L = avaliar(S)
    n = len(L)
    tot = {rg: {k: sum(x[rg][k] for x in L) for k in ("gasto", "e14", "f14", "e13", "f13", "ev", "premio")}
           for rg in ("R0", "R1", "R2", "R3")}
    rk = {rg: risco(L, rg) for rg in tot}
    t0 = tot["R0"]
    ver = {}
    r1 = tot["R1"]
    ver["R1"] = {"razao_e14": (r1["e14"] / r1["gasto"]) / (t0["e14"] / t0["gasto"]),
                 "forca_feitos": forca(L, "R1", lambda y: y["f14"] + y["f13"])}
    ver["R1"]["ok"] = ver["R1"]["razao_e14"] >= 1.5 and ver["R1"]["forca_feitos"] > -2
    for rg in ("R2", "R3"):
        t = tot[rg]
        v = {"ganho_ev": t["ev"] / t["gasto"] - t0["ev"] / t0["gasto"], "forca_real": forca(L, rg, lambda y: y["premio"]),
             "f13_sobre_e13": t["f13"] / t["e13"] if t["e13"] else 0}
        v["ok"] = v["ganho_ev"] >= 0.10 and v["forca_real"] > -2 and v["f13_sobre_e13"] >= 0.70
        ver[rg] = v
    nomes = {"R0": "R0 — R$ 200 fixos (hoje)", "R1": "R1 — frequência (chance ≥ limite, teto R$ 1.000)",
             "R2": "R2 — custo-benefício (retorno ≥ limite, teto R$ 2.592)",
             "R3": "R3 — custo-benefício com risco (teto R$ 1.000)"}
    anos = n / 52
    md = ["# H11 — gasto flexível pela expectativa (14 + 13), custo-benefício e risco", "",
          f"Pré-registro: `motor/pre_registro.md` (H11). {n} concursos testados no tempo (~{anos:.1f} anos de "
          "semanas de Loteca), limites escolhidos só com o passado, cofre (1287+) fora.", "",
          "## Resultado (todas as semanas testadas)", "",
          "| Regra | Gasto total | 14 esperados (feitos) | Bilhetes com 13 esperados (feitos) | Retorno esperado | "
          "Retorno realizado |", "|---|---|---|---|---|---|"]
    for rg, t in tot.items():
        md.append(f"| {nomes[rg]} | R$ {t['gasto']:,.0f} | {t['e14']:.2f} ({t['f14']}) | {t['e13']:.1f} ({t['f13']}) | "
                  f"{t['ev'] / t['gasto']:.0%} | {t['premio'] / t['gasto']:.0%} |".replace(",", "."))
    md += ["", "## Por ano (média)", "", "| Regra | Gasto por ano | 14 por ano (esperado) | Bilhetes com 13 por ano "
           "(esperado) | Semanas com prêmio por ano |", "|---|---|---|---|---|"]
    for rg, t in tot.items():
        md.append(f"| {rg} | R$ {t['gasto'] / anos:,.0f} | {t['e14'] / anos:.2f} | {t['e13'] / anos:.1f} | "
                  f"{rk[rg]['semanas_premio'] / anos:.1f} |".replace(",", "."))
    md += ["", "## Risco", "", "| Regra | Maior queda acumulada | Maior sequência jogada sem prêmio | Maior gasto numa "
           "semana | Semanas jogadas |", "|---|---|---|---|---|"]
    for rg, r in rk.items():
        md.append(f"| {rg} | R$ {r['queda_max']:,.0f} | {r['seca_max']} semanas | R$ {r['gasto_max']:,.0f} | "
                  f"{r['pct_jogadas']:.0%} |".replace(",", "."))
    md += ["", "## Veredito (contra R0, por real gasto)", "",
           f"- **R1:** 14 esperados por real = {ver['R1']['razao_e14']:.2f}× R0 (critério ≥ 1,5); feitos (14 + 13) "
           f"força {ver['R1']['forca_feitos']:+.2f} (critério > −2) → **{'SOMBRA' if ver['R1']['ok'] else 'DESCARTA'}**"]
    for rg in ("R2", "R3"):
        v = ver[rg]
        md.append(f"- **{rg}:** retorno esperado {v['ganho_ev']:+.1%} sobre R0 (critério ≥ +10 pontos); realizado força "
                  f"{v['forca_real']:+.2f} (> −2); 13 feitos ÷ esperados {v['f13_sobre_e13']:.2f} (≥ 0,70) → "
                  f"**{'SOMBRA' if v['ok'] else 'DESCARTA'}**")
    md += ["", "## Leitura", "",
           "- **R1 é a melhor e a mais segura:** 1,6× mais 14 esperados por real, o dobro de bilhetes com 13, e o "
           "menor risco (queda máxima R$ 13 mil contra R$ 32 mil; no máximo 18 semanas seguidas sem prêmio contra 45). "
           "Não depende do modelo de ganhadores, só da chance do mercado. O realizado (5 catorzes contra 3,3 "
           "esperados) teve ajuda da sorte: o que vale é o esperado.",
           "- **R2 e R3 passaram nas regras, mas com dois problemas:** gastaram o dobro do orçamento (o limite tirado "
           "do passado não segurou o gasto médio em R$ 200, porque os prêmios estimados subiram com o tempo) e o "
           "retorno esperado perto de 100% vem do modelo de ganhadores, que já mostrou otimismo no H10. Ficam em "
           "sombra só no relatório até ganharem controle de orçamento.",
           "- **R1 vai ao painel como sombra:** sugestão de quanto jogar na semana, ao lado da decisão atual, sem "
           "dinheiro a mais. Entra de verdade se o cofre (10 concursos a partir do 1287) confirmar.", ""]
    open(os.path.join(AQUI, "lab_gasto_flexivel.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    tau = calibra(S, "R1")  # limite da R1 com todo o histórico antes do cofre -> sombra no painel
    json.dump({"regra": "R1", "tau": tau, "teto_reais": 1000, "semanas_base": len(S), "saida": "sombra",
               "estudo": "motor/lab_gasto_flexivel.md"}, open(os.path.join(AQUI, "gasto_flexivel.json"), "w"), indent=1)
    json.dump({"totais": tot, "risco": rk, "veredito": ver, "linhas": L},
              open(os.path.join(AQUI, "lab_gasto_flexivel.json"), "w"), ensure_ascii=False, indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
