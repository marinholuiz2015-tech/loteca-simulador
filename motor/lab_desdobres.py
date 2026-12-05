"""
H15 — desdobres robustos (pré-registro: motor/pre_registro.md, "Pré-registro H15").

D1: as K mais prováveis. D2: máxima chance de pelo menos um 13+ (guloso). D3: prêmio do 13 (p·A14 + p13·A13, medianas
do passado). D4: secos + código de cobertura (raio 1) nos n jogos mais incertos (garantia de 13).
Mesmo dinheiro: R$ 200 (principal) e R$ 1.000. Cofre (1287+) fora.
Saída: motor/lab_desdobres.md e .json
"""
import heapq
import itertools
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

COFRE, CAND, MIN_PREMIOS = 1287, 20000, 20
VALORES = (200, 1000)
POTV = np.array(h3.POTV)
G = np.arange(14)
_CODIGOS = {}


def codigo_cobertura(n):
    """código ternário de comprimento n e raio 1, guloso (cada palavra cobre ela e as 2n vizinhas)."""
    if n in _CODIGOS:
        return _CODIGOS[n]
    pal = list(itertools.product(range(3), repeat=n))
    idx = {p: i for i, p in enumerate(pal)}
    viz = []
    for p in pal:
        v = {idx[p]}
        for i in range(n):
            for d in (1, 2):
                q = list(p)
                q[i] = (q[i] + d) % 3
                v.add(idx[tuple(q)])
        viz.append(v)
    falta, cod = set(range(len(pal))), []
    while falta:
        b = max(range(len(pal)), key=lambda i: len(viz[i] & falta))
        cod.append(pal[b])
        falta -= viz[b]
    _CODIGOS[n] = cod
    return cod


def carregar():
    odds, rat, res = c2.odds_por_concurso(), c2.rateio(), None
    out = []
    for c in sorted(odds):
        if c >= COFRE or len(odds[c]) != 14:
            continue
        r = [odds[c][j].get("resultado") for j in range(1, 15)]
        if any(x not in ("1", "X", "2") for x in r):
            continue
        P = np.array([np.clip(c2.prob_mercado(odds[c][j]), 1e-4, 1) for j in range(1, 15)])
        P = P / P.sum(1, keepdims=True)
        R = rat.get(c) or {}
        ok = all(R.get(k) for k in ("pool_14", "pool_13")) and R.get("ganhadores_13") is not None \
            and R.get("ganhadores_14") is not None
        out.append({"c": c, "P": P, "r": np.array(["1X2".index(x) for x in r]),
                    "pr14": float(c3.liquido(R["pool_14"] / (R["ganhadores_14"] + 1))) if ok else None,
                    "pr13": float(c3.liquido(R["pool_13"] / (R["ganhadores_13"] + 1))) if ok else None})
    return out


def indice(D):
    return (D * POTV[None, :]).sum(1)


def vizinhanca(D):
    """índices das combinações a até um erro de cada linha de D (inclui a própria): (len, 29)."""
    cols = [indice(D)]
    for i in range(14):
        for d in (1, 2):
            E = D.copy()
            E[:, i] = (E[:, i] + d) % 3
            cols.append(indice(E))
    return np.stack(cols, 1)


def prob_de(idx, LPfull):
    return np.exp(LPfull[idx])


def avaliar_conj(S_idx, D_S, x, LPfull):
    """métricas de um conjunto de combinações (índices no universo e dígitos)."""
    P = x["P"]
    p = np.exp(np.log(P[G, D_S]).sum(1))
    t = ((1 - P) / P)[G, D_S].sum(1)
    V = vizinhanca(D_S)
    cobre = np.unique(V)
    dist = (D_S != x["r"][None, :]).sum(1)
    f14, f13 = int((dist == 0).sum()), int((dist == 1).sum())
    din = None if x["pr14"] is None else f14 * x["pr14"] + f13 * x["pr13"]
    return {"e14": float(p.sum()), "e13": float((p * t).sum()), "e_sem": float(prob_de(cobre, LPfull).sum()),
            "f14": f14, "f13": f13, "f_sem": int(f14 + f13 > 0), "din": din, "k": len(S_idx)}


def d2_guloso(cand_idx, V, LPfull, K):
    pv = prob_de(V, LPfull)
    coberto = set()
    heap = [(-pv[i].sum(), i) for i in range(len(cand_idx))]
    heapq.heapify(heap)
    esc = []
    while heap and len(esc) < K:
        neg, i = heapq.heappop(heap)
        ganho = sum(pv[i][k] for k, o in enumerate(V[i]) if o not in coberto)
        if heap and ganho < -heap[0][0] - 1e-15:
            heapq.heappush(heap, (-ganho, i))
            continue
        esc.append(i)
        coberto.update(V[i].tolist())
    return np.array(esc)


def d4_garantia(x, K):
    P = x["P"]
    fav = P.argmax(1)
    ordem = np.argsort(P.max(1))  # mais incertos primeiro
    melhor = None
    for n in range(2, 9):
        cod = codigo_cobertura(n)
        if len(cod) > K:
            break
        melhor = (n, cod)
    n, cod = melhor
    jogos = ordem[:n]
    D = np.tile(fav, (len(cod), 1))
    for w, pal in enumerate(cod):
        D[w, jogos] = pal
    return D, n


