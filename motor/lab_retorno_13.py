"""
H10 — montagem pelo retorno do 14 + 13 (pré-registro: motor/pre_registro.md, "Pré-registro H10").

Cada combinação é uma aposta separada: o retorno esperado é somável, e a montagem ótima são as K combinações de maior
R(s) = p(s)·L(prêmio14/(W14(s)+½)) + Σ_{o a um erro} p(o)·L(prêmio13/(W13(o)+½)).
Compara com a máxima chance (C) e a intermediária atual (I, H3d). Cofre (1287+) fora.
Saída: motor/lab_retorno_13.md e motor/lab_retorno_13.json
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import camada3 as c3  # noqa: E402
import lab_rateio as h3  # noqa: E402
import lab_rateio_h3d as h3d  # noqa: E402

COFRE = 1287
VALORES = (2592, 200)
rng = np.random.default_rng(20261204)
FORMA = (3,) * 14


def vizinhos(a):
    """para cada combinação, soma de a sobre as 28 combinações a um erro."""
    t = a.reshape(FORMA)
    s = np.zeros_like(t)
    for i in range(14):
        s += np.roll(t, 1, axis=i) + np.roll(t, 2, axis=i)
    return s.ravel()


def intermediaria(LP, W14, K):
    pr = np.exp(LP)
    chance = np.argpartition(-LP, K)[:K]
    piso = h3d.PISO * pr[chance].sum()
    esc = chance
    for bt in h3d.BETAS[1:]:
        s = np.argpartition(-(LP - bt * np.log(W14 + 0.5)), K)[:K]
        if pr[s].sum() < piso:
            break
        esc = s
    return chance, esc


def main():
    _, conc = h3.carregar()
    conc = [x for x in conc if x["c"] < COFRE]
    linhas, calib13 = [], []
    for b in range(h3.INICIO_N, len(conc), h3.BLOCO):
        treino = conc[:b]
        T = [l for y in treino for l in h3d.linhas_m3(y)]
        coef = np.linalg.lstsq(np.array([t[0] for t in T]), np.array([t[1] for t in T]), rcond=None)[0]
        razao13 = float(np.median([y["R"]["pool_13"] / y["R"]["arrecadacao"] for y in treino
                                   if y["R"].get("pool_13")]))
        for x in conc[b:b + h3.BLOCO]:
            LP, LQ = h3.universo(x["P"]), h3.universo(x["Q"])
            la, lpool = math.log(x["apostas_prev"]), math.log(x["pool_prev"])
            pr = np.exp(LP)
            W14 = np.exp(h3d.prever_m3(coef, la, LQ, LP, lpool))
            LP13, LQ13 = np.log(vizinhos(pr)), np.log(vizinhos(np.exp(LQ)))
            W13 = np.exp(h3d.prever_m3(coef, la, LQ13, LP13, lpool) + coef[1] + coef[8] * LQ13)
            del LP13
            pool14 = x["pool_prev"]
            pool13 = razao13 * x["apostas_prev"] * c2.PRECO
            R = pr * c3.liquido(pool14 / (W14 + 0.5)) + vizinhos(pr * c3.liquido(pool13 / (W13 + 0.5)))
            # calibração do 13 no resultado real
            ri = h3.indice(x["r"])
            g13 = x["R"]["ganhadores_13"]
            calib13.append((float(LQ13[ri]), math.log(W13[ri]), math.log(g13 + 0.5)))
            # prêmio realizado
            p14r = float(c3.liquido(x["R"]["pool_14"] / (x["R"]["ganhadores_14"] + 1)))
            p13r = float(c3.liquido(x["R"]["pool_13"] / (g13 + 1)))
            vz = h3.viz_idx(x["r"])
            item = {"c": x["c"]}
            for valor in VALORES:
                K = valor // c2.PRECO
                chance, inter = intermediaria(LP, W14, K)
                v = np.argpartition(-R, K)[:K]
                for nome, s in (("C", chance), ("I", inter), ("V", v)):
                    ss = set(s.tolist())
                    n14, n13 = int(ri in ss), sum(int(i) in ss for i in vz)
                    item[f"{nome}{valor}"] = {
                        "p14": float(pr[s].sum()), "p13": float(vizinhos_sel(pr, s)),
                        "ev": float(R[s].sum()) / valor, "ev14": float((pr[s] * c3.liquido(pool14 / (W14[s] + 0.5))).sum()) / valor,
                        "fez14": n14, "fez13": n13, "premio": n14 * p14r + n13 * p13r,
                        "w14": float(np.median(W14[s]))}
            linhas.append(item)
            print(x["c"], {k: round(item[f"{k}2592"]["ev"], 3) for k in "CIV"}, flush=True)
    relatorio(linhas, calib13)
    alerta()


def alerta():
    """conferência pós-teste (não muda o veredito): 13 feitos × esperados pela chance do mercado, por montagem."""
    L = json.load(open(os.path.join(AQUI, "lab_retorno_13.json")))["linhas"]
    md = ["## Alerta da conferência (não muda o veredito gravado)", "",
          "Bilhetes com 13 feitos × esperados pela chance do mercado, R$ 2.592. Força = (feitos − esperados) ÷ erro, "
          "por concurso.", "", "| Montagem | Feitos ÷ esperados | Força |", "|---|---|---|"]
    for k, rot in (("C", "Máxima chance"), ("I", "Intermediária (atual)"), ("V", "H10")):
        d = np.array([x[f"{k}2592"]["fez13"] - x[f"{k}2592"]["p13"] for x in L])
        r = sum(x[f"{k}2592"]["fez13"] for x in L) / sum(x[f"{k}2592"]["p13"] for x in L)
        md.append(f"| {rot} | {r:.2f} | {d.mean() / (d.std(ddof=1) / math.sqrt(len(d))):+.2f} |")
    md += ["", "## Leitura", "",
           "- Pelas regras gravadas, H10 sai em **sombra**: o 13 está calibrado, o retorno esperado sobe 46 pontos e o "
           "realizado não é significativamente pior.",
           "- **Mas a conferência acende um alerta forte.** Quanto menos jogadas as combinações escolhidas, mais a "
           "chance do mercado exagera: a máxima chance fez 81% dos 13 esperados; a intermediária, 58% (força −2,4); "
           "a H10, 47% (força −2,1). Combinação que o público evita também acontece menos do que a odd de cada jogo, "
           "multiplicada, sugere.",
           "- Por isso o retorno esperado de 111% da H10 **não é crível**: ele vem justamente das combinações em que a "
           "chance está inflada. O mesmo alerta vale, menor, para a intermediária que já está ao vivo.",
           "- **Desvio registrado:** a H10 fica em sombra só no relatório, sem card no painel, até o teste H11 "
           "(corrigir a chance das combinações pela popularidade) dizer se esse exagero é real. Mostrar 111% no "
           "painel seria enganar.", ""]
    caminho = os.path.join(AQUI, "lab_retorno_13.md")
    open(caminho, "a", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


def vizinhos_sel(pr, s):
    """chance de fazer 13 com pelo menos uma das combinações escolhidas é cara; aqui: soma das chances de 13 por
    combinação (número esperado de bilhetes com 13)."""
    m = np.zeros_like(pr)
    m[s] = 1.0
    return float((vizinhos(m) * pr).sum())


def relatorio(linhas, calib13):
    n = len(linhas)
    cal = sorted(calib13)
    faixas, ok_cal, res = ("baixa (zebras)", "média", "alta (favoritos)"), True, []
    for i in range(3):
        parte = cal[i * len(cal) // 3:(i + 1) * len(cal) // 3]
        r = np.array([y - yh for _, yh, y in parte])
        m, e = r.mean(), 1.96 * r.std(ddof=1) / math.sqrt(len(r))
        res.append((m, e))
        ok_cal = ok_cal and abs(m) <= e
    ganho = np.mean([x["V2592"]["ev"] - x["I2592"]["ev"] for x in linhas])
    ok_ev = ganho >= 0.10
    dif = np.array([x["V2592"]["premio"] - x["I2592"]["premio"] for x in linhas]) / 2592
    forca_r = float(dif.mean() / (dif.std(ddof=1) / math.sqrt(n))) if dif.std() > 0 else 0.0
    boot = [rng.choice(dif, n).mean() for _ in range(5000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    ok_real = forca_r > -2
    saida = "SOMBRA" if ok_cal and ok_ev and ok_real else "DESCARTA"

    md = ["# H10 — montagem pelo retorno do 14 + 13", "",
          f"Pré-registro: `motor/pre_registro.md` (H10). {n} concursos testados no tempo, universo completo de "
          "3^14 combinações, cofre (1287+) fora.", "",
          "## 1. Calibração do 13 (ganhadores reais × previstos pelo M3, por popularidade do resultado)", "",
          "| Popularidade do resultado | Resíduo médio do log ± erro 95% | Dentro? |", "|---|---|---|"]
    md += [f"| {f} | {m:+.2f} ± {e:.2f} | {'sim' if abs(m) <= e else 'não'} |" for f, (m, e) in zip(faixas, res)]
    for valor in VALORES:
        md += ["", f"## Montagens com R$ {valor:,}".replace(",", "."), "",
               "| Montagem | Chance de 14 | Bilhetes com 13 esperados | Ganhadores previstos se fizer 14 (mediana) | "
               "Retorno esperado só do 14 | Retorno esperado 14 + 13 | 14 feitos | Bilhetes com 13 feitos | "
               "Retorno realizado |", "|---|---|---|---|---|---|---|---|---|"]
        for k, rot in (("C", "Máxima chance"), ("I", "Intermediária (atual)"), ("V", "**H10: retorno 14 + 13**")):
            def s(campo):
                return sum(x[f"{k}{valor}"][campo] for x in linhas)
            md.append(f"| {rot} | {s('p14') / n:.2%} | {s('p13') / n:.2f} | {s('w14') / n:,.0f} | {s('ev14') / n:.0%} | "
                      f"{s('ev') / n:.0%} | {s('fez14')} ({s('p14'):.1f}) | {s('fez13')} ({s('p13'):.0f}) | "
                      f"{s('premio') / (valor * n):.0%} |".replace(",", "."))
    md += ["", "## Veredito (R$ 2.592)", "",
           f"1. Calibração do 13 nas três faixas: **{'sim' if ok_cal else 'não'}**",
           f"2. Ganho no retorno esperado V − I: **{ganho:+.1%}** (critério ≥ +10 pontos): "
           f"**{'sim' if ok_ev else 'não'}**",
           f"3. Realizado V − I: {dif.mean():+.1%} (intervalo de 95%: {lo:+.0%} a {hi:+.0%}), força {forca_r:+.2f} "
           f"(critério > −2): **{'sim' if ok_real else 'não'}**", "",
           f"## Saída: **{saida}**", ""]
    open(os.path.join(AQUI, "lab_retorno_13.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"saida": saida, "calib13": res, "ganho_ev": ganho, "dif_realizado": float(dif.mean()),
               "forca_realizado": forca_r, "linhas": linhas},
              open(os.path.join(AQUI, "lab_retorno_13.json"), "w"), ensure_ascii=False, indent=1)
    print("\n".join(md))


if __name__ == "__main__":
    if "--alerta" in sys.argv:
        alerta()
    else:
        main()
