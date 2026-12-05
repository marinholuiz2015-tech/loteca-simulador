"""
Fechamento mínimo com garantia de 13 (código de cobertura de raio 1) para bases de secos, duplos e triplos.

Uso: cobertura(tamanhos) -> lista de palavras (cada palavra = índice da opção em cada jogo marcado).
Método: guloso + recozimento simulado (troca palavras até cobrir tudo; diminui o tamanho enquanto conseguir).
"""
import itertools
import math
import random

import numpy as np


def espaco(tam):
    pts = np.array(list(itertools.product(*[range(s) for s in tam])), dtype=np.int16)
    base = np.cumprod([1] + list(tam[::-1]))[:-1][::-1]           # índice misto
    return pts, base


def bolas(pts, base, tam):
    """para cada ponto, os índices da bola de raio 1 (inclui ele mesmo)."""
    idx = (pts * base).sum(1)
    cols = [idx]
    for i, s in enumerate(tam):
        for d in range(1, s):
            q = (pts[:, i] + d) % s
            cols.append(idx + (q - pts[:, i]) * base[i])
    return np.stack(cols, 1)


def guloso(B):
    N = len(B)
    cob = np.zeros(N, bool)
    esc = []
    ganho = np.full(N, B.shape[1])
    while not cob.all():
        j = int(np.argmax(ganho))
        esc.append(j)
        novos = B[j][~cob[B[j]]]
        cob[novos] = True
        # recalcula só quem toca os novos cobertos
        viz = np.unique(B[novos].ravel())
        ganho[viz] = (~cob[B[viz]]).sum(1)
    return esc


def tentar(B, M, passos, rnd, inicial=None, T0=0.6):
    N = len(B)
    C = list(inicial[:M]) if inicial is not None else rnd.sample(range(N), M)
    cnt = np.zeros(N, int)
    for c in C:
        np.add.at(cnt, B[c], 1)
    descob = int((cnt == 0).sum())
    pos = {c: k for k, c in enumerate(C)}
    for t in range(passos):
        if descob == 0:
            return C
        T = T0 * (1 - t / passos) + 1e-3
        u = rnd.choice(np.flatnonzero(cnt == 0))
        w = int(rnd.choice(B[u]))                     # entra um ponto da bola do descoberto
        if w in pos:
            continue
        ganho = int((cnt[B[w]] == 0).sum())
        Carr = np.array(C)
        excl = (cnt[B[Carr]] == 1).sum(1)            # o que cada palavra cobre sozinha
        k = int(np.argmin(excl + rnd.random() * 0.5 * np.arange(len(C)) * 0))
        cand = np.flatnonzero(excl == excl.min())
        k = int(rnd.choice(cand))
        c = C[k]
        np.add.at(cnt, B[w], 1)
        np.add.at(cnt, B[c], -1)
        novo = int((cnt == 0).sum())
        delta = novo - descob
        if delta <= 0 or rnd.random() < math.exp(-delta / T):
            del pos[c]
            C[k] = w
            pos[w] = k
            descob = novo
        else:
            np.add.at(cnt, B[c], 1)
            np.add.at(cnt, B[w], -1)
    return C if descob == 0 else None


def cobertura(tam, passos=60000, semente=1, tentativas=4):
    tam = [s for s in tam if s > 1]
    if not tam:
        return [()]
    pts, base = espaco(tam)
    B = bolas(pts, base, tam)
    rnd = random.Random(semente)
    melhor = guloso(B)
    M = len(melhor) - 1
    lb = math.ceil(len(pts) / B.shape[1])
    while M >= lb:
        C = None
        for _ in range(tentativas):
            C = tentar(B, M, passos, rnd, inicial=rnd.sample(melhor, len(melhor)))
            if C is not None:
                break
        if C is None:
            break
        melhor = C
        M = len(melhor) - 1
    return [tuple(int(v) for v in pts[c]) for c in melhor]


def limite(tam):
    tam = [s for s in tam if s > 1]
    return math.ceil(int(np.prod(tam)) / (1 + sum(s - 1 for s in tam)))


def confere(palavras, tam):
    """verdadeiro se toda combinação da base está a até 1 jogo de alguma palavra."""
    tam = [s for s in tam if s > 1]
    pts, base = espaco(tam)
    B = bolas(pts, base, tam)
    idx = (np.array(palavras) * base).sum(1)
    cob = np.zeros(len(pts), bool)
    cob[B[idx].ravel()] = True
    return bool(cob.all())


def cobertura_ilp(tam, segundos=120):
    """programação inteira (HiGHS via scipy): menor conjunto que cobre tudo; devolve o melhor achado no tempo."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import csr_matrix
    tam = [s for s in tam if s > 1]
    pts, base = espaco(tam)
    B = bolas(pts, base, tam)
    N = len(pts)
    linhas = np.repeat(np.arange(N), B.shape[1])
    A = csr_matrix((np.ones(B.size), (linhas, B.ravel())), shape=(N, N))
    r = milp(c=np.ones(N), constraints=LinearConstraint(A, lb=1, ub=np.inf), integrality=np.ones(N),
             bounds=Bounds(0, 1), options={"time_limit": segundos, "disp": False})
    if r.x is None:
        return None
    esc = np.flatnonzero(r.x > 0.5)
    return [tuple(int(v) for v in pts[c]) for c in esc]
