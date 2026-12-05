"""
Sombra da regra R1 do H11 (motor/lab_gasto_flexivel.md): quanto jogar nesta semana para ter mais 14 com o mesmo
dinheiro por ano. Compra toda combinação com chance >= limite (motor/gasto_flexivel.json), teto R$ 1.000.
Só sugestão: não muda a decisão da semana nem a banca até o cofre (1287+) confirmar com 10 concursos.
"""
import json
import os

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
PRECO = 2


def sugestao(P):
    cfg = json.load(open(os.path.join(AQUI, "gasto_flexivel.json")))
    P = np.clip(np.asarray(P, float), 1e-4, 1)
    P = P / P.sum(1, keepdims=True)
    v = np.zeros(1)
    for i in range(14):
        v = (v[:, None] + np.log(P[i])[None, :]).ravel()
    teto = cfg["teto_reais"] // PRECO
    top = np.argpartition(-v, teto)[:teto]
    top = top[np.argsort(-v[top])]
    p = np.exp(v[top])
    k = int((p >= cfg["tau"]).sum())
    k -= k % 2  # volantes de 1 duplo: combinações aos pares
    pot = np.array([3 ** (13 - i) for i in range(14)])
    D = (top[:k, None] // pot[None, :]) % 3
    t = (1 - P) / P
    p13 = float((p[:k] * t[np.arange(14), D].sum(1)).sum()) if k else 0.0
    return {"regra": "R1 (frequência) — em sombra", "valor": k * PRECO, "combinacoes": k,
            "p14": float(p[:k].sum()), "bilhetes13": p13, "estudo": cfg["estudo"]}
