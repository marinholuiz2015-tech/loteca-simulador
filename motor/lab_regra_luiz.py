"""
H21 — Regra do Luiz (pré-registro: motor/pre_registro.md, "Pré-registro H21").

Termômetro: chance de o resultado cair inteiro no melhor cartão (secos/duplos/triplos) com até 7.776 combinações.
Semana liberada: termômetro >= percentil 90 das semanas anteriores (40+). Valor: R$ 1.000 (>= p95) ou R$ 500.
Desdobre: máxima chance de 13+ (guloso entre as 20.000 mais prováveis). Comparação: mais prováveis.
Seleção medida com D2 a R$ 500 em todas as semanas. Cofre (1287+) fora.
Saída: motor/lab_regra_luiz.md e .json
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import lab_desdobres as h15  # noqa: E402
import lab_rateio as h3  # noqa: E402

MAX_COMB, MIN_HIST, CAND = 7776, 40, 20000
P_LIB, P_ALTO, P_REL = 0.90, 0.95, 0.80
BANCA0, PISO, REINV = 1000.0, 200, 0.5


def termometro(P):
    """maior chance de o resultado cair num cartão com até MAX_COMB combinações (DP por jogo)."""
    srt = -np.sort(-P, 1)
    cov = np.stack([srt[:, 0], srt[:, :2].sum(1), np.ones(len(P))], 1)
    melhor = 0.0
    for d in range(15):
        for t in range(15 - d):
            if 2 ** d * 3 ** t > MAX_COMB:
                continue
            # dp[j][k] = melhor log-cobertura usando j duplos e k triplos
            dp = np.full((d + 1, t + 1), -np.inf)
            dp[0, 0] = 0.0
            for i in range(14):
                nv = np.full_like(dp, -np.inf)
                for j in range(d + 1):
                    for k in range(t + 1):
                        if dp[j, k] == -np.inf:
                            continue
                        nv[j, k] = max(nv[j, k], dp[j, k] + math.log(cov[i, 0]))
                        if j < d:
                            nv[j + 1, k] = max(nv[j + 1, k], dp[j, k] + math.log(cov[i, 1]))
                        if k < t:
                            nv[j, k + 1] = max(nv[j, k + 1], dp[j, k] + math.log(cov[i, 2]))
                dp = nv
            melhor = max(melhor, math.exp(dp[d, t]))
    return melhor


def jogar(x, LPfull, cand, Dc, V, valor):
    K = valor // c2.PRECO
    d2 = h15.d2_guloso(cand, V, LPfull, K)
    d1 = np.arange(K)
    return (h15.avaliar_conj(cand[d2], Dc[d2], x, LPfull),
            h15.avaliar_conj(cand[d1], Dc[d1], x, LPfull))


def main():
    X = h15.carregar()
    hist, linhas = [], []
    for x in X:
        T = termometro(x["P"])
        if len(hist) >= MIN_HIST:
            p90, p95, p80 = (float(np.quantile(hist, q)) for q in (P_LIB, P_ALTO, P_REL))
            LPfull = h3.universo(x["P"])
            cand = np.argpartition(-LPfull, CAND)[:CAND]
            cand = cand[np.argsort(-LPfull[cand])]
            Dc = (cand[:, None] // h15.POTV[None, :]) % 3
            V = h15.vizinhanca(Dc)
            lib = T >= p90
            item = {"c": x["c"], "T": T, "lib": bool(lib), "lib80": bool(T >= p80), "alto": bool(T >= p95)}
            item["D2_500"], item["D1_500"] = jogar(x, LPfull, cand, Dc, V, 500)
            if lib:
                item["D2_1000"], item["D1_1000"] = jogar(x, LPfull, cand, Dc, V, 1000)
                item["D2_200"], _ = jogar(x, LPfull, cand, Dc, V, 200)
            linhas.append(item)
            print(x["c"], round(T, 4), "LIBERADA" if lib else "", item["D2_500"]["f_sem"], flush=True)
        hist.append(T)
    relatorio(linhas)


def prop_teste(a, n1, b, n2):
    p1, p2 = a / n1, b / n2
    p = (a + b) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else float("nan")
    return p1, p2, (p1 - p2) / se if se else 0.0


def banca(L):
    b, bolso, pico, queda, jog, parou = BANCA0, 0.0, BANCA0, 0.0, 0, None
    for x in L:
        if not x["lib"] or x["D2_500"]["din"] is None:
            continue
        valor = 1000 if x["alto"] else 500
        while valor > b and valor > PISO:
            valor = 500 if valor == 1000 else PISO
        if b < valor:
            parou = x["c"]
            break
        r = x[f"D2_{valor}"]
        b += -valor + REINV * r["din"]
        bolso += (1 - REINV) * r["din"]
        jog += 1
        pico = max(pico, b)
        queda = max(queda, pico - b)
    return {"banca_final": b, "bolso": bolso, "semanas_jogadas": jog, "maior_queda": queda, "parou_no": parou}


def relatorio(L):
    lib = [x for x in L if x["lib"]]
    nao = [x for x in L if not x["lib"]]
    a, b = sum(x["D2_500"]["f_sem"] for x in lib), sum(x["D2_500"]["f_sem"] for x in nao)
    p1, p2, z = prop_teste(a, len(lib), b, len(nao))
    esp = sum(x["D2_500"]["e_sem"] for x in lib)
    cal = a / esp if esp else 0
    lib80 = [x for x in L if x["lib80"]]
    a80 = sum(x["D2_500"]["f_sem"] for x in lib80)
    c1 = p2 > 0 and p1 / p2 >= 1.5 and z >= 2
    c2_ = cal >= 0.7
    saida = "SOMBRA" if c1 and c2_ else "DESCARTA"

    def dinheiro(chave_valor):
        Lr = [x for x in lib if x["D2_500"]["din"] is not None]
        gasto = rec = rec1 = 0.0
        premios = []
        for x in Lr:
            v = chave_valor(x)
            gasto += v
            rec += x[f"D2_{v}"]["din"]
            rec1 += x[f"D1_{v}"]["din"] if f"D1_{v}" in x else 0
            premios.append(x[f"D2_{v}"]["din"])
        mx = max(premios) if premios else 0
        return len(Lr), gasto, rec, rec1, mx, sum(1 for p in premios if p > 0)

    out = ["# H21 — Regra do Luiz: cartão perfeito como termômetro + desdobre de 13+ nas semanas de chance", "",
           f"Pré-registro: `motor/pre_registro.md` (H21). {len(L)} semanas testadas no tempo (cofre 1287+ fora).", "",
           "## 1. A seleção funciona? (mesmo desdobre de 13+ a R$ 500 em todas as semanas)", "",
           "| | Semanas | Com prêmio (feitas) | Taxa | Com prêmio (esperadas) |", "|---|---|---|---|---|",
           f"| Liberadas (termômetro ≥ p90) | {len(lib)} | {a} | {p1:.1%} | {esp:.1f} |",
           f"| Não liberadas | {len(nao)} | {b} | {p2:.1%} | {sum(x['D2_500']['e_sem'] for x in nao):.1f} |",
           f"| Liberadas pelo p80 (só relatório) | {len(lib80)} | {a80} | {a80 / max(1, len(lib80)):.1%} | — |", "",
           f"- Razão das taxas: **{(p1 / p2 if p2 else float('inf')):.2f}×** (régua 1,5×); força **{z:+.2f}** (régua 2).",
           f"- Feitas ÷ esperadas nas liberadas: **{cal:.2f}** (régua 0,7).", "",
           f"## Saída: **{saida}**", "",
           "## 2. Dinheiro nas semanas liberadas (relatório, não decide)", "",
           "| Regra de valor | Semanas | Gasto | Recebido (13+) | Retorno | Sem o maior prêmio | Semanas com prêmio | Mais prováveis, mesmo valor |",
           "|---|---|---|---|---|---|---|---|"]
    for nome, f in (("Dinâmico (R$ 1.000 no p95, R$ 500 no p90)", lambda x: 1000 if x["alto"] else 500),
                    ("Sempre R$ 500", lambda x: 500), ("Sempre R$ 1.000", lambda x: 1000)):
        n, g, r, r1, mx, np_ = dinheiro(f)
        out.append(f"| {nome} | {n} | R$ {g:,.0f} | R$ {r:,.0f} | {r / g:.0%} | {(r - mx) / g:.0%} | {np_} | {r1 / g:.0%} |")
    bk = banca(L)
    out += ["", "## 3. Banca do Luiz (R$ 1.000, piso R$ 200, 50% dos prêmios volta), na ordem real", "",
            f"- Semanas jogadas: {bk['semanas_jogadas']}; banca final: R$ {bk['banca_final']:,.0f}; "
            f"bolso: R$ {bk['bolso']:,.0f}; maior queda: R$ {bk['maior_queda']:,.0f}; "
            f"parou no concurso: {bk['parou_no'] or 'não parou'}.", "",
            "## Semanas liberadas", "", "| Concurso | Termômetro | Valor | 13+ chance | Feitos 14 / 13 | Prêmio |",
            "|---|---|---|---|---|---|"]
    for x in lib:
        v = 1000 if x["alto"] else 500
        r = x[f"D2_{v}"]
        out.append(f"| {x['c']} | {x['T']:.2%} | R$ {v} | {r['e_sem']:.1%} | {r['f14']} / {r['f13']} | "
                   f"{'—' if r['din'] is None else f'R$ {r[chr(100) + chr(105) + chr(110)]:,.0f}'} |")
    with open(os.path.join(AQUI, "lab_regra_luiz.md"), "w") as f:
        f.write("\n".join(out) + "\n")
    with open(os.path.join(AQUI, "lab_regra_luiz.json"), "w") as f:
        json.dump({"saida": saida, "razao": p1 / p2 if p2 else None, "forca": z, "calibracao": cal,
                   "banca": bk, "linhas": L}, f, ensure_ascii=False)
    print("\n".join(out[:20]))


if __name__ == "__main__":
    main()
