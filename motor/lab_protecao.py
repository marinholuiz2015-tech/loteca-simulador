"""
H8 — proteção por motivação na montagem (pré-registro: motor/pre_registro.md, H8).

Jogo com alerta (um time sem nada em jogo e o outro não, ou time na luta contra o rebaixamento, pela tabela de antes
do jogo): se a cartela marcou SECO, vira DUPLO (favorito + empate); o DUPLO sem alerta de maior chance do favorito
vira SECO. Mesmo custo. Cartelas 6+4+4 e 4 duplos + 5 triplos, montadas como na conferência.
Saída: motor/lab_protecao.md e motor/lab_protecao.json
"""
import collections
import datetime
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import camada3 as c3  # noqa: E402
import conferencia as cf  # noqa: E402
import fd_base  # noqa: E402
import motivacao as mv  # noqa: E402

CARTELAS = {"6+4+4 (R$ 2.592)": (4, 4), "4 duplos + 5 triplos (R$ 7.776)": (4, 5)}


def estados_fd():
    """(data, casa, fora) -> alerta, com a tabela de ANTES do jogo (reta final, como em motivacao.py)."""
    idx = collections.defaultdict(list)
    for (liga, temp), js in mv.temporadas().items():
        times = sorted({g["casa"] for g in js} | {g["fora"] for g in js})
        n = len(times)
        if n < 10:
            continue
        T = mv.Tabela(liga, times, 2 * (n - 1))
        js = sorted((g for g in js if g["gc"] is not None), key=lambda g: g["d"])
        i = 0
        while i < len(js):
            dia = [g for g in js[i:] if g["d"] == js[i]["d"]]
            for g in dia:
                eh, ea = T.estado(g["casa"]), T.estado(g["fora"])
                if min(eh["restam"], ea["restam"]) <= 10:
                    tipo = None
                    if ea["morto"] and not eh["morto"]:
                        tipo = "visitante sem nada em jogo"
                    elif eh["morto"] and not ea["morto"]:
                        tipo = "mandante sem nada em jogo"
                    elif eh["luta"] or ea["luta"]:
                        tipo = "luta contra o rebaixamento"
                    idx[g["d"]].append((g["casa"], g["fora"], tipo, liga))
            for g in dia:
                T.soma(g["casa"], g["fora"], g["gc"], g["gf"], g["d"])
            i += len(dia)
    return idx


def casar(idx, d, m, v):
    melhor = None
    for dd in range(-2, 3):
        for casa, fora, tipo, liga in idx.get(d + datetime.timedelta(days=dd), []):
            s = min(fd_base.sim(m, casa), fd_base.sim(v, fora))
            if s >= 0.8 and (melhor is None or s > melhor[0]):
                melhor = (s, tipo, liga, casa, fora)
    return melhor


def proteger(P, sel, alerta):
    sel = [set(s) for s in sel]
    trocas = []
    usados = set()
    for j in sorted(alerta):
        if len(sel[j]) != 1:
            continue
        fav = int(np.argmax(P[j]))
        add = 1 if fav != 1 else (0 if P[j][0] >= P[j][2] else 2)
        cand = [k for k in range(14) if k not in alerta and k not in usados and len(sel[k]) == 2]
        if not cand:
            continue
        k = max(cand, key=lambda k: P[k][int(np.argmax(P[k]))])
        fk = int(np.argmax(P[k]))
        if fk not in sel[k]:
            continue
        removido = next(x for x in sel[k] if x != fk)
        sel[k] = {fk}
        sel[j] = {fav, add}
        usados.add(k)
        trocas.append((j, add, k, removido))
    return sel, trocas


