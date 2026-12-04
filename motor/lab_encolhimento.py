"""
Frente C — sinais fracos somados com encolhimento (pré-registro: motor/pre_registro.md, "Pré-registro C").

C1: todos os KPIs medidos, intensidade do encolhimento (λ) escolhida em cada re-treino só com o passado.
C2: C1 + desvio por grupo de competição (peso = comum + desvio), desvio encolhido com 3λ.
Mesma base e mesmo teste no tempo de motor/kpis.py. Saída: motor/lab_encolhimento.md e .json
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import kpis as K  # noqa: E402
from calibracao import aprende, aplica, sem_margem  # noqa: E402

LAMBDAS = [3.0, 30.0, 100.0, 300.0, 1000.0]
GRUPOS = ["Brasileirão A/B/C", "Estaduais e copas nacionais", "Europa", "Copas internacionais e seleções", "Sem liga"]
BRA = {"268", "8814", "8971", "bra.1", "bra.2", "bra.3"}
EUR = {"55", "87", "47", "53", "54", "48", "57", "61", "eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "eng.2"}
INTER = {"45", "299", "42", "73", "114", "77", "10", "50", "conmebol.libertadores", "conmebol.sudamericana",
         "uefa.champions", "uefa.europa", "fifa.world", "fifa.friendly"}


def grupo(liga_id):
    if not liga_id:
        return 4
    if liga_id in BRA:
        return 0
    if liga_id in EUR:
        return 2
    if liga_id in INTER or liga_id.startswith(("fifa", "uefa", "conmebol")):
        return 3
    return 1


def base():
    cx = K.Contexto().carregar(abertos=False)
    fat = {(int(r["concurso"]), int(r["jogo"])): r for r in K.ler(os.path.join(K.DADOS, "sentinela_jogos.csv"))
           if r.get("match_id")}
    out = []
    for r in K.ler(os.path.join(K.DADOS, "arena_odds.csv")):
        if not r.get("resultado"):
            continue
        k = (int(r["concurso"]), int(r["jogo"]))
        o = [float(r["odd_1"]), float(r["odd_x"]), float(r["odd_2"])]
        f = fat.get(k)
        out.append((k[0], o, K.valores(f, k, sem_margem(o), cx), "1X2".index(r["resultado"]),
                    grupo((f or {}).get("liga_id", ""))))
    out.sort(key=lambda x: x[0])
    return out


# ---------------------------------------------------------------- ridge-logit com penalidade por coluna
def probs(LP, X, w, lado):
    z = LP.copy()
    s = X[:, lado] @ w[lado]
    z[:, 0] += s
    z[:, 2] -= s
    z[:, 1] += X[:, ~lado] @ w[~lado]
    z -= z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def ajustar(LP, X, y, lado, pen):
    w = np.zeros(X.shape[1])
    Y = np.eye(3)[y]
    il, ie = lado.astype(float), (~lado).astype(float)
    for _ in range(40):
        q = probs(LP, X, w, lado)
        rl = (Y[:, 0] - Y[:, 2]) - (q[:, 0] - q[:, 2])
        re_ = Y[:, 1] - q[:, 1]
        g = (X * (il * rl[:, None] + ie * re_[:, None])).sum(0) - pen * w
        vl = q[:, 0] + q[:, 2] - (q[:, 0] - q[:, 2]) ** 2
        ve = q[:, 1] * (1 - q[:, 1])
        A, B = X * il, X * ie
        H = -(A.T * vl) @ A - (B.T * ve) @ B - np.diag(pen)
        passo = np.linalg.solve(H, g)
        w -= passo
        if np.abs(passo).max() < 1e-7:
            break
    return w


def matriz(V, G, hier):
    if not hier:
        return V
    blocos = [V] + [V * (G == g)[:, None] for g in range(len(GRUPOS))]
    return np.hstack(blocos)


def penal(lam, k, hier):
    if not hier:
        return np.full(k, lam)
    return np.concatenate([np.full(k, lam)] + [np.full(k, 3 * lam)] * len(GRUPOS))


def ll(q, y):
    return -np.log(q[np.arange(len(y)), y]).mean()


def no_tempo(B, ativos, hier, a_cada=10):
    cs = np.array([b[0] for b in B])
    un = np.unique(cs)
    inicio = un[len(un) // 3]
    idx_k = [K.NOMES.index(n) for n in ativos]
    V = np.array([[b[2][n] if b[2][n] is not None else 0.0 for n in ativos] for b in B])
    Y = np.array([b[3] for b in B])
    G = np.array([b[4] for b in B])
    lado1 = np.array([K.KPIS[n][1] == "lado" for n in ativos])
    X = matriz(V, G, hier)
    lado = np.tile(lado1, X.shape[1] // len(ativos))
    reg = []
    w = LP = None
    lam_usados = []
    for i, c in enumerate(un):
        if c < inicio:
            continue
        antes = cs < c
        if w is None or i % a_cada == 0:
            calib = aprende([(B[j][1], B[j][3]) for j in np.where(antes)[0]], usar_empate=False, usar_gama=True)
            LP = np.log(np.array([aplica(b[1], calib) for b in B]))
            ua = un[un < c]
            corte = ua[int(len(ua) * 0.75)]
            fit, val = cs < corte, (cs >= corte) & antes
            melhor = None
            for lam in LAMBDAS:
                wl = ajustar(LP[fit], X[fit], Y[fit], lado, penal(lam, len(ativos), hier))
                v = ll(probs(LP[val], X[val], wl, lado), Y[val])
                if melhor is None or v < melhor[0]:
                    melhor = (v, lam)
            lam_usados.append(melhor[1])
            w = ajustar(LP[antes], X[antes], Y[antes], lado, penal(melhor[1], len(ativos), hier))
        ix = np.where(cs == c)[0]
        q = probs(LP[ix], X[ix], w, lado)
        p = np.exp(LP[ix])
        for t, j in enumerate(ix):
            reg.append((c, p[t], q[t], Y[j]))
    del idx_k
    return reg, lam_usados


def medidas(reg):
    pm = np.array([-math.log(r[1][r[3]]) for r in reg])
    pk = np.array([-math.log(r[2][r[3]]) for r in reg])
    d = pm - pk
    ep = d.std(ddof=1) / math.sqrt(len(d))
    Y = np.eye(3)[[r[3] for r in reg]]
    P = np.array([r[1] for r in reg])
    Q = np.array([r[2] for r in reg])

    def brier(M):
        return float(((M - Y) ** 2).sum(1).mean())

    def rps(M):
        cm, cy = np.cumsum(M, 1)[:, :2], np.cumsum(Y, 1)[:, :2]
        return float(((cm - cy) ** 2).sum(1).mean() / 2)

    sel = {}
    for k in (4, 6, 8, 10):
        hm = hk = n = 0
        for c in sorted({r[0] for r in reg}):
            R = [r for r in reg if r[0] == c]
            if len(R) < k:
                continue
            for M, acc in ((1, "m"), (2, "k")):
                top = sorted(R, key=lambda r: -max(r[M]))[:k]
                h = sum(int(np.argmax(r[M]) == r[3]) for r in top)
                if acc == "m":
                    hm += h
                else:
                    hk += h
            n += k
        sel[k] = (hm / n, hk / n) if n else (None, None)
    return {"jogos": len(reg), "ganho": float(d.mean()), "forca": float(d.mean() / ep),
            "acerto_mercado": float(np.mean([np.argmax(r[1]) == r[3] for r in reg])),
            "acerto_modelo": float(np.mean([np.argmax(r[2]) == r[3] for r in reg])),
            "brier": (brier(P), brier(Q)), "rps": (rps(P), rps(Q)), "seletivo": sel}


def main():
    mod = json.load(open(os.path.join(AQUI, "kpis_modelo.json"), encoding="utf-8"))
    ativos = [n for n, v in mod["por_kpi"].items() if v.get("status") == "medido"]
    B = base()
    print(f"base: {len(B)} jogos; KPIs: {len(ativos)}", flush=True)
    res = {}
    for nome, hier in (("C1 encolhimento escolhido no passado", False), ("C2 C1 + desvio por grupo", True)):
        reg, lams = no_tempo(B, ativos, hier)
        m = medidas(reg)
        m["lambdas"] = {str(l): lams.count(l) for l in LAMBDAS}
        res[nome] = m
        print(nome, round(m["forca"], 2), m["acerto_mercado"], m["acerto_modelo"], flush=True)
    passa = {k: v["forca"] >= 2.24 and v["acerto_modelo"] >= v["acerto_mercado"] for k, v in res.items()}
    pct = lambda x: f"{x * 100:.1f}%".replace(".", ",")  # noqa: E731
    md = ["# Frente C — sinais fracos somados com encolhimento", "",
          f"Pré-registro: `motor/pre_registro.md` (Pré-registro C). {res[list(res)[0]]['jogos']} jogos no teste no tempo; "
          f"{len(ativos)} KPIs medidos. Referência: odd de quinta calibrada (motor atual).", "",
          "| Variante | Força | Acerto do favorito (mercado × modelo) | Brier (mercado × modelo) | RPS (mercado × modelo) | λ escolhidos |",
          "|---|---|---|---|---|---|"]
    for k, v in res.items():
        md.append(f"| {k} | {v['forca']:+.2f} | {pct(v['acerto_mercado'])} × {pct(v['acerto_modelo'])} | "
                  f"{v['brier'][0]:.4f} × {v['brier'][1]:.4f} | {v['rps'][0]:.4f} × {v['rps'][1]:.4f} | "
                  + ", ".join(f"{a}: {b}" for a, b in v["lambdas"].items() if b) + " |")
    md += ["", "Acerto seletivo (top k jogos mais confiáveis de cada concurso, mercado × modelo):", "",
           "| Variante | Top 4 | Top 6 | Top 8 | Top 10 |", "|---|---|---|---|---|"]
    for k, v in res.items():
        md.append(f"| {k} | " + " | ".join(f"{pct(a)} × {pct(b)}" for a, b in v["seletivo"].values()) + " |")
    ganhou = [k for k in res if passa[k]]
    md += ["", "## Veredito (critério pré-registrado: força ≥ 2,24 e acerto ≥ mercado)", "",
           (f"**ENTRA:** {max(ganhou, key=lambda k: res[k]['forca'])}." if ganhou else
            "**NÃO ENTRA.** Somar os sinais fracos, mesmo com encolhimento forte e por grupo, não supera a odd de "
            "quinta no teste no tempo. O motor continua igual; o resultado vai para o placar de observação.")]
    open(os.path.join(AQUI, "lab_encolhimento.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"resultado": {k: {kk: vv for kk, vv in v.items()} for k, v in res.items()}, "passa": passa},
              open(os.path.join(AQUI, "lab_encolhimento.json"), "w"), ensure_ascii=False, indent=1, default=str)
    print("\n".join(md))


if __name__ == "__main__":
    main()
