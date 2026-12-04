"""
H3 — Rateio: o público é previsível? Vale montar o jogo pelo valor (chance × prêmio ÷ ganhadores)?
Pré-registro: motor/pre_registro.md (seção H3).

1. H3a — viés do público jogo a jogo (enquete Vovoteca × probabilidade do motor), estável nos três terços?
2. H3b — o público prevê os ganhadores do 14 e do 13 além do mercado? (modelos M0, M1, M2 no tempo)
3. H3c — fechamento por valor × por chance, R$ 2.592, universo completo de 3^14 combinações, no tempo.
Saída: motor/lab_rateio.md
"""
import math
import os
import sys
from collections import defaultdict

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import camada3 as c3  # noqa: E402

PRECO = c2.PRECO
BLOCO, INICIO_N = 20, 40       # teste no tempo: blocos de 20 concursos depois dos 40 primeiros
K = 2592 // PRECO              # combinações de R$ 2.592
POTV = [3 ** (13 - i) for i in range(14)]  # índice do vetor do universo (jogo 1 = dígito mais significativo)
rng = np.random.default_rng(20261203)


def carregar():
    odds, massa, rat = c2.odds_por_concurso(), c2.massa_por_concurso(), c2.rateio()
    jogos = []  # H3a: todo jogo com enquete e odds
    for c in sorted(massa):
        for j, q in massa[c].items():
            o = odds.get(c, {}).get(j)
            if not o or o.get("resultado") not in ("1", "X", "2"):
                continue
            jogos.append({"c": c, "p": np.asarray(c2.prob_mercado(o), float), "q": np.asarray(q, float)})
    conc = []
    for c in sorted(rat):
        if len(odds.get(c, {})) != 14 or len(massa.get(c, {})) != 14 or rat[c].get("arrecadacao", 0) <= 0:
            continue
        res = [odds[c][j]["resultado"] for j in range(1, 15)]
        if any(x not in ("1", "X", "2") for x in res):
            continue
        ant = rat.get(c - 1) or {}
        pool = max(ant.get("estimado_proximo") or 0, ant.get("acumulado_proximo") or 0)
        if pool <= 0 or not ant.get("arrecadacao"):
            continue
        conc.append({"c": c, "P": np.array([c2.prob_mercado(odds[c][j]) for j in range(1, 15)]),
                     "Q": np.clip(np.array([massa[c][j] for j in range(1, 15)]), 1e-3, 1),
                     "r": ["1X2".index(x) for x in res], "R": rat[c], "pool_prev": pool,
                     "apostas": rat[c]["arrecadacao"] / PRECO, "apostas_prev": ant["arrecadacao"] / PRECO})
    return jogos, conc


