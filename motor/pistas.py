"""
Pistas em observação, medidas de novo toda semana (vão para o placar de motor/observacao.py):

1. Empate em jogo de clube pequeno (H1b, motor/pre_registro.md): do concurso 1287 em diante, empate prometido pelo
   motor × acontecido nos jogos fora da Série A/B do Brasil e das ligas principais da Europa (liga pela coleta da
   Sentinela/ESPN). Critério: com 300 jogos, z > 2 → testar o ajuste de empate no motor.
2. Mandante na luta contra o rebaixamento com visitante favorito vence mais que a odd (reta final, football-data,
   odd de fechamento): força no teste no tempo (pesos aprendidos só com temporadas anteriores), critério 2.
3. Empate nos jogos equilibrados (diferença entre mandante e visitante < 10 pontos na odd): força no tempo, critério 2.

Grava motor/pistas.json. Uso: python motor/pistas.py
"""
import csv
import datetime
import glob
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
from calibracao import sem_margem  # noqa: E402

DADOS = os.path.join(REPO, "coleta", "dados")
PRINCIPAIS = {"bra.1", "bra.2", "eng.1", "eng.2", "esp.1", "ita.1", "ger.1", "fra.1", "por.1", "ned.1",
              "uefa.champions", "uefa.europa", "conmebol.libertadores", "conmebol.sudamericana", "bra.copa_do_brazil",
              "fifa.world", "fifa.friendly"}
INICIO_H1B = 1287


# ---------------------------------------------------------------- 1. H1b ao vivo
def h1b():
    res = {}
    try:
        H = json.load(open(os.path.join(REPO, "data", "historico_cef.json"), encoding="utf-8"))["concursos"]
        for k, c in H.items():
            js = sorted(c.get("jogos") or [], key=lambda j: j["nuSequencial"])
            if len(js) == 14 and all(j.get("nuGolEquipeUm") is not None for j in js):
                res[int(k)] = ["1" if j["nuGolEquipeUm"] > j["nuGolEquipeDois"] else
                               ("X" if j["nuGolEquipeUm"] == j["nuGolEquipeDois"] else "2") for j in js]
    except Exception:
        pass
    liga = {}
    for arq in ("sentinela_jogos.csv", "sentinela_aberto.csv"):
        try:
            for r in csv.DictReader(open(os.path.join(DADOS, arq), encoding="utf-8")):
                if r.get("concurso", "").isdigit() and int(r["concurso"]) >= INICIO_H1B:
                    liga[(int(r["concurso"]), int(r["jogo"]))] = (r.get("liga_id") or "").lower()
        except FileNotFoundError:
            pass
    n = obs = esp = var = 0.0
    for f in glob.glob(os.path.join(AQUI, "saida", "concurso_*.csv")):
        b = os.path.basename(f)[9:-4]
        if not b.isdigit() or int(b) < INICIO_H1B or int(b) not in res:
            continue
        c = int(b)
        for r in csv.DictReader(open(f, encoding="utf-8")):
            j = int(r["jogo"])
            if liga.get((c, j), "") in PRINCIPAIS:
                continue
            p = float(r["px"])
            n += 1
            obs += res[c][j - 1] == "X"
            esp += p
            var += p * (1 - p)
    z = (obs - esp) / math.sqrt(var) if var > 0 else 0.0
    return {"nome": "Empate em jogo de clube pequeno (ao vivo, desde o 1287)", "jogos": int(n), "z": round(z, 2),
            "empates": int(obs), "esperado": round(esp, 1), "meta_jogos": 300,
            "nota": (f"{int(obs)} empates × {esp:.1f} prometidos em {int(n)} jogos; decide com 300 (z > 2)"
                     if n else "aguardando os primeiros jogos encerrados desde o 1287")}


# ---------------------------------------------------------------- teste no tempo genérico
def ajustar(P, F, y, lam=2.0):
    b = 0.0
    for _ in range(25):
        z = np.log(P) + F * b
        q = np.exp(z - z.max(1, keepdims=True))
        q /= q.sum(1, keepdims=True)
        Eq = (q * F).sum(1)
        g = (F[np.arange(len(y)), y] - Eq).sum() - lam * b
        H = (q * F * F).sum() - (Eq * Eq).sum() + lam
        b += g / H
    return b


def no_tempo(L):
    """L: lista de (ano, odds sem margem (3,), y, F (3,) indicador do resultado-alvo). Força = ganho médio de
    log-loss por jogo marcado ÷ erro, com o peso aprendido só nos anos anteriores."""
    anos = sorted({x[0] for x in L})
    G = []
    for A in anos:
        tr = [x for x in L if x[0] < A]
        te = [x for x in L if x[0] == A and x[3].any()]
        if len(tr) < 1500 or not te:
            continue
        b = ajustar(np.array([x[1] for x in tr]), np.array([x[3] for x in tr]), np.array([x[2] for x in tr]))
        for _, p, y, F in te:
            z = np.log(p) + F * b
            q = np.exp(z - z.max())
            q /= q.sum()
            G.append(math.log(q[y]) - math.log(p[y]))
    G = np.array(G)
    if len(G) < 2:
        return 0, 0.0
    return len(G), float(G.mean() / (G.std() / math.sqrt(len(G))))


def mandante_luta():
    import motivacao as mv
    L = []
    for liga, temp, o, y, eh, ea in mv.reta_final():
        p = np.array(sem_margem(o))
        F = np.zeros(3)
        if eh["luta"] and p[2] > p[0]:
            F[0] = 1
        L.append((mv.ano(temp), p, y, F))
    n, f = no_tempo(L)
    S = [x for x in L if x[3].any()]
    real = np.mean([x[2] == 0 for x in S]) if S else 0
    odd = np.mean([x[1][0] for x in S]) if S else 0
    return {"nome": "Mandante na luta contra o rebaixamento, visitante favorito", "jogos": n, "forca": round(f, 2),
            "nota": f"reta final; mandante venceu {real:.1%} × odd {odd:.1%} ({len(S)} jogos)"}


def empate_equilibrado():
    import fd_base
    import motivacao as mv
    L = []
    for g in fd_base.jogos():
        o = g.get("avg") or g.get("ps")
        if not o or g["gc"] is None:
            continue
        p = np.array(sem_margem(o))
        y = 0 if g["gc"] > g["gf"] else (1 if g["gc"] == g["gf"] else 2)
        F = np.zeros(3)
        if abs(p[0] - p[2]) < 0.10:
            F[1] = 1
        try:
            a = mv.ano(g["temporada"]) if g.get("temporada") else g["d"].year
        except Exception:
            a = g["d"].year
        L.append((a, p, y, F))
    n, f = no_tempo(L)
    S = [x for x in L if x[3].any()]
    real = np.mean([x[2] == 1 for x in S]) if S else 0
    odd = np.mean([x[1][1] for x in S]) if S else 0
    return {"nome": "Empate nos jogos equilibrados", "jogos": n, "forca": round(f, 2),
            "nota": f"empate {real:.1%} × odd {odd:.1%} ({len(S)} jogos, odd de fechamento)"}


def main():
    out = {"atualizado_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "pistas": []}
    for f in (h1b, mandante_luta, empate_equilibrado):
        try:
            out["pistas"].append(f())
        except Exception as e:
            print(f"{f.__name__}: falhou ({e})")
    json.dump(out, open(os.path.join(AQUI, "pistas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for p in out["pistas"]:
        print(p["nome"], "|", p.get("forca", p.get("z")), "|", p["nota"])


if __name__ == "__main__":
    main()
