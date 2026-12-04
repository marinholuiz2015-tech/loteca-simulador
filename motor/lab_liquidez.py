"""
H1 — Eficiência por liquidez (pré-registro: motor/pre_registro.md).

A odd de quinta é igualmente calibrada em todas as ligas da Loteca? Em ligas de pouco volume de apostas
(Série B/C, estaduais, copas) o mercado pode errar mais: viés favorito-azarão ou empate mal precificado.

1. Descritivo por grupo: favorito e empate, prometido × acontecido, com Benjamini-Hochberg (FDR 10%).
2. Teste no tempo (o que decide): recalibração por grupo p'_k ∝ p_k^γ · e^{δ·[k=X]}, com encolhimento para o
   global, aprendida só com concursos anteriores (blocos de 20, a partir do 995). Ganho de log-loss sobre o
   motor, erro agrupado por concurso. Sucesso: força > 2 e acerto do favorito não pior.
Saída: motor/lab_liquidez.md
"""
import csv
import math
import os
import sys
from collections import defaultdict

import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402

DADOS = os.path.join(RAIZ, "coleta", "dados")
GRUPO = {"268": "Série A (Brasil)", "bra.1": "Série A (Brasil)", "8814": "Série B (Brasil)", "bra.2": "Série B (Brasil)",
         "8971": "Série C (Brasil)", "bra.3": "Série C (Brasil)", "9067": "Copa do Brasil", "bra.copa_do_brazil": "Copa do Brasil",
         "45": "Continentais", "299": "Continentais", "conmebol.libertadores": "Continentais",
         "conmebol.sudamericana": "Continentais", "55": "Europa", "87": "Europa", "47": "Europa", "53": "Europa",
         "54": "Europa", "42": "Europa", "ita.1": "Europa", "esp.1": "Europa", "eng.1": "Europa", "fra.1": "Europa",
         "ger.1": "Europa", "uefa.champions": "Europa"}
ESTADUAIS = {"10244", "10272", "10274", "10273", "9429"}
ORDEM = ["Série A (Brasil)", "Série B (Brasil)", "Série C (Brasil)", "Copa do Brasil", "Estaduais e regionais",
         "Continentais", "Europa", "Outros / sem liga"]
LAMBDA = 30.0  # encolhimento: quanto o grupo precisa de dado para se afastar do global
INICIO, BLOCO = 995, 20


def grupo(lid):
    if lid in GRUPO:
        return GRUPO[lid]
    if lid in ESTADUAIS:
        return "Estaduais e regionais"
    return "Outros / sem liga"


def base():
    liga = {(r["concurso"], r["jogo"]): r.get("liga_id", "") for r in
            csv.DictReader(open(os.path.join(DADOS, "sentinela_jogos.csv"), encoding="utf-8")) if r.get("match_id")}
    out = []
    for r in csv.DictReader(open(os.path.join(DADOS, "arena_odds.csv"), encoding="utf-8")):
        if r.get("resultado") not in ("1", "X", "2"):
            continue
        try:
            p = c2.prob_mercado(r)
        except Exception:
            continue
        if not np.all(np.isfinite(p)) or min(p) <= 0:
            continue
        out.append({"c": int(r["concurso"]), "g": grupo(liga.get((r["concurso"], r["jogo"]), "")),
                    "p": np.asarray(p, float), "y": "1X2".index(r["resultado"])})
    return out


def ajusta(P, gam, dlt):
    q = P ** gam
    q[:, 1] *= math.exp(dlt)
    return q / q.sum(1, keepdims=True)


def treina(jogos):
    """γ e δ globais + desvio de cada grupo, com penalidade (encolhimento hierárquico simples)."""
    gs = ORDEM
    P = np.array([j["p"] for j in jogos])
    y = np.array([j["y"] for j in jogos])
    gi = np.array([gs.index(j["g"]) for j in jogos])

    def perda(th):
        g0, d0 = th[0], th[1]
        dg, dd = th[2:2 + len(gs)], th[2 + len(gs):]
        q = P ** (g0 + dg[gi])[:, None]
        q[:, 1] *= np.exp(d0 + dd[gi])
        q /= q.sum(1, keepdims=True)
        ll = -np.log(q[np.arange(len(y)), y]).sum()
        return ll + LAMBDA * (np.sum(dg ** 2) + np.sum(dd ** 2)) * 10

    th0 = np.zeros(2 + 2 * len(gs))
    th0[0] = 1.0
    r = minimize(perda, th0, method="L-BFGS-B")
    th = r.x
    return {g: (th[0] + th[2 + k], th[1] + th[2 + len(gs) + k]) for k, g in enumerate(gs)}


