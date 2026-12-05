"""
Análise da Rodada e Jogo da semana (aba Semana do painel).

No formato das análises de rodada (Vovoteca, Arena, canais): cada jogo com rótulo (seco firme, seco com risco,
duplo, triplo) e o porquê; radar de zebras; onde os sites discordam de nós; o que mudou no sábado; e o placar da
nossa cartela contra a da Arena, com o mesmo custo, nas semanas já encerradas.

Nada aqui muda a previsão: tudo vem da chance do mercado (motor) e da cartela de estrutura livre (`desdobre`),
que ganhou da Arena com o mesmo custo em 361 concursos (+0,92 ponto por concurso, força +10,9).
"""
import csv
import json
import os
import sys
from collections import defaultdict

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import desdobre as dd  # noqa: E402

DADOS = os.path.join(AQUI, "..", "coleta", "dados")
SAIDA = os.path.join(AQUI, "saida")
L = "1X2"
VALOR_BASE = 200


def marcas(sel):
    return "".join(L[k] for k in sorted(sel))


def rotulo(p, sel):
    p = np.asarray(p, float)
    f = int(np.argmax(p))
    if len(sel) == 3:
        return "Triplo", f"Jogo aberto: nenhum resultado passa de {p.max():.0%}."
    if len(sel) == 1:
        if p[f] >= 0.65:
            return "Seco firme", f"Favorito com {p[f]:.0%}."
        fora = [k for k in range(3) if k != f]
        perigo = max(fora, key=lambda k: p[k])
        return "Seco com risco", (f"Favorito com {p[f]:.0%}; o maior perigo é "
                                  f"{'o empate' if perigo == 1 else 'a vitória do azarão'} ({p[perigo]:.0%}). "
                                  "Fica seco porque a proteção rende mais em outro jogo.")
    falta = ({0, 1, 2} - set(sel)).pop()
    if 1 in sel and p[1] >= 0.27:
        motivo = f"Empate bem provável ({p[1]:.0%})."
    else:
        motivo = "Favorito pode tropeçar."
    return "Duplo", f"{motivo} Fica de fora o resultado menos provável ({L[falta]}, {p[falta]:.0%})."


def cartela(P, valor):
    out = dd.cartela_simples([np.asarray(p, float) for p in P], valor)
    if not out:
        return None
    return {"valor": out["custo"], "estrutura": out["estrutura"], "p14": out["p14"], "p13": out["p13"],
            "marcas": [marcas(s) for s in out["sel"]], "sel": [sorted(s) for s in out["sel"]]}


def sites(c):
    """palpites da semana: Arena (secos/duplos/triplos) e Vovoteca (matriz de secos)."""
    out = defaultdict(dict)
    for arq, nome, col in (("arena_palpites.csv", "Arena do AZ", "marcas"), ("vovo_matriz.csv", "Vovoteca", "seco")):
        caminho = os.path.join(DADOS, arq)
        if not os.path.exists(caminho):
            continue
        for r in csv.DictReader(open(caminho, encoding="utf-8")):
            try:
                if int(r["concurso"]) == c and r.get(col):
                    m = "".join(x for x in L if x in r[col].upper())
                    if m:
                        out[nome][int(r["jogo"])] = m
            except ValueError:
                continue
    return {k: v for k, v in out.items() if len(v) == 14}


def zebras(c, jogos, base):
    massa = c2.massa_por_concurso().get(c, {})
    cand = []
    for i, j in enumerate(jogos):
        p = np.asarray(j["p"], float)
        f = int(np.argmax(p))
        if f == 1:
            continue
        z = 2 if f == 0 else 0
        if p[z] < 0.20:
            continue
        q = massa.get(j["jogo"])
        cand.append({"jogo": j["jogo"], "mandante": j["mandante"], "visitante": j["visitante"],
                     "zebra": L[z], "chance": float(p[z]), "publico": float(q[z]) if q is not None else None,
                     "coberta": L[z] in base["marcas"][i]})
    cand.sort(key=lambda x: -x["chance"])
    for z in cand[:3]:
        if z["publico"] is None:
            z["leitura"] = "Sem enquete do público ainda."
        elif z["publico"] < z["chance"] - 0.03:
            z["leitura"] = (f"O público marca só {z['publico']:.0%}: se sair, quase ninguém terá, e o prêmio fica "
                            "menos dividido.")
        else:
            z["leitura"] = f"O público já marca {z['publico']:.0%}: não é zebra escondida."
    return cand[:3]


