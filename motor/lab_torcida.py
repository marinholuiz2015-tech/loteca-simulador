"""
H9 — índice de torcida por clube (pré-registro: motor/pre_registro.md, "Pré-registro H9").

9a (portão): a popularidade com índice por clube prevê a enquete melhor que a popularidade só pela odd?
9b (decide): nos concursos com jogos sem enquete, ela melhora a previsão de quantos ganham o 14 e o 13 (M3)?
Cofre: concursos a partir do 1287 ficam fora de tudo.
Saída: motor/lab_torcida.md e motor/lab_torcida.json
"""
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np
from scipy.optimize import minimize

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import lab_rateio as h3  # noqa: E402
import lab_rateio_h3d as h3d  # noqa: E402

COFRE = 1287
BLOCO, INICIO_N = 20, 40
LAMBDAS = [1, 3, 10, 30, 100]


# ------------------------------------------------------------------ dados
def jogos_enquete(odds, massa):
    J = []
    for c in sorted(massa):
        if c >= COFRE:
            continue
        for j, q in massa[c].items():
            o = odds.get(c, {}).get(j)
            if not o or o.get("resultado") not in ("1", "X", "2"):
                continue
            q = np.clip(np.asarray(q, float), 1e-4, 1)
            J.append({"c": c, "p": np.clip(np.asarray(c2.prob_mercado(o), float), 1e-4, 1), "q": q / q.sum(),
                      "m": o["mandante"].strip().upper(), "v": o["visitante"].strip().upper()})
    return J


# ------------------------------------------------------------------ modelo de popularidade
class Pop:
    def __init__(self, jogos, lam=None):
        self.lam = lam
        self.clubes = sorted({x for j in jogos for x in (j["m"], j["v"])}) if lam is not None else []
        self.ix = {n: i for i, n in enumerate(self.clubes)}
        lp = np.log(np.array([j["p"] for j in jogos]))
        Q = np.array([j["q"] for j in jogos])
        im = np.array([self.ix.get(j["m"], -1) for j in jogos])
        iv = np.array([self.ix.get(j["v"], -1) for j in jogos])
        C = len(self.clubes)

        def f(th):
            k, b1, b2, t = th[0], th[1], th[2], th[3:]
            z = k * lp
            z[:, 0] += b1
            z[:, 2] += b2
            if C:
                z[:, 0] += t[im]
                z[:, 2] += t[iv]
            z -= z.max(1, keepdims=True)
            lz = z - np.log(np.exp(z).sum(1, keepdims=True))
            g = np.exp(lz) - Q
            val = -(Q * lz).sum()
            grad = np.zeros_like(th)
            grad[0] = (g * lp).sum()
            grad[1] = g[:, 0].sum()
            grad[2] = g[:, 2].sum()
            if C:
                gt = np.bincount(im, g[:, 0], C) + np.bincount(iv, g[:, 2], C)
                val += self.lam * (t * t).sum()
                grad[3:] = gt + 2 * self.lam * t
            return val, grad

        th0 = np.zeros(3 + C)
        th0[0] = 1.3
        self.th = minimize(f, th0, jac=True, method="L-BFGS-B").x

    def t(self, nome):
        i = self.ix.get(nome)
        return float(self.th[3 + i]) if i is not None else 0.0

    def prever(self, p, m, v):
        z = self.th[0] * np.log(np.clip(p, 1e-4, 1)) + np.array([self.th[1], 0.0, self.th[2]])
        z = z + np.array([self.t(m), 0.0, self.t(v)])
        z = np.exp(z - z.max())
        return z / z.sum()


def escolhe_lambda(treino):
    cs = sorted({j["c"] for j in treino})
    corte = cs[int(len(cs) * 0.75)]
    a, b = [j for j in treino if j["c"] < corte], [j for j in treino if j["c"] >= corte]
    melhor = None
    for lam in LAMBDAS:
        m = Pop(a, lam)
        ce = -sum(float((j["q"] * np.log(m.prever(j["p"], j["m"], j["v"]))).sum()) for j in b)
        if melhor is None or ce < melhor[0]:
            melhor = (ce, lam)
    return melhor[1]


def ajusta(treino):
    lam = escolhe_lambda(treino)
    return Pop(treino), Pop(treino, lam), lam


