"""
H3d — modelo de ganhadores recalibrado (M3) e montagem intermediária (pré-registro: motor/pre_registro.md, H3d).

M3: log(ganhadores + 0,5) = f(log apostas do concurso anterior, popularidade lq, mercado lp, lq², prêmio, prêmio×lq),
    ajustado junto com os ganhadores do 13 (popularidade das 28 combinações a 1 erro), com indicador de faixa.
Montagem intermediária: nota = log(chance) − β·log(ganhadores previstos + 1), com o maior β que mantém a chance de 14
    em pelo menos 80% da montagem por chance. R$ 2.592, universo completo, teste no tempo.
Saída: motor/lab_rateio_h3d.md
"""
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada3 as c3  # noqa: E402
import lab_rateio as h3  # noqa: E402

K = h3.K
BETAS = [round(0.05 * i, 2) for i in range(21)]
PISO = 0.80
rng = np.random.default_rng(20261204)


def linhas_m3(x):
    """linhas de treino do M3 para um concurso: uma do 14 e uma do 13."""
    la = math.log(x["apostas_prev"])
    lpool = math.log(x["pool_prev"])
    lp = sum(math.log(x["P"][i][x["r"][i]]) for i in range(14))
    lq = sum(math.log(x["Q"][i][x["r"][i]]) for i in range(14))
    lp13, lq13 = h3.vizinhos_lp(x["P"], x["r"]), h3.vizinhos_lp(x["Q"], x["r"])
    R = x["R"]
    return [(vetor(0, la, lq, lp, lpool), math.log(R["ganhadores_14"] + 0.5)),
            (vetor(1, la, lq13, lp13, lpool), math.log(R["ganhadores_13"] + 0.5))]


def vetor(faixa13, la, lq, lp, lpool):
    return [1.0, faixa13, la, lq, lp, lq * lq, lpool, lpool * lq, faixa13 * lq]


def prever_m3(coef, la, LQ, LP, lpool):
    return (coef[0] + coef[2] * la + coef[3] * LQ + coef[4] * LP + coef[5] * LQ * LQ + coef[6] * lpool
            + coef[7] * lpool * LQ)


def prever_m2(conc_treino, x, LQ, LP):
    X = np.array([h3.features(y)["14"]["M2"] for y in conc_treino])
    Y = np.array([h3.features(y)["14"]["y"] for y in conc_treino])
    c = np.linalg.lstsq(X, Y, rcond=None)[0]
    lpool = math.log(x["pool_prev"])
    z = c[0] + c[1] * LQ + c[2] * LP + c[3] * LQ * LQ + c[4] * lpool + c[5] * lpool * LQ
    return np.exp(z) * x["apostas_prev"]