# ------------------------------------------------------------------ H3a
def vies(jogos):
    def bloco(js, tipo):
        d = defaultdict(list)
        for j in js:
            f, a = int(np.argmax(j["p"])), int(np.argmin(j["p"]))
            k = {"fav_casa": f if f == 0 else None, "fav_fora": f if f == 2 else None, "empate": 1, "azarao": a}[tipo]
            if k is None:
                continue
            d[j["c"]].append(j["q"][k] - j["p"][k])
        x = np.concatenate([np.array(v) for v in d.values()]) if d else np.array([])
        if not len(x):
            return None
        soma_c = np.array([sum(v) for v in d.values()])
        n_c = np.array([len(v) for v in d.values()])
        m = x.mean()
        ep = math.sqrt(((soma_c - m * n_c) ** 2).sum()) / len(x)
        return len(x), m, m / ep if ep else 0
    cs = sorted({j["c"] for j in jogos})
    terc = [set(cs[i * len(cs) // 3:(i + 1) * len(cs) // 3]) for i in range(3)]
    out = {}
    for tipo in ("fav_casa", "fav_fora", "empate", "azarao"):
        out[tipo] = (bloco(jogos, tipo), [bloco([j for j in jogos if j["c"] in t], tipo) for t in terc])
    return out


# ------------------------------------------------------------------ H3b
def vizinhos_lp(M, r):
    """log da soma de prob. das 28 combinações a 1 erro do resultado r."""
    base = sum(math.log(M[i][r[i]]) for i in range(14))
    s = 0.0
    for i in range(14):
        for k in range(3):
            if k != r[i]:
                s += math.exp(base - math.log(M[i][r[i]]) + math.log(M[i][k]))
    return math.log(s)


def features(x):
    lp = sum(math.log(x["P"][i][x["r"][i]]) for i in range(14))
    lq = sum(math.log(x["Q"][i][x["r"][i]]) for i in range(14))
    lpool = math.log(x["pool_prev"])
    lp13, lq13 = vizinhos_lp(x["P"], x["r"]), vizinhos_lp(x["Q"], x["r"])
    R = x["R"]
    y14 = math.log(R["ganhadores_14"] + 0.5) - math.log(x["apostas"])
    y13 = math.log(R["ganhadores_13"] + 0.5) - math.log(x["apostas"])
    return {"14": {"M0": [1, lp], "M1": [1, lp, lq], "M2": [1, lq, lp, lq * lq, lpool, lpool * lq], "y": y14},
            "13": {"M0": [1, lp13], "M1": [1, lp13, lq13], "M2": [1, lq13, lp13, lq13 * lq13, lpool, lpool * lq13], "y": y13}}


def ganhadores_no_tempo(conc):
    F = [features(x) for x in conc]
    err = {a: {m: [] for m in ("M0", "M1", "M2")} for a in ("14", "13")}
    for b in range(INICIO_N, len(conc), BLOCO):
        for a in ("14", "13"):
            for m in ("M0", "M1", "M2"):
                X = np.array([f[a][m] for f in F[:b]])
                Y = np.array([f[a]["y"] for f in F[:b]])
                coef = np.linalg.lstsq(X, Y, rcond=None)[0]
                for f in F[b:b + BLOCO]:
                    err[a][m].append(float(np.dot(coef, f[a][m]) - f[a]["y"]))
    out = {}
    for a in err:
        e0 = np.array(err[a]["M0"]) ** 2
        for m in ("M1", "M2"):
            e = np.array(err[a][m]) ** 2
            d = e0 - e
            out[(a, m)] = (len(d), math.sqrt(e0.mean()), math.sqrt(e.mean()), d.mean() / (d.std(ddof=1) / math.sqrt(len(d))))
    return out


# ------------------------------------------------------------------ H3c
def universo(M):
    v = np.zeros(1)
    for i in range(14):
        v = (v[:, None] + np.log(M[i])[None, :]).ravel()
    return v


def indice(r):
    return sum(r[i] * POTV[i] for i in range(14))


def viz_idx(r):
    out = []
    for i in range(14):
        for k in range(3):
            if k != r[i]:
                out.append(indice(r[:i] + [k] + r[i + 1:]))
    return out


def fechamento_no_tempo(conc):
    F = [features(x) for x in conc]
    linhas, calib = [], []
    for b in range(INICIO_N, len(conc), BLOCO):
        X = np.array([f["14"]["M2"] for f in F[:b]])
        Y = np.array([f["14"]["y"] for f in F[:b]])
        coef = np.linalg.lstsq(X, Y, rcond=None)[0]
        for x in conc[b:b + BLOCO]:
            LP, LQ = universo(x["P"]), universo(x["Q"])
            lpool = math.log(x["pool_prev"])
            z = coef[0] + coef[1] * LQ + coef[2] * LP + coef[3] * LQ * LQ + coef[4] * lpool + coef[5] * lpool * LQ
            W = np.exp(z) * x["apostas_prev"]
            pr = np.exp(LP)
            ev = pr * x["pool_prev"] / (W + 0.5)  # W ≈ ganhadores + 0,5 -> dividido por (ganhadores + 1)
            sel = {"chance": np.argpartition(-LP, K)[:K], "valor": np.argpartition(-ev, K)[:K]}
            ri, vz = indice(x["r"]), viz_idx(x["r"])
            R = x["R"]
            p14 = float(c3.liquido(R["pool_14"] / (R["ganhadores_14"] + 1)))
            p13 = float(c3.liquido(R["pool_13"] / (R["ganhadores_13"] + 1)))
            item = {"c": x["c"]}
            for nome, s in sel.items():
                ss = set(s.tolist())
                n14 = int(ri in ss)
                n13 = sum(v in ss for v in vz)
                item[nome] = {"p14": float(pr[s].sum()), "ev": float(ev[s].sum()) / 2592, "fez14": n14, "fez13": n14 or n13 > 0,
                              "premio": n14 * p14 + n13 * p13,
                              "pop": float(np.exp(LQ[s]).sum()), "w_med": float(np.median(W[s]))}
            linhas.append(item)
            # calibração: ganhadores previstos × reais no resultado, por faixa de popularidade do resultado
            # W = exp(previsto de log(ganhadores + 0,5)): compara direto com log(ganhadores + 0,5), sem somar 0,5 de novo
            calib.append((float(LQ[ri]), float(math.log(W[ri])), math.log(R["ganhadores_14"] + 0.5)))
    return linhas, calib


def main():
    jogos, conc = carregar()
    md = ["# H3 — Rateio: popularidade do público e fechamento por valor", "",
          f"Pré-registro: `motor/pre_registro.md` (seção H3). Jogos com enquete e odds: {len(jogos)}. "
          f"Concursos completos (enquete, odds e rateio): {len(conc)} ({conc[0]['c']}–{conc[-1]['c']}).", "",
          "## H3a — o que o público marca × a chance real (pontos percentuais)", "",
          "| Resultado | Jogos | Público − chance | z | 1º terço | 2º terço | 3º terço |", "|---|---|---|---|---|---|---|"]
    V = vies(jogos)
    nomes = {"fav_casa": "Favorito mandante vence", "fav_fora": "Favorito visitante vence", "empate": "Empate",
             "azarao": "Azarão vence"}
    ok_a = False
    for t, (g, ts) in V.items():
        n, m, z = g
        sinais = [np.sign(x[1]) for x in ts if x]
        est = len(set(sinais)) == 1
        ok_a = ok_a or (abs(z) > 3 and est)
        md.append(f"| {nomes[t]} | {n} | {100 * m:+.1f} | {z:+.1f} | " + " | ".join(f"{100 * x[1]:+.1f}" for x in ts) + " |")
    md += ["", "**H3a: " + ("VALE** — o viés do público é grande e estável." if ok_a else "NÃO VALE.**"), "",
           "## H3b — prever quantos vão ganhar (erro do log dos ganhadores, no tempo)", "",
           "M0 = só a chance de mercado do resultado; M1 = + popularidade na enquete; M2 = + concentração e prêmio "
           "(modelo atual). Força = melhora sobre o M0 ÷ erro.", "",
           "| Alvo | Modelo | Concursos testados | Erro M0 | Erro do modelo | Força sobre M0 |", "|---|---|---|---|---|---|"]
    G = ganhadores_no_tempo(conc)
    ok_b = False
    for (a, m), (n, e0, e, f) in G.items():
        ok_b = ok_b or (m == "M1" and f > 2)
        md.append(f"| Ganhadores do {a} | {m} | {n} | {e0:.3f} | {e:.3f} | {f:+.2f} |")
    md += ["", "**H3b: " + ("VALE** — a enquete do público prevê os ganhadores além do mercado." if ok_b else
                            "NÃO VALE** — a enquete não melhora a previsão de ganhadores além do mercado."), ""]
    L, calib = fechamento_no_tempo(conc)
    n = len(L)
    def soma(nome, k):
        return sum(x[nome][k] for x in L)
    md += [f"## H3c — fechamento por valor × por chance (R$ 2.592, {n} concursos no tempo)", "",
           "| Montagem | Chance de 14 média | 14 feitos (esperados) | 13 ou 14 feitos | Retorno esperado pelo modelo | Prêmio realizado líquido | Retorno realizado | Popularidade das combinações |",
           "|---|---|---|---|---|---|---|---|"]
    for nome in ("chance", "valor"):
        md.append(f"| Por {nome} | {soma(nome, 'p14') / n:.2%} | {soma(nome, 'fez14')} ({soma(nome, 'p14'):.1f}) | "
                  f"{soma(nome, 'fez13')} | {soma(nome, 'ev') / n:.0%} | R$ {soma(nome, 'premio'):,.0f} | "
                  f"{soma(nome, 'premio') / (2592 * n):.0%} | {soma(nome, 'pop') / n:.3%} |".replace(",", "."))
    dif = np.array([x["valor"]["premio"] - x["chance"]["premio"] for x in L]) / 2592
    boot = [rng.choice(dif, len(dif)).mean() for _ in range(5000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    md += ["", f"Diferença de retorno realizado (valor − chance): {dif.mean():+.0%} por concurso apostado; "
           f"intervalo de 95% por bootstrap: {lo:+.0%} a {hi:+.0%}.", "",
           "Calibração do modelo de ganhadores no resultado real, por popularidade do resultado (resíduo médio do log; "
           "0 = calibrado, negativo = o modelo previa ganhadores demais):", "",
           "| Popularidade do resultado | Concursos | Resíduo médio (real − previsto) |", "|---|---|---|"]
    cal = sorted(calib)
    for i, nome in enumerate(("baixa (zebras)", "média", "alta (favoritos)")):
        parte = cal[i * len(cal) // 3:(i + 1) * len(cal) // 3]
        res = np.array([y - yh for _, yh, y in parte])
        md.append(f"| {nome} | {len(parte)} | {res.mean():+.2f} ± {1.96 * res.std(ddof=1) / math.sqrt(len(res)):.2f} |")
    ev_ok = soma("valor", "ev") > soma("chance", "ev")
    res_baixa = np.array([y - yh for _, yh, y in cal[:len(cal) // 3]])
    cal_ok = abs(res_baixa.mean()) < 1.96 * res_baixa.std(ddof=1) / math.sqrt(len(res_baixa)) + 0.3
    veredito = ok_b and cal_ok and ev_ok
    md += ["", "## Veredito", "",
           f"- H3a (viés do público estável): {'sim' if ok_a else 'não'}",
           f"- H3b (enquete prevê ganhadores além do mercado): {'sim' if ok_b else 'não'}",
           f"- Modelo bem calibrado nas zebras (onde o valor escolhe): {'sim' if cal_ok else 'não'}",
           f"- Retorno esperado do valor maior que o da chance: {'sim' if ev_ok else 'não'}",
           "", ("**Recomendado testar ao vivo** o fechamento por valor (lado a lado com o por chance, sem dinheiro a mais)."
                if veredito else "**Ainda não recomendado**: falta pelo menos um dos critérios pré-registrados."),
           "", "O dinheiro realizado é relatado mas não decide: com ~100 concursos e poucos 14, a diferença cabe no acaso."]
    open(os.path.join(AQUI, "lab_rateio.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