def rps(p, y):
    o = np.zeros(3)
    o[y] = 1
    return 0.5 * ((p[0] - o[0]) ** 2 + (p[0] + p[1] - o[0] - o[1]) ** 2)


def bh(pvals, q=0.10):
    """Benjamini-Hochberg: quais valores-p sobrevivem com FDR q."""
    idx = sorted(range(len(pvals)), key=lambda i: pvals[i])
    m, ok, limite = len(pvals), [False] * len(pvals), -1
    for r, i in enumerate(idx, 1):
        if pvals[i] <= q * r / m:
            limite = r
    for r, i in enumerate(idx, 1):
        ok[i] = r <= limite
    return ok


def descritivo(J):
    linhas, pv = [], []
    for g in ORDEM:
        js = [j for j in J if j["g"] == g]
        if len(js) < 30:
            continue
        pf = np.array([j["p"].max() for j in js])
        hf = np.array([j["y"] == int(np.argmax(j["p"])) for j in js], float)
        px = np.array([j["p"][1] for j in js])
        hx = np.array([j["y"] == 1 for j in js], float)
        zf = (hf.sum() - pf.sum()) / math.sqrt((pf * (1 - pf)).sum())
        zx = (hx.sum() - px.sum()) / math.sqrt((px * (1 - px)).sum())
        # viés favorito-azarão: azarão (menor chance) acontece mais que o prometido?
        pa = np.array([j["p"].min() for j in js])
        ha = np.array([j["y"] == int(np.argmin(j["p"])) for j in js], float)
        za = (ha.sum() - pa.sum()) / math.sqrt((pa * (1 - pa)).sum())
        linhas.append([g, len(js), pf.mean(), hf.mean(), zf, px.mean(), hx.mean(), zx, pa.mean(), ha.mean(), za])
        pv += [2 * norm.sf(abs(zf)), 2 * norm.sf(abs(zx)), 2 * norm.sf(abs(za))]
    ok = bh(pv)
    for k, l in enumerate(linhas):
        l += ok[3 * k:3 * k + 3]
    return linhas


def no_tempo(J):
    cs = sorted({j["c"] for j in J})
    por_c = defaultdict(list)
    for j in J:
        por_c[j["c"]].append(j)
    teste = [c for c in cs if c >= INICIO]
    ganho_c = defaultdict(float)
    det = defaultdict(lambda: {"n": 0, "ll_m": 0.0, "ll_a": 0.0, "hit_m": 0, "hit_a": 0, "rps_m": 0.0, "rps_a": 0.0,
                               "br_m": 0.0, "br_a": 0.0})
    params = None
    for b in range(0, len(teste), BLOCO):
        bloco = teste[b:b + BLOCO]
        treino = [j for c in cs if c < bloco[0] for j in por_c[c]]
        params = treina(treino)
        for c in bloco:
            for j in por_c[c]:
                gam, dlt = params[j["g"]]
                pa = ajusta(j["p"][None, :], gam, dlt)[0]
                pm = j["p"]
                y = j["y"]
                o = np.eye(3)[y]
                for d, chave in ((det[j["g"]], None), (det["TOTAL"], None)):
                    d["n"] += 1
                    d["ll_m"] -= math.log(pm[y])
                    d["ll_a"] -= math.log(pa[y])
                    d["hit_m"] += int(np.argmax(pm)) == y
                    d["hit_a"] += int(np.argmax(pa)) == y
                    d["rps_m"] += rps(pm, y)
                    d["rps_a"] += rps(pa, y)
                    d["br_m"] += ((pm - o) ** 2).sum()
                    d["br_a"] += ((pa - o) ** 2).sum()
                ganho_c[(c, j["g"])] += math.log(pa[y]) - math.log(pm[y])
    # forca: media do ganho por jogo, erro agrupado por concurso
    def forca(filtro):
        por = defaultdict(lambda: [0.0, 0])
        for (c, g), v in ganho_c.items():
            if filtro(g):
                por[c][0] += v
        n = {}
        for c in teste:
            n[c] = sum(1 for j in por_c[c] if filtro(j["g"]))
        tot_n = sum(n.values())
        if not tot_n:
            return None, None
        x = np.array([por[c][0] for c in teste if n[c]])
        w = np.array([n[c] for c in teste if n[c]])
        media = x.sum() / tot_n
        resid = x - media * w
        ep = math.sqrt((resid ** 2).sum()) / tot_n
        return media, (media / ep if ep > 0 else 0.0)
    return det, forca, params


