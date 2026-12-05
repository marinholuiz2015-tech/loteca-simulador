"""
H22 — fechamento mínimo e garantia de 13 com viés para o 14 (pré-registro: motor/pre_registro.md, H22).

Partes B e C: em cada semana do H21, o cartão de maior chance cujo fechamento mínimo cabe em R$ 1.000, com o viés
para o 14 (troca de símbolos por jogo), contra o desdobre de 13+ com o mesmo número de combinações.
Usa motor/fechamentos_cache.json (gerado por fechamento_minimo.cobertura). Saída: motor/lab_fechamento_minimo.md/.json
"""
import itertools
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lab_desdobres as h15  # noqa: E402
import lab_rateio as h3  # noqa: E402
import lab_regra_luiz as h21  # noqa: E402

TETO = 1000
CACHE = {tuple(map(int, k.split(","))): np.array(v, dtype=int)
         for k, v in json.load(open(os.path.join(AQUI, "fechamentos_cache.json"))).items()}


def melhor_cartao(P, d, t):
    """quais jogos recebem duplo e triplo (DP), maximizando a chance do cartão."""
    srt = np.argsort(-P, 1)
    cov = np.stack([P[np.arange(14), srt[:, 0]], P[np.arange(14), srt[:, 0]] + P[np.arange(14), srt[:, 1]],
                    np.ones(14)], 1)
    dp = {(0, 0): (0.0, ())}
    for i in range(14):
        nv = {}
        for (j, k), (v, cam) in dp.items():
            for tipo, (dj, dk) in enumerate(((0, 0), (1, 0), (0, 1))):
                if j + dj > d or k + dk > t:
                    continue
                w = v + math.log(cov[i, tipo])
                ch = (j + dj, k + dk)
                if ch not in nv or w > nv[ch][0]:
                    nv[ch] = (w, cam + (tipo,))
        dp = nv
    v, tipo = dp[(d, t)]
    return math.exp(v), list(tipo), srt


def montar(P, tipo, srt, palavras, vies=True):
    dup = [i for i in range(14) if tipo[i] == 1]
    tri = [i for i in range(14) if tipo[i] == 2]
    jogos = dup + tri
    opcoes = [list(srt[i, :2]) for i in dup] + [list(srt[i, :3]) for i in tri]
    perms = [list(itertools.permutations(o)) for o in opcoes]
    esc = [0] * len(jogos)

    def combos(esc_):
        D = np.tile(srt[:, 0], (len(palavras), 1))
        for c, g in enumerate(jogos):
            D[:, g] = np.array(perms[c][esc_[c]])[palavras[:, c]]
        return D

    def p14(D):
        return float(np.exp(np.log(P[np.arange(14), D]).sum(1)).sum())

    if vies:
        for _ in range(3):
            for c in range(len(jogos)):
                melhor = max(range(len(perms[c])), key=lambda k: p14(combos(esc[:c] + [k] + esc[c + 1:])))
                esc[c] = melhor
    return combos(esc)


def main():
    lib = {x["c"]: x["lib"] for x in json.load(open(os.path.join(AQUI, "lab_regra_luiz.json")))["linhas"]}
    X = [x for x in h15.carregar() if x["c"] in lib]
    L = []
    for x in X:
        P = x["P"]
        opc = []
        for (d, t), pal in CACHE.items():
            if 2 * len(pal) <= TETO:
                pb, tipo, srt = melhor_cartao(P, d, t)
                opc.append((pb, d, t, tipo, srt, pal))
        pb, d, t, tipo, srt, pal = max(opc, key=lambda o: o[0])
        LP = h3.universo(P)
        Dv = montar(P, tipo, srt, pal, vies=True)
        D0 = montar(P, tipo, srt, pal, vies=False)
        K = len(pal)
        cand = np.argpartition(-LP, h21.CAND)[:h21.CAND]
        cand = cand[np.argsort(-LP[cand])]
        Dc = (cand[:, None] // h15.POTV[None, :]) % 3
        V = h15.vizinhanca(Dc)
        g = h15.d2_guloso(cand, V, LP, K)
        item = {"c": x["c"], "lib": lib[x["c"]], "d": d, "t": t, "K": K, "chance_cartao": pb,
                "F": h15.avaliar_conj(h15.indice(Dv), Dv, x, LP),
                "F0": h15.avaliar_conj(h15.indice(D0), D0, x, LP),
                "D2": h15.avaliar_conj(cand[g], Dc[g], x, LP)}
        L.append(item)
        print(x["c"], f"{d}D+{t}T", K, round(item["F"]["e_sem"], 3), round(item["D2"]["e_sem"], 3),
              round(item["F"]["e14"], 4), round(item["D2"]["e14"], 4), flush=True)
    relatorio(L)


def forca(v):
    v = np.asarray(v, float)
    return float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v)))) if len(v) > 2 and v.std() > 0 else 0.0


