"""
Fase 2 — a forma mais assertiva de jogar: QUANDO, QUANTO e O QUE jogar, e a meta do Luiz (prêmio frequente /
mais de R$ 5.000 por mês). Pré-registro: motor/pre_registro.md (seção Fase 2).

Parte 1 (pesada, gravada em motor/saida/lab_regra_cache.npz): para cada concurso de teste (1000–1284) e cada
montagem × valor, o prêmio REALIZADO (rateio oficial) e 2.000 prêmios SORTEADOS pelo modelo (resultados tirados
das probabilidades calibradas; ganhadores do 14 e do 13 pelo modelo M3; IR de 30% acima da isenção).
Parte 2: as regras A–F e a pergunta 6, com as medidas pré-registradas. Saída: motor/lab_regra.md

Uso: python motor/lab_regra.py [--refazer]
"""
import itertools
import math
import os
import sys
from collections import defaultdict

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import camada3 as c3  # noqa: E402
import lab_rateio as h3  # noqa: E402
import lab_rateio_h3d as h3d  # noqa: E402

CACHE = os.path.join(AQUI, "saida", "lab_regra_cache.npz")
INICIO = 1000
VALORES = [200, 1000, 2592, 10368, 51840]
CONFIGS = [("chance", v) for v in VALORES] + [("moderado", v) for v in VALORES] + [("644", 2592)]
N_SIM = 2000
BETAS = [round(0.1 * i, 1) for i in range(11)]
POTV = np.array(h3.POTV)
rng = np.random.default_rng(20261204)


# ------------------------------------------------------------------ dados
def massa_vetorizada(pares):
    """mesmo modelo da camada 2 (q ~ p^k · e^viés), ajuste vetorizado."""
    P = np.array([p for p, _ in pares])
    Q = np.array([q for _, q in pares])
    melhor = None
    for k in np.arange(0.8, 2.01, 0.05):
        lp = k * np.log(P)
        for b1 in np.arange(-0.3, 0.31, 0.05):
            for b2 in np.arange(-0.5, 0.11, 0.05):
                z = lp + np.array([b1, 0.0, b2])
                z = np.exp(z - z.max(1, keepdims=True))
                z /= z.sum(1, keepdims=True)
                v = float((Q * np.log(z)).sum())
                if melhor is None or v > melhor[0]:
                    melhor = (v, (float(k), float(b1), float(b2)))
    return melhor[1]


def carregar():
    odds, massa, rat = c2.odds_por_concurso(), c2.massa_por_concurso(), c2.rateio()
    pares = [(np.asarray(c2.prob_mercado(odds[c][j]), float), np.asarray(q, float))
             for c in massa if c < INICIO for j, q in massa[c].items() if j in odds.get(c, {})]
    prm = massa_vetorizada(pares)
    conc = []
    for c in sorted(odds):
        if len(odds[c]) != 14 or c not in rat or (c - 1) not in rat or rat[c].get("arrecadacao", 0) <= 0:
            continue
        res = [odds[c][j].get("resultado") for j in range(1, 15)]
        if any(x not in ("1", "X", "2") for x in res):
            continue
        ant = rat[c - 1]
        pool = max(ant.get("estimado_proximo") or 0, ant.get("acumulado_proximo") or 0)
        if pool <= 0 or not ant.get("arrecadacao"):
            continue
        P = np.array([c2.prob_mercado(odds[c][j]) for j in range(1, 15)])
        enq = len(massa.get(c, {})) == 14
        Q = np.array([massa[c][j] for j in range(1, 15)]) if enq else np.array([c2.massa_estimada(p, prm) for p in P])
        conc.append({"c": c, "P": P, "Q": np.clip(Q, 1e-3, 1), "enquete": enq, "r": ["1X2".index(x) for x in res],
                     "R": rat[c], "pool_prev": pool, "apostas": rat[c]["arrecadacao"] / c2.PRECO,
                     "apostas_prev": ant["arrecadacao"] / c2.PRECO, "arrec_prev": ant["arrecadacao"],
                     "dificuldade": float(sum(1 - p.max() for p in P)), "grade_odds": odds[c]})
    return conc, prm