def main():
    X = carregar()
    linhas = []
    for t, x in enumerate(X):
        prev = [y for y in X[:t] if y["pr14"] is not None]
        if len(prev) < MIN_PREMIOS:
            continue
        A14 = float(np.median([y["pr14"] for y in prev]))
        A13 = float(np.median([y["pr13"] for y in prev]))
        LPfull = h3.universo(x["P"])
        cand = np.argpartition(-LPfull, CAND)[:CAND]
        cand = cand[np.argsort(-LPfull[cand])]
        Dc = (cand[:, None] // POTV[None, :]) % 3
        pc = np.exp(LPfull[cand])
        tc = ((1 - x["P"]) / x["P"])[G, Dc].sum(1)
        item = {"c": x["c"], "A14": A14, "A13": A13}
        V = None
        for valor in VALORES:
            K = valor // c2.PRECO
            d1 = np.arange(K)
            d3 = np.argsort(-(pc * A14 + pc * tc * A13))[:K]
            if V is None:
                V = vizinhanca(Dc[:3000])
            d2 = d2_guloso(cand[:3000], V, LPfull, K)
            D4, n4 = d4_garantia(x, K)
            for nome, sel in (("D1", d1), ("D2", d2), ("D3", d3)):
                item[f"{nome}_{valor}"] = avaliar_conj(cand[sel], Dc[sel], x, LPfull)
            item[f"D4_{valor}"] = avaliar_conj(indice(D4), D4, x, LPfull)
            item[f"D4_{valor}"]["n"] = n4
        linhas.append(item)
        print(x["c"], {k: round(item[f"{k}_200"]["e_sem"], 3) for k in ("D1", "D2", "D3", "D4")}, flush=True)
    relatorio(linhas)


def forca(d):
    d = np.asarray(d, float)
    return float(d.mean() / (d.std(ddof=1) / math.sqrt(len(d)))) if len(d) > 2 and d.std() > 0 else 0.0


def risco(L, chave):
    seca = sm = 0
    saldo = pico = queda = 0.0
    for x in L:
        y = x[chave]
        seca = 0 if y["f_sem"] else seca + 1
        sm = max(sm, seca)
        if y["din"] is not None:
            saldo += y["din"] - y["k"] * c2.PRECO
            pico = max(pico, saldo)
            queda = max(queda, pico - saldo)
    return sm, queda


def relatorio(L):
    n = len(L)
    Lr = [x for x in L if x["D1_200"]["din"] is not None]
    nomes = {"D1": "D1 — mais prováveis (hoje)", "D2": "D2 — máxima chance de 13+",
             "D3": "D3 — prêmio do 13", "D4": "D4 — garantia de 13 (código de cobertura)"}
    md = ["# H15 — desdobres robustos", "",
          f"Pré-registro: `motor/pre_registro.md` (H15). {n} concursos testados no tempo ({len(Lr)} com rateio para o "
          "dinheiro). Mesmo dinheiro para todos. Cofre (1287+) fora.", ""]
    ver = {}
    for valor in VALORES:
        md += [f"## R$ {valor:,}".replace(",", "."), "",
               "| Desdobre | Semanas com prêmio: esperadas (feitas) | Bilhetes com 13: esperados (feitos) | "
               "14: esperados (feitos) | Retorno realizado | Maior seca | Maior queda |", "|---|---|---|---|---|---|---|"]
        for k in ("D1", "D2", "D3", "D4"):
            ch = f"{k}_{valor}"

            def s(campo, LL=L):
                return sum(x[ch][campo] for x in LL)
            gasto = sum(x[ch]["k"] * c2.PRECO for x in Lr)
            din = sum(x[ch]["din"] for x in Lr)
            sm, q = risco(L, ch)
            extra = f" (n = {L[-1][ch]['n']} jogos)" if k == "D4" else ""
            md.append(f"| {nomes[k]}{extra} | {s('e_sem'):.1f} ({s('f_sem')}) | {s('e13'):.1f} ({s('f13')}) | "
                      f"{s('e14'):.2f} ({s('f14')}) | {din / gasto:.0%} | {sm} semanas | R$ {q:,.0f} |".replace(",", "."))
        md.append("")
        if valor == 200:
            b = {c: sum(x[f"D1_200"][c] for x in L) for c in ("e_sem", "e13")}
            for k in ("D2", "D3", "D4"):
                ch = f"{k}_200"
                es, e13 = sum(x[ch]["e_sem"] for x in L), sum(x[ch]["e13"] for x in L)
                fs = sum(x[ch]["f_sem"] for x in L)
                c1 = es >= 1.2 * b["e_sem"] or e13 >= 1.3 * b["e13"]
                c2_ = fs / es >= 0.7 if es else False
                fsem = forca([x[ch]["f_sem"] - x["D1_200"]["f_sem"] for x in L])
                fdin = forca([x[ch]["din"] - x["D1_200"]["din"] for x in Lr])
                c3_ = fsem > -2 and fdin > -2
                ver[k] = {"razao_sem": es / b["e_sem"], "razao_13": e13 / b["e13"], "feitas_sobre_esp": fs / es,
                          "forca_sem": fsem, "forca_din": fdin, "ok": bool(c1 and c2_ and c3_)}
    md += ["## Veredito (R$ 200, contra D1)", ""]
    for k, v in ver.items():
        md.append(f"- **{nomes[k]}:** semanas com prêmio esperadas {v['razao_sem']:.2f}× e bilhetes com 13 "
                  f"{v['razao_13']:.2f}× os de D1 (régua 1,2× ou 1,3×); feitas ÷ esperadas {v['feitas_sobre_esp']:.2f} "
                  f"(≥ 0,7); força nas semanas com prêmio {v['forca_sem']:+.2f} e no dinheiro {v['forca_din']:+.2f} "
                  f"(> −2) → **{'SOMBRA' if v['ok'] else 'DESCARTA'}**")
    md.append("")
    open(os.path.join(AQUI, "lab_desdobres.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"veredito": ver, "linhas": L}, open(os.path.join(AQUI, "lab_desdobres.json"), "w"),
              ensure_ascii=False, indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