def main():
    idx = estados_fd()
    odds = c2.odds_por_concurso()
    res, _prov = cf.resultados()
    rat = c2.rateio()
    casados = com_alerta = 0
    tipos = collections.Counter()
    trocas_unicas = {}
    porcart = {nome: {"conc": 0, "pts_o": 0, "pts_p": 0, "c13_o": 0, "c13_p": 0, "c14_o": 0, "c14_p": 0,
                      "gasto": 0.0, "pr_o": 0.0, "pr_p": 0.0, "n_rateio": 0} for nome in CARTELAS}
    for c in sorted(set(odds) & set(res)):
        if len(odds[c]) < 14:
            continue
        P = c3.P_de(odds[c])
        alerta = set()
        for j in range(14):
            o = odds[c].get(j + 1) or {}
            d = fd_base.data(str(o.get("data_jogo") or "")) or _iso(o.get("data_jogo"))
            if not d:
                continue
            m = casar(idx, d, o.get("mandante", ""), o.get("visitante", ""))
            if m:
                casados += 1
                if m[1]:
                    alerta.add(j)
                    tipos[m[1]] += 1
        com_alerta += len(alerta)
        if not alerta:
            continue
        for nome, (dd_, tt) in CARTELAS.items():
            orig = [set(s) for s in c2.cartela(P, dd_, tt)]
            prot, trocas = proteger(P, orig, alerta)
            if not trocas:
                continue
            for j, add, k, rem in trocas:
                trocas_unicas[(c, j, k)] = (res[c][j] == add, res[c][k] == rem)
            a = porcart[nome]
            a["conc"] += 1
            for lado, cart in (("o", orig), ("p", prot)):
                mx, _, _ = cf.pontos([cart], res[c])
                a["pts_" + lado] += mx
                a["c13_" + lado] += mx >= 13
                a["c14_" + lado] += mx == 14
            pr_o, pr_p = cf.premio([orig], res[c], rat.get(c)), cf.premio([prot], res[c], rat.get(c))
            if pr_o is not None:
                a["n_rateio"] += 1
                a["gasto"] += 2 ** dd_ * 3 ** tt * 2
                a["pr_o"] += pr_o
                a["pr_p"] += pr_p
    g = sum(1 for x, _ in trocas_unicas.values() if x)
    p_ = sum(1 for _, y in trocas_unicas.values() if y)
    n = g + p_
    pval = sum(math.comb(n, k) for k in range(g, n + 1)) / 2 ** n if n else 1.0
    dinheiro_ok = all(a["pr_p"] >= a["pr_o"] for a in porcart.values() if a["n_rateio"])
    aprovada = g > p_ and pval < 0.05 and dinheiro_ok
    md = ["# H8 — proteção por motivação na montagem", "",
          f"Pré-registro: `motor/pre_registro.md` (H8). Jogos da Loteca casados com o football-data: {casados}; "
          f"jogos com alerta: {com_alerta} ({', '.join(f'{k}: {v}' for k, v in tipos.most_common())}).", "",
          "## Troca a troca (cada par de jogos conta uma vez)", "",
          f"- Trocas: **{len(trocas_unicas)}**. Ganhos (o resultado foi a opção acrescentada no jogo com alerta): **{g}**. "
          f"Perdas (o resultado foi a opção retirada do outro jogo): **{p_}**.",
          f"- Teste do sinal: p = {pval:.3f} (unilateral).", "",
          "## Cartela inteira, nos concursos em que a regra muda a cartela", "",
          "| Cartela | Concursos | Pontos médios (original × protegida) | 13 ou 14 | 14 | Retorno realizado (original × protegida) |",
          "|---|---|---|---|---|---|"]
    for nome, a in porcart.items():
        if not a["conc"]:
            continue
        ro = a["pr_o"] / a["gasto"] if a["gasto"] else None
        rp = a["pr_p"] / a["gasto"] if a["gasto"] else None
        md.append(f"| {nome} | {a['conc']} | {a['pts_o'] / a['conc']:.2f} × {a['pts_p'] / a['conc']:.2f} | "
                  f"{a['c13_o']} × {a['c13_p']} | {a['c14_o']} × {a['c14_p']} | "
                  f"{'—' if ro is None else f'{ro:.0%}'} × {'—' if rp is None else f'{rp:.0%}'} |")
    ver = ("**APROVADA**: a proteção ganha mais jogos do que perde, de forma significativa, sem perder dinheiro."
           if aprovada else
           "**EM OBSERVAÇÃO**: ganha mais do que perde, mas sem prova estatística (ou perdeu dinheiro)." if g > p_ else
           "**DESCARTADA**: a proteção não ganha mais jogos do que perde.")
    md += ["", "## Veredito (critérios pré-registrados)", "", ver, ""]
    open(os.path.join(AQUI, "lab_protecao.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"aprovada": aprovada, "ganhos": g, "perdas": p_, "p": pval, "trocas": len(trocas_unicas),
               "cartelas": porcart}, open(os.path.join(AQUI, "lab_protecao.json"), "w"), ensure_ascii=False, indent=1)
    print("\n".join(md))


def _iso(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


if __name__ == "__main__":
    main()