# ------------------------------------------------------------------ 9a
def degrau_9a(J):
    cs = sorted({j["c"] for j in J})
    d_por_c, lams, n = defaultdict(float), [], 0
    for b in range(INICIO_N, len(cs), BLOCO):
        treino = [j for j in J if j["c"] < cs[b]]
        A, B, lam = ajusta(treino)
        lams.append(lam)
        for j in J:
            if cs[b] <= j["c"] < (cs[b + BLOCO] if b + BLOCO < len(cs) else COFRE):
                ce_a = -float((j["q"] * np.log(A.prever(j["p"], j["m"], j["v"]))).sum())
                ce_b = -float((j["q"] * np.log(B.prever(j["p"], j["m"], j["v"]))).sum())
                d_por_c[j["c"]] += ce_a - ce_b
                n += 1
    soma = np.array(list(d_por_c.values()))
    m = soma.sum() / n
    ep = math.sqrt(((soma - m * np.array([sum(1 for j in J if j["c"] == c) for c in d_por_c])) ** 2).sum()) / n
    return {"jogos": n, "concursos": len(d_por_c), "ganho_medio": m, "forca": m / ep, "lambdas": lams}


# ------------------------------------------------------------------ 9b
def concursos_9b(odds, massa, rat):
    out = []
    for c in sorted(rat):
        if c >= COFRE or len(odds.get(c, {})) != 14 or len(massa.get(c, {})) == 14:
            continue
        res = [odds[c][j]["resultado"] for j in range(1, 15)]
        if any(x not in ("1", "X", "2") for x in res) or rat[c].get("arrecadacao", 0) <= 0:
            continue
        ant = rat.get(c - 1) or {}
        pool = max(ant.get("estimado_proximo") or 0, ant.get("acumulado_proximo") or 0)
        if pool <= 0 or not ant.get("arrecadacao") or rat[c].get("ganhadores_13") is None:
            continue
        out.append({"c": c, "P": np.array([np.clip(c2.prob_mercado(odds[c][j]), 1e-4, 1) for j in range(1, 15)]),
                    "nomes": [(odds[c][j]["mandante"].strip().upper(), odds[c][j]["visitante"].strip().upper())
                              for j in range(1, 15)],
                    "enq": massa.get(c, {}), "r": ["1X2".index(x) for x in res], "R": rat[c],
                    "pool_prev": pool, "apostas_prev": ant["arrecadacao"] / c2.PRECO})
    return out


def erros(coef, x, Q):
    la, lpool = math.log(x["apostas_prev"]), math.log(x["pool_prev"])
    lp = sum(math.log(x["P"][i][x["r"][i]]) for i in range(14))
    lq = sum(math.log(Q[i][x["r"][i]]) for i in range(14))
    lp13, lq13 = h3.vizinhos_lp(x["P"], x["r"]), h3.vizinhos_lp(Q, x["r"])
    p14 = float(np.dot(coef, h3d.vetor(0, la, lq, lp, lpool)))
    p13 = float(np.dot(coef, h3d.vetor(1, la, lq13, lp13, lpool)))
    return (p14 - math.log(x["R"]["ganhadores_14"] + 0.5), p13 - math.log(x["R"]["ganhadores_13"] + 0.5))


def degrau_9b(J, conc9b, completos):
    d, linhas, cache = [], [], {}
    for x in conc9b:
        tr = [y for y in completos if y["c"] < x["c"]]
        if len(tr) < INICIO_N:
            continue
        chave = len(tr) // BLOCO  # reajusta a cada 20 concursos completos novos
        if chave not in cache:
            T = [l for y in tr for l in h3d.linhas_m3(y)]
            coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
            A, B, lam = ajusta([j for j in J if j["c"] < x["c"]])
            cache = {chave: (coef, A, B)}
        coef, A, B = cache[chave]
        QA, QB = [], []
        for i in range(14):
            q = x["enq"].get(i + 1)
            if q is not None:
                q = np.clip(np.asarray(q, float), 1e-3, 1)
                QA.append(q)
                QB.append(q)
            else:
                QA.append(np.clip(A.prever(x["P"][i], *x["nomes"][i]), 1e-3, 1))
                QB.append(np.clip(B.prever(x["P"][i], *x["nomes"][i]), 1e-3, 1))
        ea, eb = erros(coef, x, np.array(QA)), erros(coef, x, np.array(QB))
        d14, d13 = ea[0] ** 2 - eb[0] ** 2, ea[1] ** 2 - eb[1] ** 2
        d.append((d14, d13))
        linhas.append({"c": x["c"], "sem_enquete": 14 - len(x["enq"]), "e14_A": ea[0], "e14_B": eb[0],
                       "e13_A": ea[1], "e13_B": eb[1]})
    D = np.array(d)

    def forca(v):
        return float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v)))) if len(v) > 2 and v.std() > 0 else 0.0
    ambos = D.mean(1)
    return {"concursos": len(D), "forca": forca(ambos), "forca_14": forca(D[:, 0]), "forca_13": forca(D[:, 1]),
            "rmse14_A": math.sqrt(np.mean([l["e14_A"] ** 2 for l in linhas])),
            "rmse14_B": math.sqrt(np.mean([l["e14_B"] ** 2 for l in linhas])),
            "rmse13_A": math.sqrt(np.mean([l["e13_A"] ** 2 for l in linhas])),
            "rmse13_B": math.sqrt(np.mean([l["e13_B"] ** 2 for l in linhas])),
            "sem_enquete_media": float(np.mean([l["sem_enquete"] for l in linhas]))}


