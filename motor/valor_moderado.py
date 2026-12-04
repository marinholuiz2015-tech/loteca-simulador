"""
Montagem intermediária ("valor moderado") — aprovada no teste H3d (motor/lab_rateio_h3d.md) para ir AO VIVO, lado a
lado com a montagem por chance, sem dinheiro a mais.

Nota de cada combinação = log(chance) − β·log(ganhadores previstos + ½), com o maior β que mantém a chance de 14 em
pelo menos 80% da montagem de máxima chance. Na prática: parte da combinação ideal e troca as combinações que
dividiriam o prêmio com centenas de pessoas por outras quase tão prováveis e menos jogadas.

Ganhadores previstos: modelo M3 (log das apostas, popularidade na enquete, mercado, prêmio), ajustado com todo o
histórico de enquete + rateio, calibrado em todas as faixas de popularidade (H3d).
Popularidade: enquete parcial da Vovoteca do concurso; jogo sem enquete usa o modelo da massa pelas odds.
"""
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import combinacao_ideal as ci  # noqa: E402
import lab_rateio as h3  # noqa: E402
import lab_rateio_h3d as h3d  # noqa: E402

PISO = h3d.PISO
BETAS = h3d.BETAS
_COEF = None
_PRM = {}


def coef_m3():
    global _COEF
    if _COEF is None:
        _, conc = h3.carregar()
        T = [l for x in conc for l in h3d.linhas_m3(x)]
        _COEF = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
    return _COEF


def popularidade(c, P):
    """matriz 14x3 da popularidade: enquete do concurso; jogo sem enquete -> modelo da massa pelas odds."""
    massa = c2.massa_por_concurso().get(c, {})
    falta = [j for j in range(1, 15) if j not in massa]
    fonte = f"enquete Vovoteca ({14 - len(falta)} de 14 jogos)"
    if falta:
        odds, todas = c2.odds_por_concurso(), c2.massa_por_concurso()
        pares = [(np.asarray(c2.prob_mercado(odds[cc][j]), float), np.asarray(q, float))
                 for cc in todas for j, q in todas[cc].items() if j in odds.get(cc, {}) and cc < c]
        if c not in _PRM:
            _PRM[c] = c2.ajusta_massa(pares) if pares else (1.3, 0.1, -0.2)
        prm = _PRM[c]
        for j in falta:
            massa[j] = c2.massa_estimada(np.asarray(P[j - 1], float), prm)
    return np.clip(np.array([massa[j] for j in range(1, 15)], float), 1e-3, 1), fonte


def contexto():
    """apostas e prêmio do último rateio conhecido (a Caixa bloqueia o GitHub: pode ser de concursos atrás)."""
    rat = c2.rateio()
    u = max(rat)
    pool = max(rat[u].get("estimado_proximo") or 0, rat[u].get("acumulado_proximo") or 0) or 1e6
    return math.log(rat[u]["arrecadacao"] / c2.PRECO), math.log(pool), u


def selecionar(P, Q, valor):
    K = int(valor // c2.PRECO)
    la, lpool, _ = contexto()
    coef = coef_m3()
    LP, LQ = h3.universo(np.asarray(P, float)), h3.universo(Q)
    W = np.exp(h3d.prever_m3(coef, la, LQ, LP, lpool))
    pr = np.exp(LP)
    chance = np.argpartition(-LP, K)[:K]
    piso = PISO * pr[chance].sum()
    esc, beta, nota = chance, 0.0, LP
    for bt in BETAS[1:]:
        n = LP - bt * np.log(W + 0.5)
        s = np.argpartition(-n, K)[:K]
        if pr[s].sum() < piso:
            break
        esc, beta, nota = s, bt, n
    ordem = esc[np.argsort(-nota[esc])]
    return ordem, beta, float(np.median(W[esc])), float(np.median(W[chance]))


def para_ci(iv):
    """índice do vetor do universo (jogo 1 = dígito mais significativo) -> codificação do combinacao_ideal."""
    return sum(((iv // h3.POTV[i]) % 3) * ci.POT[i] for i in range(14))


def volantes(ordem, P):
    """junta as combinações escolhidas em volantes de 1 duplo (pares a 1 jogo de distância)."""
    LP = np.log(np.maximum(np.asarray(P, float), 1e-12))
    alvo = [para_ci(int(x)) for x in ordem]
    rank = {c: n for n, c in enumerate(alvo)}
    usado, vols = set(), []
    for c in alvo:
        if len(vols) >= len(alvo) // 2:
            break
        if c in usado:
            continue
        dentro = [v for v in ci.vizinhos(c) if v in rank and v not in usado]
        b = min(dentro, key=lambda v: rank[v]) if dentro else max((v for v in ci.vizinhos(c) if v not in usado),
                                                                  key=lambda v: ci.prob(v, LP))
        usado.update((c, b))
        vols.append((c, b))
    return vols


def montar(c, P, valor):
    Q, fonte = popularidade(c, P)
    ordem, beta, w_valor, w_chance = selecionar(P, Q, valor)
    vols = volantes(ordem, P)
    p14, p13 = ci.metricas(vols, P)
    return {"vols": vols, "p14": p14, "p13": p13, "beta": beta, "ganhadores_valor": w_valor,
            "ganhadores_chance": w_chance, "popularidade": fonte, "rateio_base": contexto()[2]}