# ------------------------------------------------------------------ parte 1
def vizinhos(idx, dig):
    """índices das 28 combinações a 1 erro (idx: vetor de índices; dig: dígitos, shape (n, 14))."""
    out = []
    for i in range(14):
        for k in (1, 2):
            nd = (dig[:, i] + k) % 3
            out.append(idx + (nd - dig[:, i]) * POTV[i])
    return np.stack(out, 1)


def digitos(idx):
    return np.stack([(idx // POTV[i]) % 3 for i in range(14)], 1)


def calcular(conc):
    enq = [x for x in conc if x["enquete"]]
    teste = [x for x in conc if x["c"] >= INICIO]
    s13 = {}
    out = {"c": [], "realizado": [], "sims": [], "custo": [], "ev": [], "p14": [], "dificuldade": [], "pool": [], "enquete": []}
    coef = None
    for n, x in enumerate(teste):
        if n % 20 == 0:  # reaprende o M3 e a fatia do 13 a cada 20 concursos, só com o passado
            T = [l for y in enq if y["c"] < x["c"] for l in h3d.linhas_m3(y)]
            coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
            fr = [y["R"]["pool_13"] / y["R"]["arrecadacao"] for y in conc if y["c"] < x["c"] and y["R"]["pool_13"] > 0]
            s13 = float(np.median(fr))
        LP, LQ = h3.universo(x["P"]), h3.universo(x["Q"])
        la, lpool = math.log(x["apostas_prev"]), math.log(x["pool_prev"])
        z14 = h3d.prever_m3(coef, la, LQ, LP, lpool)
        W14 = np.maximum(np.exp(z14) - 0.5, 0.0)
        pr = np.exp(LP)
        pool13 = s13 * x["arrec_prev"]
        R = x["R"]
        p14_real = float(c3.liquido(R["pool_14"] / (R["ganhadores_14"] + 1)))
        p13_real = float(c3.liquido(R["pool_13"] / (R["ganhadores_13"] + 1))) if R["pool_13"] > 0 else 0.0
        ri = int(sum(x["r"][i] * POTV[i] for i in range(14)))
        viz_r = vizinhos(np.array([ri]), digitos(np.array([ri])))[0]
        # resultados sorteados pelo modelo (mesmos para todas as montagens)
        cum = np.cumsum(x["P"], 1)
        u = rng.random((N_SIM, 14))
        dig = (u[:, :, None] > cum[None, :, :]).sum(2).clip(0, 2)
        idx = (dig * POTV).sum(1)
        vz = vizinhos(idx, dig)
        lq13 = np.log(np.exp(LQ[vz]).sum(1))
        lp13 = np.log(np.exp(LP[vz]).sum(1))
        z13 = (coef[0] + coef[1] + coef[2] * la + coef[3] * lq13 + coef[4] * lp13 + coef[5] * lq13 ** 2 + coef[6] * lpool
               + coef[7] * lpool * lq13 + coef[8] * lq13)
        W13 = np.maximum(np.exp(z13) - 0.5, 0.0)
        pz14 = c3.liquido(x["pool_prev"] / (W14[idx] + 1.0))
        pz13 = c3.liquido(pool13 / (W13 + 1.0))
        chance_set = {}
        linha_r, linha_s, linha_c, linha_ev, linha_p = [], [], [], [], []
        for mont, v in CONFIGS:
            K = v // c2.PRECO
            if mont == "chance":
                S = np.argpartition(-LP, K)[:K]
                chance_set[v] = S
            elif mont == "moderado":
                base = chance_set[v]
                piso = 0.8 * pr[base].sum()
                S = base
                for bt in BETAS[1:]:
                    s = np.argpartition(-(LP - bt * np.log(W14 + 1.0)), K)[:K]
                    if pr[s].sum() < piso:
                        break
                    S = s
            else:  # cartela 6+4+4 pelas odds da época
                sel = c2.cartela(x["P"], 4, 4)
                S = np.array([sum(d[i] * POTV[i] for i in range(14)) for d in itertools.product(*sel)])
            mask = np.zeros(len(LP), bool)
            mask[S] = True
            real = float(mask[ri]) * p14_real + float(mask[viz_r].sum()) * p13_real
            sims = mask[idx] * pz14 + mask[vz].sum(1) * pz13
            linha_r.append(real)
            linha_s.append(sims.astype(np.float32))
            linha_c.append(v)
            linha_ev.append(float(sims.mean()) / v)
            linha_p.append(float(pr[S].sum()))
        out["c"].append(x["c"])
        out["realizado"].append(linha_r)
        out["sims"].append(linha_s)
        out["custo"].append(linha_c)
        out["ev"].append(linha_ev)
        out["p14"].append(linha_p)
        out["dificuldade"].append(x["dificuldade"])
        out["pool"].append(x["pool_prev"])
        out["enquete"].append(x["enquete"])
        if n % 10 == 0:
            print(f"  {n + 1}/{len(teste)} concurso {x['c']}", flush=True)
    np.savez_compressed(CACHE, c=np.array(out["c"]), realizado=np.array(out["realizado"]), sims=np.array(out["sims"]),
                        custo=np.array(out["custo"]), ev=np.array(out["ev"]), p14=np.array(out["p14"]),
                        dificuldade=np.array(out["dificuldade"]), pool=np.array(out["pool"]), enquete=np.array(out["enquete"]))


# ------------------------------------------------------------------ parte 2
def kelly(W0, ks, cfg_ev_ok, sims, custo):
    """valor/montagem que maximiza E[log(cofrinho)], só entre as que cabem no cofrinho."""
    melhor, g0 = None, math.log(max(W0, 1.0))
    for k in ks:
        v = custo[k]
        if v > W0:
            continue
        g = float(np.mean(np.log(np.maximum(W0 - v + sims[k], 1.0))))
        if g > g0 + 1e-12 and (melhor is None or g > melhor[0]):
            melhor = (g, k)
    return None if melhor is None else melhor[1]


def regras(D):
    nC = len(D["c"])
    idx = {cfg: i for i, cfg in enumerate(CONFIGS)}
    i200c, i2592m, i644 = idx[("chance", 200)], idx[("moderado", 2592)], idx[("644", 2592)]
    def fixa(i):
        return [(i,) for _ in range(nC)]
    escolhas = {
        "A. Não jogar": [() for _ in range(nC)],
        "B. R$ 200 toda semana, máxima chance": fixa(i200c),
        "C. R$ 2.592 toda semana, cartela 6+4+4": fixa(i644),
        "D. Seletiva: R$ 2.592 valor moderado só com retorno esperado ≥ 100%":
            [((i2592m,) if D["ev"][t][i2592m] >= 1.0 else ()) for t in range(nC)],
    }
    # E: seletiva + R$ 50 de máxima chance nas outras semanas (R$ 50 = 25 combinações: aproximado por 1/4 do R$ 200)
    escolhas["E. Seletiva + R$ 50 de máxima chance nas outras semanas"] = [
        ((i2592m,) if D["ev"][t][i2592m] >= 1.0 else ("min50",)) for t in range(nC)]
    return escolhas, idx


def medir(D, escolha, sequencial=None):
    nC = len(D["c"])
    gasto = rec = 0.0
    semanas_jogadas = semanas_premio = 0
    por_semana = []
    for t in range(nC):
        g = r = 0.0
        for k in escolha[t]:
            if k == "min50":
                k2 = CONFIGS.index(("chance", 200))
                g += 50
                r += D["realizado"][t][k2] * 0.25
            else:
                g += D["custo"][t][k]
                r += D["realizado"][t][k]
        gasto += g
        rec += r
        semanas_jogadas += g > 0
        semanas_premio += r > 0
        por_semana.append((g, r))
    meses = [sum(r for _, r in por_semana[i:i + 4]) for i in range(0, nC - 3, 4)]
    custo_mes = [sum(g for g, _ in por_semana[i:i + 4]) for i in range(0, nC - 3, 4)]
    liq = np.array([r - g for g, r in por_semana])
    boot = [rng.choice(liq, len(liq)).sum() for _ in range(3000)]
    return {"jogadas": semanas_jogadas, "gasto": gasto, "recebido": rec, "retorno": rec / gasto if gasto else None,
            "semanas_premio": semanas_premio / nC, "meses_5k": float(np.mean([m > 5000 for m in meses])),
            "mediana_mes": float(np.median(meses)), "maior_mes": float(max(meses)), "custo_mes": float(np.mean(custo_mes)),
            "saldo_ic": np.percentile(boot, [2.5, 97.5])}


def modelo_ano(D, escolha_fn, anos=4000):
    """Monte Carlo: 52 concursos sorteados do teste, prêmio sorteado da distribuição do modelo."""
    nC = len(D["c"])
    saldos, meses5, sem_premio = [], [], []
    for _ in range(anos):
        ts = rng.integers(0, nC, 52)
        sem = []
        for t in ts:
            g = r = 0.0
            for k in escolha_fn(t):
                j = rng.integers(0, N_SIM)
                if k == "min50":
                    k2 = CONFIGS.index(("chance", 200))
                    g += 50
                    r += float(D["sims"][t][k2][j]) * 0.25
                else:
                    g += D["custo"][t][k]
                    r += float(D["sims"][t][k][j])
            sem.append((g, r))
        saldos.append(sum(r - g for g, r in sem))
        ms = [sum(r for _, r in sem[i:i + 4]) for i in range(0, 52, 4)]
        meses5.append(np.mean([m > 5000 for m in ms]))
        sem_premio.append(np.mean([r > 0 for _, r in sem]))
    s = np.array(saldos)
    return {"p_lucro": float((s > 0).mean()), "pior5": float(np.percentile(s, 5)), "mediana": float(np.median(s)),
            "media": float(s.mean()), "melhor5": float(np.percentile(s, 95)),
            "meses_5k": float(np.mean(meses5)), "semanas_premio": float(np.mean(sem_premio))}


def kelly_realizado(D, fracao):
    """F: cofrinho recebe R$ 200 por semana; Kelly escolhe valor e montagem (cofrinho/fração para Kelly fracionado)."""
    nC = len(D["c"])
    W = 0.0
    escolha = []
    ks = [i for i, (m, _) in enumerate(CONFIGS) if m != "644"]
    for t in range(nC):
        W += 200
        k = kelly(W * fracao, ks, None, D["sims"][t], D["custo"][t])
        escolha.append((k,) if k is not None else ())
        if k is not None:
            W += D["realizado"][t][k] - D["custo"][t][k]
    return escolha


def meta_custo(D):
    """pergunta 6: % de meses acima de R$ 5.000 (modelo) por valor fixo semanal, por montagem."""
    out = {}
    for mont in ("chance", "moderado"):
        for v in VALORES:
            k = CONFIGS.index((mont, v))
            r = modelo_ano(D, lambda t, k=k: (k,), anos=1500)
            out[(mont, v)] = r
    return out


def ret_txt(r):
    return "—" if r is None else f"{r:.0%}"


def brl(v):
    s = f"{abs(v):,.0f}".replace(",", ".")
    return ("−" if v < 0 else "") + "R$ " + s


def exportar(D, escolhas):
    """resultado por concurso de cada regra (para o gráfico de saldo acumulado do painel novo)."""
    import json
    out = {"concursos": [int(c) for c in D["c"]], "boa": [bool(x) for x in D["ev"][:, CONFIGS.index(("moderado", 2592))] >= 1.0],
           "regras": {}}
    for nome, esc in escolhas.items():
        custo, premio = [], []
        for t in range(len(D["c"])):
            g = r = 0.0
            for k in esc[t]:
                if k == "min50":
                    g += 50
                    r += float(D["realizado"][t][CONFIGS.index(("chance", 200))]) * 0.25
                else:
                    g += float(D["custo"][t][k])
                    r += float(D["realizado"][t][k])
            custo.append(round(g, 2))
            premio.append(round(r, 2))
        out["regras"][nome] = {"custo": custo, "premio": premio}
    json.dump(out, open(os.path.join(AQUI, "regra_historico.json"), "w", encoding="utf-8"), ensure_ascii=False)


def main():
    if "--refazer" in sys.argv or not os.path.exists(CACHE):
        conc, _ = carregar()
        calcular(conc)
    Z = np.load(CACHE)
    D = {k: Z[k] for k in Z.files}
    nC = len(D["c"])
    escolhas, idx = regras(D)
    escolhas["F1. Kelly cheio com cofrinho de R$ 200/semana"] = kelly_realizado(D, 1.0)
    escolhas["F2. Kelly 1/4 com cofrinho de R$ 200/semana"] = kelly_realizado(D, 0.25)
    exportar(D, escolhas)
    md = ["# Fase 2 — a forma mais assertiva de jogar e a meta do Luiz", "",
          f"Pré-registro: `motor/pre_registro.md` (Fase 2). {nC} concursos de teste ({D['c'][0]}–{D['c'][-1]}), tudo aprendido só "
          f"com o passado; {int(D['enquete'].sum())} com enquete do público (os outros com o modelo da massa). Prêmios líquidos "
          "de IR, entrando como mais um ganhador.", "",
          "## 1. Quando o modelo vê retorno esperado ≥ 100% (valor moderado, R$ 2.592)", ""]
    ev = D["ev"][:, idx[("moderado", 2592)]]
    boas = ev >= 1.0
    md += [f"Semanas com retorno esperado ≥ 100%: **{int(boas.sum())} de {nC}** ({boas.mean():.1%}, ~{52 * boas.mean():.1f} por ano). "
           f"Prêmio estimado mediano nessas semanas: {brl(float(np.median(D['pool'][boas])) if boas.any() else 0)} "
           f"(nas outras: {brl(float(np.median(D['pool'][~boas])))}); dificuldade mediana da grade "
           f"{float(np.median(D['dificuldade'][boas])) if boas.any() else 0:.2f} × {float(np.median(D['dificuldade'][~boas])):.2f} derrotas esperadas do favorito.", "",
           "Retorno esperado pelo modelo, por montagem e valor (média das semanas):", "",
           "| Valor | Máxima chance | Valor moderado | Chance de 14: máx. × moderado |", "|---|---|---|---|"]
    for v in VALORES:
        a, b = idx[("chance", v)], idx[("moderado", v)]
        md.append(f"| {brl(v)} | {D['ev'][:, a].mean():.0%} | {D['ev'][:, b].mean():.0%} | {D['p14'][:, a].mean():.2%} × {D['p14'][:, b].mean():.2%} |")
    md += ["", f"Cartela 6+4+4: {D['ev'][:, idx[('644', 2592)]].mean():.0%} de retorno esperado.", "",
           "## 2. As regras no histórico (realizado, rateio oficial)", "",
           "| Regra | Semanas jogadas | Gasto | Recebido | Retorno | Semanas com prêmio | Meses > R$ 5 mil | Mês típico | Maior mês | Custo por mês | Saldo (IC 95%) |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    # calibração do retorno: esperado pelo modelo × realizado, por montagem e nas semanas escolhidas
    cal = ["", "## 1b. Calibração do retorno (esperado pelo modelo × realizado no rateio oficial)", "",
           "| Montagem | Semanas | Esperado | Realizado | Semanas com prêmio ≥ R$ 1 mil |", "|---|---|---|---|---|"]
    for rot, k, sel in (("Máxima chance R$ 200", idx[("chance", 200)], np.ones(nC, bool)),
                        ("Máxima chance R$ 2.592", idx[("chance", 2592)], np.ones(nC, bool)),
                        ("Valor moderado R$ 2.592", idx[("moderado", 2592)], np.ones(nC, bool)),
                        ("Cartela 6+4+4", idx[("644", 2592)], np.ones(nC, bool)),
                        ("Valor moderado R$ 2.592, só semanas com esperado ≥ 100%", idx[("moderado", 2592)], boas)):
        esp = float((D["ev"][sel, k] * D["custo"][sel, k]).sum())
        real = float(D["realizado"][sel, k].sum())
        cal.append(f"| {rot} | {int(sel.sum())} | {brl(esp)} | {brl(real)} | {int((D['realizado'][sel, k] >= 1000).sum())} |")
    i2 = md.index("## 2. As regras no histórico (realizado, rateio oficial)") - 1
    md[i2:i2] = cal
    resultados = {}
    for nome, esc in escolhas.items():
        m = medir(D, esc)
        resultados[nome] = m
        md.append(f"| {nome} | {m['jogadas']} | {brl(m['gasto'])} | {brl(m['recebido'])} | "
                  f"{ret_txt(m['retorno'])} | "
                  f"{m['semanas_premio']:.0%} | {m['meses_5k']:.0%} | {brl(m['mediana_mes'])} | {brl(m['maior_mes'])} | {brl(m['custo_mes'])} | "
                  f"{brl(m['saldo_ic'][0])} a {brl(m['saldo_ic'][1])} |")
    md += ["", "## 3. Um ano de jogo pelo modelo (Monte Carlo, 4.000 anos de 52 concursos)", "",
           "| Regra | Chance de lucro no ano | Saldo médio | Saldo mediano | Pior 5% | Melhor 5% | Meses > R$ 5 mil | Semanas com prêmio |", "|---|---|---|---|---|---|---|---|"]
    fixas = {k: v for k, v in escolhas.items() if not k.startswith("F")}
    for nome, esc in fixas.items():
        if nome.startswith("A."):
            continue
        if nome.startswith("D.") or nome.startswith("E."):
            fn = (lambda t, nome=nome: ((idx[("moderado", 2592)],) if D["ev"][t][idx[("moderado", 2592)]] >= 1.0 else
                                       (("min50",) if nome.startswith("E.") else ())))
        else:
            k0 = esc[0][0]
            fn = (lambda t, k0=k0: (k0,))
        r = modelo_ano(D, fn)
        md.append(f"| {nome} | {r['p_lucro']:.1%} | {brl(r['media'])} | {brl(r['mediana'])} | {brl(r['pior5'])} | {brl(r['melhor5'])} | {r['meses_5k']:.0%} | {r['semanas_premio']:.0%} |")
    md += ["", "## 4. Meta do Luiz: prêmio frequente ou mais de R$ 5.000 por mês (pergunta 6, pelo modelo)", "",
           "| Montagem | Valor por semana | Custo por mês | Meses > R$ 5 mil | Semanas com prêmio | Chance de lucro no ano | Saldo mediano no ano |",
           "|---|---|---|---|---|---|---|"]
    mc = meta_custo(D)
    for (mont, v), r in mc.items():
        md.append(f"| {'Máxima chance' if mont == 'chance' else 'Valor moderado'} | {brl(v)} | {brl(v * 4.33)} | {r['meses_5k']:.0%} | "
                  f"{r['semanas_premio']:.0%} | {r['p_lucro']:.0%} | {brl(r['mediana'])} |")
    def custo_para(alvo, mont):
        pts = [(v, mc[(mont, v)]["meses_5k"]) for v in VALORES]
        for (v1, a1), (v2, a2) in zip(pts, pts[1:]):
            if a1 < alvo <= a2:
                return v1 + (v2 - v1) * (alvo - a1) / (a2 - a1)
        return None if pts[-1][1] < alvo else pts[0][0]
    md += [""]
    for alvo in (0.5, 0.8):
        for mont, rot in (("chance", "máxima chance"), ("moderado", "valor moderado")):
            v = custo_para(alvo, mont)
            md.append(f"- {alvo:.0%} dos meses acima de R$ 5 mil, {rot}: " +
                      (f"~{brl(v)} por semana (~{brl(v * 4.33)} por mês)" if v else f"não chega nem com {brl(VALORES[-1])} por semana"))
    ating = [k for k, r in mc.items() if r["meses_5k"] >= 0.5 and r["p_lucro"] >= 0.5]
    md += ["", "**Meta atingida sem perder dinheiro em média?** " + ("sim: " + ", ".join(f"{m} {brl(v)}" for m, v in ating) if ating else
                                                                     "**não** — nenhuma regra chega a 50% dos meses acima de R$ 5 mil sem perder dinheiro na média."), ""]
    open(os.path.join(AQUI, "lab_regra.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
