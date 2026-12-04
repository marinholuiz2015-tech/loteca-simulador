"""
H4 — loterias externas (Svenska Spel) como banco de prova das regras de rateio.
Pré-registro: motor/pre_registro.md (seção H4). Dados: coleta/dados/svenska_rodadas.jsonl (coleta/svenska.py).

H4a  viés do público (distribuição oficial) × chance das odds, por tipo de resultado
H4b  modelo de ganhadores (análogo ao M3), calibração no tempo
H4c  1.296 linhas: máxima chance × intermediária (H3d) × redução "contra o público", retorno realizado
H4d  escolher a rodada pelo retorno esperado funciona?
Saída: motor/lab_externas.md
"""
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
from calibracao import sem_margem  # noqa: E402

ARQ = os.path.join(REPO, "coleta", "dados", "svenska_rodadas.jsonl")
N = 13
K = 1296
INICIO, BLOCO = 120, 40
PISO = 0.80
BETAS = [round(0.05 * i, 2) for i in range(1, 21)]
FAIXAS = ("13", "12", "11", "10")
rng = np.random.default_rng(20261204)


def carregar():
    rod = []
    for l in open(ARQ, encoding="utf-8"):
        x = json.loads(l)
        P = np.array([sem_margem(j["odds"]) for j in x["jogos"]], float)
        Q = np.array([j["publico"] for j in x["jogos"]], float)
        Q = np.clip(Q / Q.sum(1, keepdims=True), 0.005, 1)
        Q = Q / Q.sum(1, keepdims=True)
        x.update(P=P, Q=Q, r=["1X2".index(j["res"]) for j in x["jogos"]])
        rod.append(x)
    rod.sort(key=lambda x: x["fechamento"])
    return rod


# ---------------------------------------------------------------- universo 3^13
def universo(M):
    v = np.zeros(1)
    for i in range(N):
        v = (v[:, None] + np.log(M[i])[None, :]).ravel()
    return v


def contagem(ind):
    """ind: lista de 13 vetores (3,) de 0/1 -> soma no universo (int8)."""
    v = np.zeros(1, np.int8)
    for i in range(N):
        v = (v[:, None] + np.asarray(ind[i], np.int8)[None, :]).ravel()
    return v


def indice(r):
    k = 0
    for d in r:
        k = k * 3 + d
    return k


def vizinhos(M, r):
    base = sum(math.log(M[i][r[i]]) for i in range(N))
    return math.log(sum(math.exp(base - math.log(M[i][r[i]]) + math.log(M[i][k]))
                        for i in range(N) for k in range(3) if k != r[i]))


