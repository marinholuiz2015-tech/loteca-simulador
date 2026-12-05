"""
H21c — termômetro de valor (pré-registro: motor/pre_registro.md, "Pré-registro H21b e H21c").

V = retorno esperado (14 + 13 líquidos, divididos pelos ganhadores previstos pelo M3) das 250 combinações mais
prováveis ÷ R$ 500. Semana liberada: V >= percentil 90 das anteriores (30+). Cofre fora.
Saída: motor/lab_termometro_valor.md e .json
"""
import json
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import lab_gasto_flexivel as h11  # noqa: E402

K, MIN_HIST, Q = 500 // c2.PRECO, 30, 0.90


def main():
    S = h11.preparar()
    h21 = {x["c"]: x for x in json.load(open(os.path.join(AQUI, "lab_regra_luiz.json")))["linhas"]}
    hist, L = [], []
    for w in S:
        s = np.arange(K)
        V = float(w["ret"][s].sum()) / K           # ret = retorno esperado por combinação ÷ R$ 2
        if len(hist) >= MIN_HIST:
            corte = float(np.quantile(hist, Q))
            f14, f13 = int(w["h14"][s].sum()), int(w["h13"][s].sum())
            L.append({"c": w["c"], "V": V, "lib": V >= corte, "lib_chance": bool(h21.get(w["c"], {}).get("lib")),
                      "e13": float(w["p13"][s].sum()), "f13": f13, "e14": float(w["p"][s].sum()), "f14": f14,
                      "premio": f14 * w["pr14"] + f13 * w["pr13"], "esperado": V * K * c2.PRECO})
        hist.append(V)
    relatorio(L)


def bloco(G, nome):
    if not G:
        return f"| {nome} | 0 | — | — | — | — | — | — |", None
    gasto = len(G) * K * c2.PRECO
    esp = sum(x["esperado"] for x in G)
    rec = sum(x["premio"] for x in G)
    mx = max(x["premio"] for x in G)
    e13, f13 = sum(x["e13"] for x in G), sum(x["f13"] for x in G)
    pr = sum(1 for x in G if x["premio"] > 0)
    linha = (f"| {nome} | {len(G)} | {esp / gasto:.0%} | {rec / gasto:.0%} | {(rec - mx) / gasto:.0%} | "
             f"{f13} ({e13:.1f}) | {pr} | {rec / esp if esp else 0:.2f} |")
    return linha, {"ret_esp": esp / gasto, "cal13": f13 / e13 if e13 else 0, "cal_din": rec / esp if esp else 0,
                   "ret_real": rec / gasto}


def relatorio(L):
    lib = [x for x in L if x["lib"]]
    out = ["# H21c — termômetro de valor", "",
           f"Pré-registro: `motor/pre_registro.md` (H21c). {len(L)} semanas no tempo (cofre fora), R$ 500 nas "
           "250 combinações mais prováveis.", "",
           "| Semanas | Quantas | Retorno esperado | Retorno realizado | Sem o maior prêmio | Bilhetes com 13 feitos "
           "(esperados) | Semanas com prêmio | Realizado ÷ esperado |", "|---|---|---|---|---|---|---|---|"]
    l1, r1 = bloco(lib, "Liberadas pelo valor (V ≥ p90)")
    out.append(l1)
    out.append(bloco([x for x in L if not x["lib"]], "Não liberadas")[0])
    out.append(bloco([x for x in L if x["lib"] and x["lib_chance"]], "Liberadas pelo valor e pela chance (H21)")[0])
    out.append(bloco([x for x in L if x["lib_chance"]], "Liberadas só pela chance (H21), mesmas 250")[0])
    c1 = r1 is not None and r1["ret_esp"] >= 1.0
    c2_ = r1 is not None and r1["cal13"] >= 0.7 and r1["cal_din"] >= 0.5
    saida = "SOMBRA" if c1 and c2_ else ("DESCARTA (miragem: promete e não entrega)" if c1 else "DESCARTA")
    out += ["", f"- (1) Retorno esperado nas liberadas: **{r1['ret_esp']:.0%}** (régua 100%)." if r1 else "",
            f"- (2) Bilhetes com 13 feitos ÷ esperados: **{r1['cal13']:.2f}** (régua 0,7); prêmio realizado ÷ "
            f"esperado: **{r1['cal_din']:.2f}** (régua 0,5)." if r1 else "", "", f"## Saída: **{saida}**", "",
            "## Semanas liberadas pelo valor", "", "| Concurso | V (esperado) | 13 feitos | 14 feitos | Prêmio |",
            "|---|---|---|---|---|"]
    for x in lib:
        out.append(f"| {x['c']} | {x['V']:.0%} | {x['f13']} | {x['f14']} | R$ {x['premio']:,.0f} |")
    with open(os.path.join(AQUI, "lab_termometro_valor.md"), "w") as f:
        f.write("\n".join(out) + "\n")
    with open(os.path.join(AQUI, "lab_termometro_valor.json"), "w") as f:
        json.dump({"saida": saida, "resumo": r1, "linhas": L}, f, ensure_ascii=False, default=bool)
    print("\n".join(out[:16]))


if __name__ == "__main__":
    main()
