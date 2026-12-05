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


HIST = os.path.join(AQUI, "saida", "gasto_flexivel_historico.json")  # gravado pelas rotinas (motor/saida)
INICIO = 1287  # começo do cofre: o freio conta o que a R1 teria gasto desde aqui


def sugestao(P, c=None):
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
    # freio (H16b): gasto acumulado da R1 desde o 1287 <= 1,15 x R$ 200 x semanas; se passar, R$ 200 fixos
    freio = False
    if c is not None and c >= INICIO:
        try:
            hist = json.load(open(HIST))
        except Exception:
            hist = {}
        antes = sum(v for cc, v in hist.items() if INICIO <= int(cc) < c)
        semanas = c - INICIO + 1
        if antes + k * PRECO > 1.15 * 200 * semanas:
            freio = True
            k = 100
            p13 = float((p[:k] * t[np.arange(14), ((top[:k, None] // pot[None, :]) % 3)].sum(1)).sum())
        hist[str(c)] = k * PRECO
        json.dump(hist, open(HIST, "w"), indent=1, sort_keys=True)
    return {"regra": "R1 (frequência) — em sombra", "valor": k * PRECO, "freio": freio, "combinacoes": k,
            "p14": float(p[:k].sum()), "bilhetes13": p13, "estudo": cfg["estudo"]}