def main():
    J = base()
    desc = descritivo(J)
    det, forca, params = no_tempo(J)
    md = ["# H1 — Eficiência por liquidez (liga)", "",
          f"Jogos: {len(J)} ({min(j['c'] for j in J)}–{max(j['c'] for j in J)}). Probabilidade de referência = a do "
          "motor (bet365 de quinta sem margem + gama 1,04). Pré-registro: `motor/pre_registro.md`.", "",
          "## 1. Descritivo por grupo (prometido × acontecido)", "",
          "z = (acontecido − prometido) / erro. ● = sobrevive ao controle de múltiplos testes (Benjamini-Hochberg, FDR 10%).", "",
          "| Grupo | Jogos | Favorito: prometido → aconteceu (z) | Empate: prometido → aconteceu (z) | Azarão: prometido → aconteceu (z) |",
          "|---|---|---|---|---|"]
    for l in desc:
        g, n, pf, hf, zf, px, hx, zx, pa, ha, za, of, ox, oa = l
        md.append(f"| {g} | {n} | {pf:.1%} → {hf:.1%} ({zf:+.1f}){' ●' if of else ''} | {px:.1%} → {hx:.1%} ({zx:+.1f})"
                  f"{' ●' if ox else ''} | {pa:.1%} → {ha:.1%} ({za:+.1f}){' ●' if oa else ''} |")
    md += ["", f"## 2. Teste no tempo (decide) — recalibração por liga aprendida só com o passado (desde o {INICIO})", "",
           "γ > 1 = o favorito vale mais do que a odd diz (azarão supervalorizado); δ > 0 = empate vale mais. "
           "Força = ganho de log-loss sobre o motor ÷ erro (agrupado por concurso). Sucesso pré-registrado: força > 2 no "
           "total e acerto do favorito não pior.", "",
           "| Grupo | Jogos testados | γ (último ajuste) | δ (último ajuste) | Log-loss motor → ajustado | Acerto motor → ajustado | RPS motor → ajustado | Força |",
           "|---|---|---|---|---|---|---|---|"]
    for g in ORDEM + ["TOTAL"]:
        d = det.get(g)
        if not d or not d["n"]:
            continue
        m, f = forca((lambda x: True) if g == "TOTAL" else (lambda x, g=g: x == g))
        gam, dlt = params.get(g, (None, None)) if g != "TOTAL" else (None, None)
        md.append(f"| {'**TOTAL**' if g == 'TOTAL' else g} | {d['n']} | {'' if gam is None else f'{gam:.3f}'} | "
                  f"{'' if dlt is None else f'{dlt:+.3f}'} | {d['ll_m'] / d['n']:.4f} → {d['ll_a'] / d['n']:.4f} | "
                  f"{d['hit_m'] / d['n']:.1%} → {d['hit_a'] / d['n']:.1%} | {d['rps_m'] / d['n']:.4f} → {d['rps_a'] / d['n']:.4f} | "
                  f"{f:+.2f} |")
    _, ft = forca(lambda x: True)
        # veredito
    t = det["TOTAL"]
    ok = ft > 2 and t["hit_a"] >= t["hit_m"]
    md += ["", "## Veredito", "",
           ("**VALE**: a recalibração por liga melhora o motor fora da amostra." if ok else
            f"**NÃO VALE** (força {ft:+.2f}; critério > 2): calibrar por liga não melhora o motor fora da amostra.")]
    open(os.path.join(AQUI, "lab_liquidez.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