# ---------------------------------------------------------------- H4a
def vies(rod):
    def medir(rs, tipo):
        d = defaultdict(list)
        for x in rs:
            for p, q in zip(x["P"], x["Q"]):
                f, a = int(np.argmax(p)), int(np.argmin(p))
                k = {"fav_casa": 0 if f == 0 else None, "fav_fora": 2 if f == 2 else None, "empate": 1, "azarao": a}[tipo]
                if k is not None:
                    d[(x["produto"], x["rodada"])].append(q[k] - p[k])
        v = np.concatenate([np.array(a) for a in d.values()])
        m = v.mean()
        ep = math.sqrt(sum((sum(a) - m * len(a)) ** 2 for a in d.values())) / len(v)
        return len(v), m, m / ep
    t = [rod[i * len(rod) // 3:(i + 1) * len(rod) // 3] for i in range(3)]
    return {k: (medir(rod, k), [medir(p, k) for p in t]) for k in ("fav_casa", "fav_fora", "empate", "azarao")}


# ---------------------------------------------------------------- H4b
def linhas_treino(x):
    la = math.log(x["vendas"] / x["preco"])
    pr = 1.0 if x["produto"] == "stryktipset" else 0.0
    lp = sum(math.log(x["P"][i][x["r"][i]]) for i in range(N))
    lq = sum(math.log(x["Q"][i][x["r"][i]]) for i in range(N))
    lp12, lq12 = vizinhos(x["P"], x["r"]), vizinhos(x["Q"], x["r"])
    F = x["faixas"]
    return [(vetor(0, la, lq, lp, pr), math.log(F["13"][0] + 0.5)),
            (vetor(1, la, lq12, lp12, pr), math.log(F.get("12", [0])[0] + 0.5))]


def vetor(f12, la, lq, lp, pr):
    return [1.0, f12, la, lq, lp, lq * lq, pr, pr * lq, f12 * lq]


def prever(c, la, LQ, LP, pr):
    return c[0] + c[2] * la + c[3] * LQ + c[4] * LP + c[5] * LQ * LQ + c[6] * pr + c[7] * pr * LQ


def fracoes(treino):
    """fração mediana da arrecadação paga por faixa (por produto), nas rodadas com ganhador."""
    out = {}
    for prod in ("stryktipset", "europatipset"):
        for f in FAIXAS:
            v = [x["faixas"][f][0] * x["faixas"][f][1] / x["vendas"] for x in treino
                 if x["produto"] == prod and f in x["faixas"] and x["faixas"][f][0] > 0 and x["vendas"]]
            out[(prod, f)] = float(np.median(v)) if v else 0.0
    return out


def premio(x, fr, f, n):
    """prêmio total de n linhas que acertam a faixa f, entrando como mais ganhadores."""
    if n == 0:
        return 0.0
    w, a = x["faixas"].get(f, [0, 0.0])
    pool = w * a if w > 0 else fr[(x["produto"], f)] * x["vendas"]
    return n * pool / (w + n)


# ---------------------------------------------------------------- main
def main():
    rod = carregar()
    va = vies(rod)
    linhas, calib = [], []
    for b in range(INICIO, len(rod), BLOCO):
        treino = rod[:b]
        T = [l for x in treino for l in linhas_treino(x)]
        coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
        fr = fracoes(treino)
        for x in rod[b:b + BLOCO]:
            LP, LQ = universo(x["P"]), universo(x["Q"])
            pr = 1.0 if x["produto"] == "stryktipset" else 0.0
            la = math.log(x["vendas"] / x["preco"])
            W = np.exp(prever(coef, la, LQ, LP, pr))     # previsto de ganhadores + 0,5
            ri = indice(x["r"])
            calib.append((float(LQ[ri]), math.log(W[ri]), math.log(x["faixas"]["13"][0] + 0.5)))
            p = np.exp(LP)
            erros = contagem([[0 if k == x["r"][i] else 1 for k in range(3)] for i in range(N)])
            favq = [int(np.argmax(q)) for q in x["Q"]]
            contra = contagem([[0 if k == favq[i] else 1 for k in range(3)] for i in range(N)])
            chance = np.argpartition(-LP, K)[:K]
            p13 = p[chance].sum()
            inter, beta = chance, 0.0
            for bt in BETAS:
                s = np.argpartition(-(LP - bt * np.log(W + 0.5)), K)[:K]
                if p[s].sum() >= PISO * p13:
                    inter, beta = s, bt
                else:
                    break
            sueca, m = chance, 0
            for mm in range(1, N + 1):
                ok = contra >= mm
                if ok.sum() < K:
                    break
                s = np.argpartition(-np.where(ok, LP, -np.inf), K)[:K]
                if p[s].sum() >= PISO * p13:
                    sueca, m = s, mm
                else:
                    break
            pool13 = fr[(x["produto"], "13")] * x["vendas"]
            item = {"rod": (x["produto"], x["rodada"]), "prod": x["produto"], "beta": beta, "m": m}
            for nome, s in (("chance", chance), ("inter", inter), ("sueca", sueca)):
                e = erros[s]
                hits = {f: int((e == 13 - int(f)).sum()) for f in FAIXAS}
                ev = float((p[s] * pool13 / (W[s] + 0.5)).sum()) / K
                item[nome] = {"p13": float(p[s].sum()), "ev": ev, "hits": hits,
                              "premio": sum(premio(x, fr, f, hits[f]) for f in FAIXAS),
                              "w13": float(np.median(W[s]))}
            linhas.append(item)
        print("bloco", b, len(linhas), flush=True)
    relatorio(rod, va, calib, linhas)


def boot(v):
    v = np.asarray(v)
    bs = [rng.choice(v, len(v)).mean() for _ in range(5000)]
    return v.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)


def pct(x):
    return f"{x:+.1%}".replace(".", ",")


def relatorio(rod, va, calib, L):
    n = len(L)
    ns = sum(1 for x in L if x["prod"] == "stryktipset")
    md = ["# H4 — loterias externas (Svenska Spel) como banco de prova", "",
          f"Pré-registro: `motor/pre_registro.md` (H4). Rodadas com odds, público oficial, resultado e rateio: {len(rod)} "
          f"({sum(1 for x in rod if x['produto'] == 'stryktipset')} Stryktipset, "
          f"{sum(1 for x in rod if x['produto'] == 'europatipset')} Europatipset). Testadas no tempo: {n} ({ns} Stryktipset).", "",
          "## H4a — o que o público marca × a chance das odds (pontos percentuais)", "",
          "| Resultado | Jogos | Público − chance | z | 1º terço | 2º terço | 3º terço | Loteca (H3a) |",
          "|---|---|---|---|---|---|---|---|"]
    lot = {"fav_casa": "+6,5", "fav_fora": "+0,7", "empate": "+1,4", "azarao": "−3,1"}
    rot = {"fav_casa": "Favorito mandante vence", "fav_fora": "Favorito visitante vence", "empate": "Empate", "azarao": "Azarão vence"}
    estavel = {}
    for k, (g, t) in va.items():
        estavel[k] = abs(g[2]) > 3 and len({np.sign(z[1]) for z in t}) == 1
        md.append(f"| {rot[k]} | {g[0]} | {g[1] * 100:+.1f} | {g[2]:+.1f} | " + " | ".join(f"{z[1] * 100:+.1f}" for z in t)
                  + f" | {lot[k]} |")
    replica = estavel["fav_casa"] and va["fav_casa"][0][1] > 0 and estavel["azarao"] and va["azarao"][0][1] < 0
    md += ["", f"**H4a: {'VALE — o mesmo padrão da Loteca' if replica else 'não replica a Loteca'}.**", ""]

    cal = sorted(calib)
    md += ["## H4b — ganhadores do 13 previstos × reais (resíduo médio do log, IC 95%)", "",
           "| Popularidade do resultado | Rodadas | Resíduo |", "|---|---|---|"]
    ok_cal = True
    for i, nome in enumerate(("baixa (zebras)", "média", "alta (favoritos)")):
        parte = cal[i * len(cal) // 3:(i + 1) * len(cal) // 3]
        r = np.array([y - yh for _, yh, y in parte])
        e = 1.96 * r.std(ddof=1) / math.sqrt(len(r))
        ok_cal = ok_cal and abs(r.mean()) <= e
        md.append(f"| {nome} | {len(r)} | {r.mean():+.2f} ± {e:.2f} |")
    md += ["", f"**H4b: {'calibrado' if ok_cal else 'NÃO calibrado'} nas três faixas.**", ""]

    md += ["## H4c — 1.296 linhas por rodada, mesmo dinheiro", "",
           f"Intermediária: β médio {np.mean([x['beta'] for x in L]):.2f}. Redução contra o público: m médio "
           f"{np.mean([x['m'] for x in L]):.1f} resultados fora do favorito do público por linha.", "",
           "| Montagem | Chance de 13 média | 13 feitos (esperados) | Linhas com 12 | com 11 | com 10 | Ganhadores do 13 previstos (mediana) | Retorno esperado do 13 | Retorno realizado |",
           "|---|---|---|---|---|---|---|---|---|"]
    nomes = (("chance", "Máxima chance"), ("inter", "Intermediária (H3d)"), ("sueca", "Redução contra o público"))
    for k, r in nomes:
        s = lambda c: sum(x[k][c] for x in L)  # noqa: E731
        h = lambda f: sum(x[k]["hits"][f] for x in L)  # noqa: E731
        md.append(f"| {r} | {s('p13') / n:.2%} | {h('13')} ({s('p13'):.1f}) | {h('12')} | {h('11')} | {h('10')} | "
                  f"{np.median([x[k]['w13'] for x in L]):,.0f} | {s('ev') / n:.0%} | {s('premio') / (K * n):.0%} |".replace(",", "X").replace(".", ",").replace("X", "."))
    md += ["", "Diferença de retorno realizado por rodada (intervalo de 95% por bootstrap de rodadas):", "",
           "| Comparação | Todas | Stryktipset | Europatipset | Sem as 5 rodadas de maior prêmio |", "|---|---|---|---|---|"]
    venc = {}
    top = set(sorted(range(n), key=lambda i: -max(L[i][k]["premio"] for k, _ in nomes))[:5])
    for k, r in nomes[1:]:
        cel = []
        for filtro in (lambda i: True, lambda i: L[i]["prod"] == "stryktipset", lambda i: L[i]["prod"] == "europatipset",
                       lambda i: i not in top):
            d = [(L[i][k]["premio"] - L[i]["chance"]["premio"]) / K for i in range(n) if filtro(i)]
            m, lo, hi = boot(d)
            cel.append(f"{pct(m)} ({pct(lo)} a {pct(hi)})")
            if len(cel) == 1:
                venc[k] = lo > 0
        md.append(f"| {r} − máxima | " + " | ".join(cel) + " |")
    d = [(x["sueca"]["premio"] - x["inter"]["premio"]) / K for x in L]
    m, lo, hi = boot(d)
    sueca_melhor = lo > 0
    md += [f"| Redução contra o público − intermediária | {pct(m)} ({pct(lo)} a {pct(hi)}) | | | |", ""]

    ev = np.array([x["inter"]["ev"] for x in L])
    real = np.array([x["inter"]["premio"] / K for x in L])
    q3 = np.quantile(ev, 0.75)
    cima, baixo = real[ev >= q3], real[ev < q3]
    bs = [rng.choice(cima, len(cima)).mean() - rng.choice(baixo, len(baixo)).mean() for _ in range(5000)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    escolhe = lo > 0
    incl = np.polyfit(ev, real, 1)[0]
    md += ["## H4d — escolher a rodada pelo retorno esperado (intermediária)", "",
           "| Rodadas | Quantas | Retorno esperado médio | Retorno realizado |", "|---|---|---|---|",
           f"| Quartil de maior retorno esperado | {len(cima)} | {ev[ev >= q3].mean():.0%} | {cima.mean():.0%} |",
           f"| Outras | {len(baixo)} | {ev[ev < q3].mean():.0%} | {baixo.mean():.0%} |", "",
           f"Diferença (cima − outras): {pct(cima.mean() - baixo.mean())}, IC 95% {pct(lo)} a {pct(hi)}. "
           f"Inclinação realizado × esperado: {incl:.2f} (1 = promete o que entrega).", "",
           "## Veredito (critérios pré-registrados)", "",
           f"- H4a, viés do público igual ao da Loteca: {'sim' if replica else 'não'}",
           f"- H4b, modelo de ganhadores calibrado: {'sim' if ok_cal else 'não'}",
           f"- H4c, intermediária ganha da máxima chance: {'sim' if venc['inter'] else 'não'}",
           f"- H4c, redução contra o público ganha da máxima chance: {'sim' if venc['sueca'] else 'não'}",
           f"- H4c, redução contra o público ganha da intermediária: {'sim' if sueca_melhor else 'não'}",
           f"- H4d, escolher a rodada pelo retorno esperado funciona: {'sim' if escolhe else 'não'}", ""]
    open(os.path.join(AQUI, "lab_externas.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"replica": bool(replica), "calibrado": bool(ok_cal), "inter": bool(venc["inter"]),
               "sueca": bool(venc["sueca"]), "sueca_melhor": bool(sueca_melhor), "escolhe": bool(escolhe)},
              open(os.path.join(AQUI, "lab_externas.json"), "w"))
    print("\n".join(md))


if __name__ == "__main__":
    main()
