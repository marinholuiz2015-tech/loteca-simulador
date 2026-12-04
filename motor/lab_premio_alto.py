"""
H6 — o modelo de ganhadores nas semanas de prêmio alto (pré-registro: motor/pre_registro.md, H6).

Loteca (mesma base e montagem da Fase 2, valor moderado R$ 2.592, concursos 1000+):
  H6a  semanas com retorno esperado ≥ 100%: esperado do 14 e do 13, 14 esperados, valor-p do realizado
  H6b  parte do 13 (com poder): recebido × esperado, todas as semanas e quartil de prêmio mais alto
  H6c  resíduo dos ganhadores do 14 e do 13 por quartil de prêmio estimado
Base sueca:
  H6d  rodadas com prêmio acumulado (rodada anterior sem ganhador do 13) × outras
Saída: motor/lab_premio_alto.md e motor/lab_premio_alto.json
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada3 as c3  # noqa: E402
import lab_externas as h4  # noqa: E402
import lab_rateio as h3  # noqa: E402
import lab_rateio_h3d as h3d  # noqa: E402
import lab_regra as lr  # noqa: E402

N_SIM = 2000
K = 1296
POTV = np.array(h3.POTV)
rng = np.random.default_rng(20261204)


def brl(v):
    return f"R$ {v:,.0f}".replace(",", ".")


# ---------------------------------------------------------------- Loteca
def loteca():
    conc, _ = lr.carregar()
    enq = [x for x in conc if x["enquete"]]
    teste = [x for x in conc if x["c"] >= lr.INICIO]
    out = []
    for n, x in enumerate(teste):
        if n % 20 == 0:
            T = [l for y in enq if y["c"] < x["c"] for l in h3d.linhas_m3(y)]
            coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
            fr = [y["R"]["pool_13"] / y["R"]["arrecadacao"] for y in conc if y["c"] < x["c"] and y["R"]["pool_13"] > 0]
            s13 = float(np.median(fr))
        LP, LQ = h3.universo(x["P"]), h3.universo(x["Q"])
        la, lpool = math.log(x["apostas_prev"]), math.log(x["pool_prev"])
        z14 = h3d.prever_m3(coef, la, LQ, LP, lpool)
        W14 = np.maximum(np.exp(z14) - 0.5, 0.0)
        pr = np.exp(LP)
        R = x["R"]
        ri = int(sum(x["r"][i] * POTV[i] for i in range(14)))
        viz_r = lr.vizinhos(np.array([ri]), lr.digitos(np.array([ri])))[0]
        cum = np.cumsum(x["P"], 1)
        dig = (rng.random((N_SIM, 14))[:, :, None] > cum[None, :, :]).sum(2).clip(0, 2)
        idx = (dig * POTV).sum(1)
        vz = lr.vizinhos(idx, dig)

        def z13(lq13, lp13):
            return (coef[0] + coef[1] + coef[2] * la + coef[3] * lq13 + coef[4] * lp13 + coef[5] * lq13 ** 2
                    + coef[6] * lpool + coef[7] * lpool * lq13 + coef[8] * lq13)
        W13 = np.maximum(np.exp(z13(np.log(np.exp(LQ[vz]).sum(1)), np.log(np.exp(LP[vz]).sum(1)))) - 0.5, 0.0)
        pool13 = s13 * x["arrec_prev"]
        base = np.argpartition(-LP, K)[:K]
        S, piso = base, 0.8 * pr[base].sum()
        for bt in lr.BETAS[1:]:
            s = np.argpartition(-(LP - bt * np.log(W14 + 1.0)), K)[:K]
            if pr[s].sum() < piso:
                break
            S = s
        mask = np.zeros(len(LP), bool)
        mask[S] = True
        s14 = (mask[idx] * c3.liquido(x["pool_prev"] / (W14[idx] + 1.0))).astype(np.float32)
        s13v = (mask[vz].sum(1) * c3.liquido(pool13 / (W13 + 1.0))).astype(np.float32)
        p14r = float(c3.liquido(R["pool_14"] / (R["ganhadores_14"] + 1)))
        p13r = float(c3.liquido(R["pool_13"] / (R["ganhadores_13"] + 1))) if R["pool_13"] > 0 else 0.0
        item = {"c": x["c"], "pool": x["pool_prev"], "enquete": x["enquete"], "s14": s14, "s13": s13v,
                "r14": float(mask[ri]) * p14r, "r13": float(mask[viz_r].sum()) * p13r, "p14": float(pr[S].sum()),
                "ev": float((s14 + s13v).mean()) / 2592, "fez14": bool(mask[ri])}
        if x["enquete"]:
            lq13r = math.log(float(np.exp(LQ[viz_r]).sum()))
            lp13r = math.log(float(np.exp(LP[viz_r]).sum()))
            item["res14"] = math.log(R["ganhadores_14"] + 0.5) - float(z14[ri])
            item["res13"] = math.log(R["ganhadores_13"] + 0.5) - float(z13(lq13r, lp13r))
        out.append(item)
        if n % 20 == 0:
            print(f"  loteca {n + 1}/{len(teste)}", flush=True)
    return out


def distribuicao(itens, campo, n=20000):
    """soma, pelo modelo, de sorteios independentes por semana (para o percentil do realizado)."""
    tot = np.zeros(n)
    for it in itens:
        v = it[campo] if isinstance(campo, str) else it["s14"] + it["s13"]
        tot += v[rng.integers(0, len(v), n)]
    return tot


# ---------------------------------------------------------------- Suécia
def suecia():
    rod = h4.carregar()
    ult13 = {}
    acumulou = []
    for x in rod:
        acumulou.append(ult13.get(x["produto"]) == 0)
        ult13[x["produto"]] = x["faixas"]["13"][0]
    out = []
    for b in range(h4.INICIO, len(rod), h4.BLOCO):
        T = [l for x in rod[:b] for l in h4.linhas_treino(x)]
        coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
        for k, x in enumerate(rod[b:b + h4.BLOCO]):
            LP, LQ = h4.universo(x["P"]), h4.universo(x["Q"])
            pr = 1.0 if x["produto"] == "stryktipset" else 0.0
            la = math.log(x["vendas"] / x["preco"])
            Wz = h4.prever(coef, la, LQ, LP, pr)
            ri = h4.indice(x["r"])
            p = np.exp(LP)
            chance = np.argpartition(-LP, h4.K)[:h4.K]
            inter, alvo = chance, h4.PISO * p[chance].sum()
            for bt in h4.BETAS:
                s = np.argpartition(-(LP - bt * np.log(np.exp(Wz) + 0.5)), h4.K)[:h4.K]
                if p[s].sum() >= alvo:
                    inter = s
                else:
                    break
            out.append({"acum": acumulou[b + k], "res13": math.log(x["faixas"]["13"][0] + 0.5) - float(Wz[ri]),
                        "p13": float(p[inter].sum()), "fez13": int(ri in set(inter.tolist())),
                        "vendas": x["vendas"], "prod": x["produto"]})
        print(f"  suécia {len(out)}", flush=True)
    return out


def media_ic(v):
    v = np.asarray(v, float)
    return v.mean(), 1.96 * v.std(ddof=1) / math.sqrt(len(v))


def main():
    L = loteca()
    S = suecia()
    md = ["# H6 — o modelo de ganhadores nas semanas de prêmio alto", "",
          f"Pré-registro: `motor/pre_registro.md` (H6). Loteca: {len(L)} concursos (1000+), valor moderado R$ 2.592, "
          f"tudo aprendido só com o passado. Base sueca: {len(S)} rodadas no tempo.", ""]

    # H6a
    sel = [it for it in L if it["ev"] >= 1.0]
    e14 = sum(float(it["s14"].mean()) for it in sel)
    e13 = sum(float(it["s13"].mean()) for it in sel)
    r14, r13 = sum(it["r14"] for it in sel), sum(it["r13"] for it in sel)
    n14e = sum(it["p14"] for it in sel)
    p_zero = float(np.prod([1 - it["p14"] for it in sel]))
    tot = distribuicao(sel, None)
    p_val = float((tot <= r14 + r13).mean())
    md += ["## H6a — as semanas que a regra escolhe (retorno esperado ≥ 100%)", "",
           f"Semanas escolhidas: {len(sel)} ({', '.join(str(it['c']) for it in sel)}).", "",
           "| Parte | Esperado pelo modelo | Recebido |", "|---|---|---|",
           f"| Prêmio do 14 | {brl(e14)} | {brl(r14)} |", f"| Prêmio do 13 | {brl(e13)} | {brl(r13)} |",
           f"| Total | {brl(e14 + e13)} | {brl(r14 + r13)} |", "",
           f"- 14 esperados nessas semanas: **{n14e:.2f}**; feitos: {sum(it['fez14'] for it in sel)}. "
           f"Chance de nenhum 14, pelo modelo: **{p_zero:.0%}**.",
           f"- {(e14 / (e14 + e13)):.0%} do valor esperado vem do 14.",
           f"- Chance, pelo modelo, de receber {brl(r14 + r13)} ou menos: **{p_val:.0%}** (valor-p).",
           f"- Faixa provável do total pelo modelo (5% a 95%): {brl(np.percentile(tot, 5))} a {brl(np.percentile(tot, 95))}; "
           f"mediana {brl(np.median(tot))}.", ""]

    # H6b
    q3 = np.quantile([it["pool"] for it in L], 0.75)
    md += ["## H6b — prêmio do 13 (acontece com frequência: dá para medir)", "",
           "| Semanas | Quantas | Esperado | Recebido | Percentil do recebido no modelo |", "|---|---|---|---|---|"]
    ok13 = True
    for nome, its in (("Todas", L), ("Quartil de prêmio mais alto", [it for it in L if it["pool"] >= q3]),
                      ("Escolhidas (≥ 100%)", sel)):
        d = distribuicao(its, "s13")
        real = sum(it["r13"] for it in its)
        pc = float((d < real).mean() + 0.5 * (d == real).mean())
        if nome.startswith("Quartil"):
            ok13 = 0.025 <= pc <= 0.975
        md.append(f"| {nome} | {len(its)} | {brl(sum(float(it['s13'].mean()) for it in its))} | {brl(real)} | {pc:.0%} |")
    md.append("")

    # H6c
    ce = [it for it in L if "res14" in it]
    ce.sort(key=lambda it: it["pool"])
    md += ["## H6c — ganhadores reais × previstos por faixa de prêmio estimado (resíduo do log, IC 95%)", "",
           "| Prêmio estimado | Concursos | Ganhadores do 14 | Ganhadores do 13 |", "|---|---|---|---|"]
    okc = True
    for i in range(4):
        parte = ce[i * len(ce) // 4:(i + 1) * len(ce) // 4]
        a, b = media_ic([it["res14"] for it in parte]), media_ic([it["res13"] for it in parte])
        okc = okc and abs(a[0]) <= a[1] and abs(b[0]) <= b[1]
        md.append(f"| {brl(parte[0]['pool'])} a {brl(parte[-1]['pool'])} | {len(parte)} | {a[0]:+.2f} ± {a[1]:.2f} | "
                  f"{b[0]:+.2f} ± {b[1]:.2f} |")
    md.append("")

    # H6d
    md += ["## H6d — base sueca: rodadas com prêmio acumulado × outras", "",
           "| Rodadas | Quantas | Resíduo dos ganhadores do 13 | 13 da intermediária: feitos (esperados) |", "|---|---|---|---|"]
    oks = True
    for nome, f in (("Prêmio acumulado", True), ("Outras", False)):
        its = [it for it in S if it["acum"] == f]
        a = media_ic([it["res13"] for it in its])
        oks = oks and abs(a[0]) <= a[1]
        md.append(f"| {nome} | {len(its)} | {a[0]:+.2f} ± {a[1]:.2f} | {sum(it['fez13'] for it in its)} "
                  f"({sum(it['p13'] for it in its):.1f}) |")
    md.append("")

    mantido = p_val >= 0.05 and ok13 and okc and oks
    md += ["## Veredito (critérios pré-registrados)", "",
           f"- H6a, o recebido cabe na sorte (valor-p ≥ 5%): {'sim' if p_val >= 0.05 else 'não'} ({p_val:.0%})",
           f"- H6b, prêmio do 13 calibrado no quartil de prêmio mais alto: {'sim' if ok13 else 'não'}",
           f"- H6c, ganhadores calibrados nas quatro faixas de prêmio: {'sim' if okc else 'não'}",
           f"- H6d, ganhadores calibrados nas rodadas suecas com prêmio acumulado: {'sim' if oks else 'não'}", "",
           ("**MODELO MANTIDO.** A diferença entre o prometido e o recebido nas semanas escolhidas cabe na sorte. A regra "
            "seletiva continua, com o aviso do painel trocado por este resultado." if mantido else
            "**MODELO NÃO MANTIDO** nas semanas de prêmio alto: segue para o M4 pré-registrado.")]
    open(os.path.join(AQUI, "lab_premio_alto.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"mantido": bool(mantido), "p_valor": p_val, "semanas": len(sel), "esperado": e14 + e13,
               "recebido": r14 + r13, "esperado_14": e14, "n14_esperados": n14e, "chance_zero_14": p_zero,
               "faixa_5": float(np.percentile(tot, 5)), "faixa_95": float(np.percentile(tot, 95)),
               "mediana": float(np.median(tot))},
              open(os.path.join(AQUI, "lab_premio_alto.json"), "w"))
    print("\n".join(md))


if __name__ == "__main__":
    main()
