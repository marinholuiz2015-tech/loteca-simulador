"""
H7 — existe um tipo de semana, conhecido antes dos jogos, em que o sistema se paga?
Pré-registro: motor/pre_registro.md (H7). Reaproveita as contas do H6 (Loteca) e do H4 (Suécia).
Saída: motor/lab_tipo_semana.md e motor/lab_tipo_semana.json
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lab_externas as h4  # noqa: E402
import lab_premio_alto as h6  # noqa: E402
import lab_regra as lr  # noqa: E402

rng = np.random.default_rng(20261204)
SEG = {"S0": "todas", "S1": "prêmio alto", "S2": "público concentrado", "S3": "grade difícil",
       "S4": "prêmio alto + público concentrado", "S5": "prêmio alto + grade difícil",
       "S6": "público concentrado + grade difícil", "S7": "as três juntas"}


def entropia(P):
    P = np.clip(np.asarray(P, float), 1e-9, 1)
    return float(-(P * np.log(P)).sum())


def concentracao(Q):
    return float(np.mean(np.max(np.asarray(Q, float), 1)))


# ---------------------------------------------------------------- Loteca
def base_loteca():
    conc, _ = lr.carregar()
    por_c = {x["c"]: x for x in conc}
    itens = h6.loteca()
    out = []
    for it in itens:
        x = por_c[it["c"]]
        R = x["R"]
        pago = (R["pool_14"] if R["ganhadores_14"] > 0 else 0) + (R["pool_13"] if R["ganhadores_13"] > 0 else 0)
        out.append({"id": it["c"], "ret": (it["r14"] + it["r13"]) / 2592, "medio": pago / R["arrecadacao"],
                    "premio": x["pool_prev"] / x["arrec_prev"], "conc": concentracao(x["Q"]), "dif": entropia(x["P"]),
                    "acum": None})
    return out


# ---------------------------------------------------------------- Suécia
def base_suecia():
    rod = h4.carregar()
    ult13, acum = {}, []
    for x in rod:
        acum.append(ult13.get(x["produto"]) == 0)
        ult13[x["produto"]] = x["faixas"]["13"][0]
    out = []
    for b in range(h4.INICIO, len(rod), h4.BLOCO):
        treino = rod[:b]
        T = [l for x in treino for l in h4.linhas_treino(x)]
        coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
        fr = h4.fracoes(treino)
        for k, x in enumerate(rod[b:b + h4.BLOCO]):
            LP, LQ = h4.universo(x["P"]), h4.universo(x["Q"])
            pr = 1.0 if x["produto"] == "stryktipset" else 0.0
            W = np.exp(h4.prever(coef, math.log(x["vendas"] / x["preco"]), LQ, LP, pr))
            p = np.exp(LP)
            erros = h4.contagem([[0 if kk == x["r"][i] else 1 for kk in range(3)] for i in range(h4.N)])
            chance = np.argpartition(-LP, h4.K)[:h4.K]
            inter, alvo = chance, h4.PISO * p[chance].sum()
            for bt in h4.BETAS:
                s = np.argpartition(-(LP - bt * np.log(W + 0.5)), h4.K)[:h4.K]
                if p[s].sum() >= alvo:
                    inter = s
                else:
                    break
            e = erros[inter]
            premio = sum(h4.premio(x, fr, f, int((e == 13 - int(f)).sum())) for f in h4.FAIXAS)
            pago = sum(w * a for w, a in x["faixas"].values())
            out.append({"id": f"{x['produto']}-{x['rodada']}", "ret": premio / h4.K, "medio": pago / x["vendas"],
                        "premio": None, "acum": bool(acum[b + k]), "conc": concentracao(x["Q"]), "dif": entropia(x["P"])})
        print(f"  suécia {len(out)}", flush=True)
    return out


# ---------------------------------------------------------------- segmentos
def segmentos(rows, treino):
    """indicadores S1..S3 com cortes do terço de cima calculados só no treino."""
    corte = {k: float(np.quantile([r[k] for r in treino], 2 / 3)) for k in ("conc", "dif")}
    if treino[0]["acum"] is None:
        corte["premio"] = float(np.quantile([r["premio"] for r in treino], 2 / 3))
    out = []
    for r in rows:
        a = r["acum"] if r["acum"] is not None else r["premio"] >= corte["premio"]
        b, c = r["conc"] >= corte["conc"], r["dif"] >= corte["dif"]
        out.append({"S0": True, "S1": a, "S2": b, "S3": c, "S4": a and b, "S5": a and c, "S6": b and c, "S7": a and b and c})
    return out, corte


def boot_dif(seg, todas, n=5000):
    seg, todas = np.asarray(seg), np.asarray(todas)
    d = [rng.choice(seg, len(seg)).mean() - rng.choice(todas, len(todas)).mean() for _ in range(n)]
    return float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def boot_media(v, n=5000):
    v = np.asarray(v)
    m = [rng.choice(v, len(v)).mean() for _ in range(n)]
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def analisar(nome, rows):
    n_tr = int(0.6 * len(rows))
    tr, te = rows[:n_tr], rows[n_tr:]
    flags, _ = segmentos(rows, tr)
    ftr, fte = flags[:n_tr], flags[n_tr:]
    tab = {}
    for s in SEG:
        itr = [r for r, f in zip(tr, ftr) if f[s]]
        ite = [r for r, f in zip(te, fte) if f[s]]
        tab[s] = {"n_tr": len(itr), "ret_tr": float(np.mean([r["ret"] for r in itr])) if itr else None,
                  "n_te": len(ite), "ret_te": float(np.mean([r["ret"] for r in ite])) if ite else None,
                  "medio_te": float(np.mean([r["medio"] for r in ite])) if ite else None, "rows_te": ite}
    cand = [s for s in SEG if s != "S0" and tab[s]["n_tr"] >= 15]
    esc = max(cand, key=lambda s: tab[s]["ret_tr"]) if cand else "S0"
    t = tab[esc]
    ret_all = [r["ret"] for r in te]
    if t["n_te"] >= 2:
        lo, hi = boot_dif([r["ret"] for r in t["rows_te"]], ret_all)
        mlo, mhi = boot_media([r["ret"] for r in t["rows_te"]])
    else:
        lo = hi = mlo = mhi = float("nan")
    return {"nome": nome, "n": len(rows), "n_tr": len(tr), "n_te": len(te), "tab": tab, "escolhido": esc,
            "ret_te": t["ret_te"], "dif_ic": (lo, hi), "ret_ic": (mlo, mhi), "ret_all_te": float(np.mean(ret_all)),
            "medio_all_te": float(np.mean([r["medio"] for r in te]))}


def pct(v):
    return "—" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.0%}"


def pp(v):
    return f"{v * 100:+.0f} pts".replace("+-", "−")


def main():
    L = base_loteca()
    S = base_suecia()
    A = [analisar("Loteca (valor moderado R$ 2.592)", L), analisar("Suécia (intermediária, 1.296 linhas)", S)]
    md = ["# H7 — existe um tipo de semana em que o sistema se paga?", "",
          "Pré-registro: `motor/pre_registro.md` (H7). Retorno = prêmio recebido ÷ custo (100% = empata). "
          "Apostador médio = o que o prêmio pagou ÷ arrecadação. Treino = 60% iniciais, teste = 40% finais.", ""]
    for a in A:
        md += [f"## {a['nome']} — {a['n']} rodadas ({a['n_tr']} treino, {a['n_te']} teste)", "",
               "| Segmento | Rodadas no treino | Retorno no treino | Rodadas no teste | Retorno no teste | Apostador médio no teste | Multiplicador |",
               "|---|---|---|---|---|---|---|"]
        for s, d in a["tab"].items():
            mult = (d["ret_te"] / d["medio_te"]) if d["ret_te"] is not None and d["medio_te"] else None
            md.append(f"| {s} {SEG[s]}{' ← escolhido no treino' if s == a['escolhido'] else ''} | {d['n_tr']} | {pct(d['ret_tr'])} | "
                      f"{d['n_te']} | {pct(d['ret_te'])} | {pct(d['medio_te'])} | {'—' if mult is None else f'{mult:.1f}×'} |")
        lo, hi = a["dif_ic"]
        md += ["", f"Segmento escolhido no treino: **{a['escolhido']} ({SEG[a['escolhido']]})**. No teste: retorno "
               f"**{pct(a['ret_te'])}** (IC 95% {pct(a['ret_ic'][0])} a {pct(a['ret_ic'][1])}), contra {pct(a['ret_all_te'])} "
               f"de todas as rodadas; diferença IC 95% {pp(lo)} a {pp(hi)}.", ""]
    paga = all(a["ret_te"] is not None and a["ret_te"] >= 1.0 for a in A)
    melhor = any(not math.isnan(a["dif_ic"][0]) and a["dif_ic"][0] > 0 for a in A)
    if paga and melhor:
        ver = "**CAMINHO ENCONTRADO**: o tipo de semana escolhido se pagou no teste nas duas bases e é melhor que a média."
    elif melhor:
        ver = "**MELHORA SEM FECHAR**: há um tipo de semana melhor que a média, mas ele ainda não devolve 100%."
    else:
        ver = "**SEM CAMINHO** neste teste: nenhum tipo de semana se destacou de forma comprovada fora da amostra."
    md += ["## Veredito (critérios pré-registrados)", "", ver, ""]
    open(os.path.join(AQUI, "lab_tipo_semana.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"veredito": "caminho" if paga and melhor else ("melhora" if melhor else "sem_caminho"),
               "bases": [{k: v for k, v in a.items() if k != "tab"} | {"tab": {s: {kk: vv for kk, vv in d.items() if kk != "rows_te"}
                                                                          for s, d in a["tab"].items()}} for a in A]},
              open(os.path.join(AQUI, "lab_tipo_semana.json"), "w"), ensure_ascii=False, indent=1)
    print("\n".join(md))


if __name__ == "__main__":
    main()