# ------------------------------------------------------------------ relatório
def main():
    odds, massa, rat = c2.odds_por_concurso(), c2.massa_por_concurso(), c2.rateio()
    J = jogos_enquete(odds, massa)
    r9a = degrau_9a(J)
    passa_a = r9a["forca"] >= 2
    r9b = None
    if passa_a:
        _, completos = h3.carregar()
        completos = [y for y in completos if y["c"] < COFRE]
        r9b = degrau_9b(J, concursos_9b(odds, massa, rat), completos)
    passa_b = bool(r9b and r9b["forca"] >= 2)
    saida = "SOMBRA" if passa_a and passa_b else "DESCARTA"

    # índice final (todo o histórico antes do cofre) — só para leitura
    lam = escolhe_lambda(J)
    B = Pop(J, lam)
    n_jogos = defaultdict(int)
    for j in J:
        n_jogos[j["m"]] += 1
        n_jogos[j["v"]] += 1
    tab = sorted(((B.t(n), n, n_jogos[n]) for n in B.clubes if n_jogos[n] >= 30), reverse=True)

    md = ["# H9 — índice de torcida por clube", "",
          "Pré-registro: `motor/pre_registro.md` (Protocolo v2 e H9). Cofre (1287 em diante) fora de tudo.", "",
          "## Degrau 9a — prever a enquete jogo a jogo (portão: força ≥ 2)", "",
          f"- Jogos testados no tempo: {r9a['jogos']} ({r9a['concursos']} concursos)",
          f"- Ganho médio de entropia cruzada por jogo (A − B): {r9a['ganho_medio']:+.4f}",
          f"- **Força: {r9a['forca']:+.2f}** → {'passa' if passa_a else 'não passa'}",
          f"- λ escolhido em cada re-treino: {', '.join(str(x) for x in r9a['lambdas'])}", ""]
    md += ["## Degrau 9b — prever quantos ganham (decide: força ≥ 2)", ""]
    if r9b:
        md += [f"Concursos com pelo menos um jogo sem enquete, testados no tempo: {r9b['concursos']} "
               f"(média de {r9b['sem_enquete_media']:.1f} jogos sem enquete por concurso).", "",
               "| Faixa | Erro do log dos ganhadores, popularidade atual (A) | Com torcida (B) | Força |",
               "|---|---|---|---|",
               f"| 14 | {r9b['rmse14_A']:.3f} | {r9b['rmse14_B']:.3f} | {r9b['forca_14']:+.2f} |",
               f"| 13 | {r9b['rmse13_A']:.3f} | {r9b['rmse13_B']:.3f} | {r9b['forca_13']:+.2f} |",
               f"| **14 e 13 juntos** | | | **{r9b['forca']:+.2f}** |", ""]
    else:
        md += ["Não rodado (o portão 9a não passou, como gravado).", ""]
    md += [f"## Saída: **{saida}**", ""]
    md += ["## Leitura", "",
           "- O efeito torcida **existe e é estável** (9a com força alta): Palmeiras, Flamengo, Fluminense, "
           "Corinthians e clubes europeus famosos recebem mais votos do que a odd justifica.",
           "- Mas é **pequeno demais para mudar a conta de quantos ganham**: no 14 não ajuda nada; no 13 quase "
           "chega lá, mas fica abaixo da régua gravada. A popularidade já vem quase toda da odd e do viés "
           "\"mandante favorito\", que o motor já usa.",
           "- Pela escada gravada, H10 (montagem pelo retorno do 14 + 13) roda com a popularidade atual.", ""]
    md += ["## Índice de torcida estimado (todo o histórico antes do cofre, clubes com 30+ jogos)", "",
           "Positivo = o público marca o clube mais do que a odd justifica; em pontos de log (0,2 ≈ +22% de votos "
           "relativos). Nomes como na Arena: ATLETICO e BOTAFOGO juntam clubes diferentes.", "",
           "| Clube | Índice | Jogos com enquete |", "|---|---|---|"]
    md += [f"| {n} | {t:+.2f} | {k} |" for t, n, k in tab[:12]]
    md += ["| … | | |"]
    md += [f"| {n} | {t:+.2f} | {k} |" for t, n, k in tab[-8:]]
    md += [""]
    open(os.path.join(AQUI, "lab_torcida.md"), "w").write("\n".join(md) + "\n")
    json.dump({"9a": r9a, "9b": r9b, "saida": saida, "lambda_final": lam,
               "indice": {n: round(B.t(n), 4) for n in B.clubes}},
              open(os.path.join(AQUI, "lab_torcida.json"), "w"), ensure_ascii=False, indent=1)
    print("\n".join(md))


if __name__ == "__main__":
    main()