def main():
    _, conc = h3.carregar()
    linhas, calib = [], {"M2": [], "M3": []}
    for b in range(h3.INICIO_N, len(conc), h3.BLOCO):
        treino = conc[:b]
        T = [l for x in treino for l in linhas_m3(x)]
        coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
        for x in conc[b:b + h3.BLOCO]:
            LP, LQ = h3.universo(x["P"]), h3.universo(x["Q"])
            la, lpool = math.log(x["apostas_prev"]), math.log(x["pool_prev"])
            W3 = np.exp(prever_m3(coef, la, LQ, LP, lpool))
            W2 = prever_m2(treino, x, LQ, LP)
            ri = h3.indice(x["r"])
            g = x["R"]["ganhadores_14"]
            # W = exp(previsto de log(ganhadores + 0,5)): compara direto, sem somar 0,5 de novo
            calib["M3"].append((float(LQ[ri]), math.log(W3[ri]), math.log(g + 0.5)))
            calib["M2"].append((float(LQ[ri]), math.log(W2[ri]), math.log(g + 0.5)))
            pr = np.exp(LP)
            chance = np.argpartition(-LP, K)[:K]
            p14_chance = pr[chance].sum()
            esc, beta = chance, 0.0
            for bt in BETAS[1:]:
                s = np.argpartition(-(LP - bt * np.log(W3 + 0.5)), K)[:K]
                if pr[s].sum() >= PISO * p14_chance:
                    esc, beta = s, bt
                else:
                    break
            R = x["R"]
            p14 = float(c3.liquido(R["pool_14"] / (g + 1)))
            p13 = float(c3.liquido(R["pool_13"] / (R["ganhadores_13"] + 1)))
            vz = h3.viz_idx(x["r"])
            item = {"c": x["c"], "beta": beta}
            for nome, s in (("chance", chance), ("intermediaria", esc)):
                ss = set(s.tolist())
                n14, n13 = int(ri in ss), sum(v in ss for v in vz)
                ev = float((pr[s] * x["pool_prev"] / (W3[s] + 0.5)).sum()) / 2592
                item[nome] = {"p14": float(pr[s].sum()), "ev": ev, "fez14": n14, "fez13": int(n14 or n13 > 0),
                              "premio": n14 * p14 + n13 * p13, "pop": float(np.exp(LQ[s]).sum()),
                              "w14": float(np.mean(W3[s]))}
            linhas.append(item)
    n = len(linhas)
    md = ["# H3d — modelo de ganhadores recalibrado (M3) e montagem intermediária", "",
          f"Pré-registro: `motor/pre_registro.md` (H3d). {n} concursos testados no tempo (R$ 2.592, universo completo).", "",
          "## 1. Calibração: ganhadores do 14 previstos × reais, por popularidade do resultado", "",
          "Resíduo médio do log (real − previsto) com intervalo de 95%. Critério: dentro do erro nas três faixas.", "",
          "| Popularidade do resultado | M2 (modelo atual) | M3 (recalibrado) |", "|---|---|---|"]
    ok_cal = True
    faixas = ("baixa (zebras)", "média", "alta (favoritos)")
    res = {}
    for m in ("M2", "M3"):
        cal = sorted(calib[m])
        res[m] = []
        for i in range(3):
            parte = cal[i * len(cal) // 3:(i + 1) * len(cal) // 3]
            r = np.array([y - yh for _, yh, y in parte])
            res[m].append((r.mean(), 1.96 * r.std(ddof=1) / math.sqrt(len(r))))
    for i, nome in enumerate(faixas):
        a, b = res["M2"][i], res["M3"][i]
        ok_cal = ok_cal and abs(b[0]) <= b[1]
        md.append(f"| {nome} | {a[0]:+.2f} ± {a[1]:.2f} | {b[0]:+.2f} ± {b[1]:.2f} |")
    def soma(nome, k):
        return sum(x[nome][k] for x in linhas)
    md += ["", "## 2. Montagem intermediária × por chance (R$ 2.592)", "",
           f"β escolhido por concurso (perda máxima de 20% na chance de 14): média {np.mean([x['beta'] for x in linhas]):.2f}, "
           f"mediana {np.median([x['beta'] for x in linhas]):.2f}.", "",
           "| Montagem | Chance de 14 média | 14 feitos (esperados) | 13 ou 14 feitos | Ganhadores previstos se acertar (média) | Retorno esperado (M3) | Retorno realizado |",
           "|---|---|---|---|---|---|---|"]
    for nome, rot in (("chance", "Por chance"), ("intermediaria", "Intermediária")):
        md.append(f"| {rot} | {soma(nome, 'p14') / n:.2%} | {soma(nome, 'fez14')} ({soma(nome, 'p14'):.1f}) | {soma(nome, 'fez13')} | "
                  f"{soma(nome, 'w14') / n:,.0f} | {soma(nome, 'ev') / n:.0%} | {soma(nome, 'premio') / (2592 * n):.0%} |".replace(",", "."))
    dif = np.array([x["intermediaria"]["premio"] - x["chance"]["premio"] for x in linhas]) / 2592
    boot = [rng.choice(dif, len(dif)).mean() for _ in range(5000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    ev_ok = soma("intermediaria", "ev") > soma("chance", "ev")
    md += ["", f"Diferença de retorno realizado (intermediária − chance): {dif.mean():+.0%}; intervalo de 95%: {lo:+.0%} a {hi:+.0%}.", "",
           "## Veredito", "",
           f"- M3 calibrado nas três faixas: {'sim' if ok_cal else 'não'}",
           f"- Retorno esperado da intermediária maior que o da por chance: {'sim' if ev_ok else 'não'}", "",
           ("**VAI AO VIVO**: a montagem intermediária entra na conferência do motor, lado a lado com a por chance, sem "
            "dinheiro a mais. A prova é ao vivo." if (ok_cal and ev_ok) else
            "**NÃO VAI AO VIVO ainda**: falta um dos critérios pré-registrados.")]
    open(os.path.join(AQUI, "lab_rateio_h3d.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