def relatorio(L):
    def bloco(G, nome):
        e13F, e13D = np.mean([x["F"]["e_sem"] for x in G]), np.mean([x["D2"]["e_sem"] for x in G])
        e14F, e14D = np.mean([x["F"]["e14"] for x in G]), np.mean([x["D2"]["e14"] for x in G])
        e14F0 = np.mean([x["F0"]["e14"] for x in G])
        f13 = forca([x["F"]["e_sem"] - x["D2"]["e_sem"] for x in G])
        f14 = forca([x["F"]["e14"] - x["D2"]["e14"] for x in G])
        fsF, fsD = sum(x["F"]["f_sem"] for x in G), sum(x["D2"]["f_sem"] for x in G)
        f14F, f14D = sum(x["F"]["f14"] for x in G), sum(x["D2"]["f14"] for x in G)
        dF = sum(x["F"]["din"] or 0 for x in G)
        dD = sum(x["D2"]["din"] or 0 for x in G)
        gasto = sum(2 * x["K"] for x in G)
        linha = (f"| {nome} | {len(G)} | {e13F:.1%} × {e13D:.1%} (força {f13:+.1f}) | {e14F:.2%} × {e14D:.2%} "
                 f"(força {f14:+.1f}) | {e14F0:.2%} → {e14F:.2%} | {fsF} × {fsD} | {f14F} × {f14D} | "
                 f"{dF / gasto:.0%} × {dD / gasto:.0%} |")
        return linha, (e13F, e13D, f13, e14F, e14D, f14)

    l1, r = bloco(L, "Todas")
    l2, _ = bloco([x for x in L if x["lib"]], "Liberadas pelo termômetro")
    e13F, e13D, f13, e14F, e14D, f14 = r
    ok = f13 >= 2 or (f14 >= 2 and e13F >= 0.9 * e13D)
    saida = "SOMBRA" if ok else "DESCARTA (fica como ferramenta de garantia no painel, não como recomendação)"
    formatos = {}
    for x in L:
        formatos[f"{x['d']}D+{x['t']}T"] = formatos.get(f"{x['d']}D+{x['t']}T", 0) + 1
    gerador = json.load(open(os.path.join(AQUI, "lab_fechamento_gerador.json")))
    out = ["# H22 — fechamento mínimo e garantia de 13 com viés para o 14", "",
           "Pré-registro: `motor/pre_registro.md` (H22). Cofre (1287+) fora.", "",
           "## A. Gerador de fechamento (garantia de 13 se o resultado cair dentro do cartão)", "",
           "| Base | Combinações (guloso antigo) | Novo gerador | Mínimo teórico | Melhor conhecido / tabela |",
           "|---|---|---|---|---|"]
    for nome, v in gerador.items():
        out.append(f"| {nome} | {v['guloso']} | **{v['novo']}** (R$ {2 * v['novo']:,}) | {v['limite']} | {v.get('ref', '—')} |")
    out += ["", "## B e C. Fechamento com viés para o 14 × desdobre de 13+ (mesmo número de combinações)", "",
            f"{len(L)} semanas. Cartão escolhido por semana: o de maior chance cujo fechamento cabe em R$ {TETO}.", "",
            "| Semanas | Quantas | Chance de 13+: fechamento × desdobre | Chance de 14: fechamento × desdobre | "
            "Viés para o 14 (antes → depois) | Semanas com prêmio feitas | 14 feitos | Retorno realizado |",
            "|---|---|---|---|---|---|---|---|", l1, l2, "",
            "Formatos escolhidos: " + ", ".join(f"{k}: {v}" for k, v in sorted(formatos.items(), key=lambda z: -z[1])),
            "", f"## Saída: **{saida}**"]
    with open(os.path.join(AQUI, "lab_fechamento_minimo.md"), "w") as f:
        f.write("\n".join(out) + "\n")
    with open(os.path.join(AQUI, "lab_fechamento_minimo.json"), "w") as f:
        json.dump({"saida": saida, "linhas": L}, f, ensure_ascii=False, default=bool)
    print("\n".join(out))


if __name__ == "__main__":
    main()