def discordancias(jogos, base, palpites):
    out = []
    for nome, pal in palpites.items():
        for i, j in enumerate(jogos):
            p = np.asarray(j["p"], float)
            f = L[int(np.argmax(p))]
            m = pal[j["jogo"]]
            if f not in m:  # o site deixa de fora o nosso favorito
                chance_site = float(sum(p[L.index(x)] for x in m))
                out.append({"site": nome, "jogo": j["jogo"], "mandante": j["mandante"], "visitante": j["visitante"],
                            "site_marca": m, "nos": base["marcas"][i], "chance_site": chance_site,
                            "chance_nos": min(1.0, float(sum(p[k] for k in base["sel"][i])))})
    return out


def sabado(c, jogos):
    caminho = os.path.join(SAIDA, f"concurso_{c}_sabado.json")
    if not os.path.exists(caminho):
        return None
    s = json.load(open(caminho, encoding="utf-8"))
    novo = {j["jogo"]: j for j in s.get("jogos", [])}
    P_q = [j["p"] for j in jogos]
    P_s = [novo[j["jogo"]]["p_sabado"] if j["jogo"] in novo and novo[j["jogo"]].get("p_sabado") else j["p"]
           for j in jogos]
    bq, bs = cartela(P_q, VALOR_BASE), cartela(P_s, VALOR_BASE)
    mud = []
    for i, j in enumerate(jogos):
        n = novo.get(j["jogo"], {})
        var = float(n.get("variacao") or 0)
        if bq["marcas"][i] != bs["marcas"][i] or n.get("mudou_favorito") or var >= 0.10:
            mud.append({"jogo": j["jogo"], "mandante": j["mandante"], "visitante": j["visitante"],
                        "quinta": bq["marcas"][i], "sabado": bs["marcas"][i], "p_quinta": P_q[i], "p_sabado": P_s[i],
                        "mudou_favorito": bool(n.get("mudou_favorito")), "variacao": var})
    return {"gerado_utc": s.get("gerado_utc"), "com_odd_nova": s.get("com_odd_nova"), "mudancas": mud,
            "cartela_sabado": bs}


def placar_arena(n=8):
    """nossa cartela de estrutura livre × a da Arena, com o mesmo custo, nas últimas semanas encerradas."""
    try:
        import camada3 as c3
        res = c3.resultados_cef()
    except Exception:
        return None
    odds = c2.odds_por_concurso()
    arena = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(DADOS, "arena_palpites.csv"), encoding="utf-8")):
        try:
            arena[int(r["concurso"])][int(r["jogo"])] = [L.index(x) for x in r["marcas"].upper() if x in L]
        except ValueError:
            continue
    linhas = []
    for c in sorted(c for c in arena if len(arena[c]) == 14 and c in res and len(odds.get(c, {})) == 14)[-n:]:
        A = [arena[c][j] for j in range(1, 15)]
        d, t = sum(len(x) == 2 for x in A), sum(len(x) == 3 for x in A)
        custo = 2 ** d * 3 ** t * 2
        N = cartela([c2.prob_mercado(odds[c][j]) for j in range(1, 15)], custo)
        r = res[c]
        linhas.append({"concurso": c, "custo": custo, "estrutura_arena": f"{14 - d - t}+{d}+{t}",
                       "estrutura_nossa": N["estrutura"], "pontos_arena": sum(r[i] in A[i] for i in range(14)),
                       "pontos_nosso": sum(r[i] in N["sel"][i] for i in range(14))})
    return linhas


def analisar(c, jogos, gasto_sombra=None):
    P = [j["p"] for j in jogos]
    base = cartela(P, VALOR_BASE)
    jogo_semana = {"base": base, "r1": None}
    if gasto_sombra and gasto_sombra.get("valor", 0) >= 4 and gasto_sombra["valor"] != VALOR_BASE:
        jogo_semana["r1"] = cartela(P, gasto_sombra["valor"])
    rot = []
    for i, j in enumerate(jogos):
        r, porque = rotulo(j["p"], base["sel"][i])
        rot.append({"jogo": j["jogo"], "rotulo": r, "marcas": base["marcas"][i], "porque": porque})
    pal = sites(c)
    return {"concurso": c, "jogo_semana": jogo_semana, "rotulos": rot, "zebras": zebras(c, jogos, base),
            "sites": sorted(pal), "discordancias": discordancias(jogos, base, pal), "sabado": sabado(c, jogos),
            "placar_arena": placar_arena()}
