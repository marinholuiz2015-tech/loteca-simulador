"""
Combinação ideal: para cada valor de aposta, o conjunto de volantes que dá a MAIOR chance de acerto.

Como a Loteca cobra R$ 2 por combinação (volante mínimo = 1 duplo = 2 combinações = R$ 4) e os 14 jogos são
independentes (motor/lab_rodada.md), a chance de 14 de um conjunto de combinações é exatamente a soma da chance
de cada uma. Então, para um valor V:

  MÁXIMA CHANCE DE 14     = as V/2 combinações mais prováveis dos 3^14 = 4.782.969 possíveis, em volantes de
                            1 duplo (pares que diferem num jogo só). Nenhuma outra montagem do mesmo valor tem
                            chance de 14 maior (a não ser pelo pequeno custo de formar pares).
  MÁXIMA CHANCE DE 13+    = volantes escolhidos um a um pelo que acrescentam de chance de terminar com 13 ou 14
                            (resultado a até 1 erro de algum volante).

Sem base fixa (nada de "6 secos, 4 duplos, 4 triplos"): o motor escolhe livremente em cada jogo.
Compara com a cartela única de melhor estrutura e com a 6+4+4.

Uso: python motor/combinacao_ideal.py [concurso] [valores...]      (padrão: concurso aberto; 200 500 1000 2592)
     python motor/combinacao_ideal.py historico                     (teste nos concursos antigos, R$ 200)
Saída: motor/saida/concurso_N_ideal.{md,json} e um TXT por montagem (formato SpeedLoto: 1;2.x;1;...)
"""
import csv
import heapq
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import desdobre as dd  # noqa: E402

R = "1X2"
SAIDA = os.path.join(AQUI, "saida")
POT = [3 ** i for i in range(14)]


def dig(c, i):
    return (c // POT[i]) % 3


def melhores(P, K):
    """as K combinações mais prováveis (busca do melhor primeiro, sem enumerar os 4,8 milhões)."""
    LP = np.log(np.maximum(np.asarray(P, float), 1e-12))
    ordem = [list(np.argsort(-LP[i])) for i in range(14)]
    def sc(ix):
        return sum(LP[i][ordem[i][ix[i]]] for i in range(14))
    def cod(ix):
        return sum(int(ordem[i][ix[i]]) * POT[i] for i in range(14))
    z = (0,) * 14
    h, vis, out = [(-sc(z), z)], {z}, []
    while h and len(out) < K:
        s, ix = heapq.heappop(h)
        out.append((cod(ix), math.exp(-s)))
        for i in range(14):
            if ix[i] < 2:
                n = ix[:i] + (ix[i] + 1,) + ix[i + 1:]
                if n not in vis:
                    vis.add(n)
                    heapq.heappush(h, (-sc(n), n))
    return out


def prob(c, LP):
    return math.exp(sum(LP[i][dig(c, i)] for i in range(14)))


def vizinhos(c):
    for i in range(14):
        d = dig(c, i)
        for k in range(3):
            if k != d:
                yield c + (k - d) * POT[i]


def metricas(vols, P):
    """chance de 14 e de 13 ou 14 (exatas, jogos independentes) de um conjunto de volantes de 1 duplo."""
    LP = np.log(np.maximum(np.asarray(P, float), 1e-12))
    comb = {c for v in vols for c in v}
    p14 = sum(prob(c, LP) for c in comb)
    perto = set(comb)
    for c in comb:
        perto.update(vizinhos(c))
    p13 = sum(prob(c, LP) for c in perto)
    return p14, p13


def max_14(P, valor):
    """V/4 volantes de 1 duplo cobrindo as combinações mais prováveis."""
    nv = int(valor // 4)
    LP = np.log(np.maximum(np.asarray(P, float), 1e-12))
    top = melhores(P, 2 * nv + 400)
    rank = {c: n for n, (c, _) in enumerate(top)}
    usado, vols = set(), []
    for c, _ in top:
        if len(vols) >= nv:
            break
        if c in usado:
            continue
        dentro = [v for v in vizinhos(c) if v in rank and v not in usado]
        if dentro:
            b = min(dentro, key=lambda v: rank[v])
        else:
            fora = [v for v in vizinhos(c) if v not in usado]
            b = max(fora, key=lambda v: prob(v, LP))
        usado.update((c, b))
        vols.append((c, b))
    return vols


def max_13(P, valor, m=None):
    """volantes escolhidos pelo que somam de chance de terminar com 13 ou 14 (guloso com fila preguiçosa)."""
    nv = int(valor // 4)
    LP = np.log(np.maximum(np.asarray(P, float), 1e-12))
    m = m or min(3000, 4 * nv + 400)
    top = [c for c, _ in melhores(P, m)]
    cand = list({tuple(sorted((c, v))) for c in top for v in vizinhos(c)})
    pc = {}
    def p(c):
        if c not in pc:
            pc[c] = prob(c, LP)
        return pc[c]
    def area(par):
        s = set(par)
        for c in par:
            s.update(vizinhos(c))
        return s
    coberto, vols = set(), []
    h = [(-sum(p(x) for x in area(par)), n) for n, par in enumerate(cand)]
    heapq.heapify(h)
    while len(vols) < nv and h:
        _, n = heapq.heappop(h)
        ganho = sum(p(x) for x in area(cand[n]) if x not in coberto)
        if h and -h[0][0] > ganho + 1e-15:
            heapq.heappush(h, (-ganho, n))
            continue
        vols.append(cand[n])
        coberto |= area(cand[n])
    return vols


def txt_volante(par):
    a, b = par
    return [R[dig(a, i)] if dig(a, i) == dig(b, i) else "".join(R[k] for k in sorted({dig(a, i), dig(b, i)})) for i in range(14)]


def cartela_metricas(sel, P):
    cov = [sum(P[i][k] for k in s) for i, s in enumerate(sel)]
    p14 = float(np.prod(cov))
    return p14, p14 + sum((1 - x) * p14 / x for x in cov if x < 1)


def previsao(c):
    """ultima previsao registrada do concurso (a que vale antes dos jogos)."""
    linhas = [r for r in csv.DictReader(open(os.path.join(AQUI, "registro_previsoes.csv"), encoding="utf-8"))
              if r["concurso"] == str(c)]
    if not linhas:
        raise SystemExit(f"concurso {c} sem previsao registrada")
    ult = max(r["gerado_em_utc"] for r in linhas)
    js = sorted([r for r in linhas if r["gerado_em_utc"] == ult], key=lambda r: int(r["jogo"]))
    return js, [[float(r["p1"]), float(r["px"]), float(r["p2"])] for r in js], ult, js[0]["versao"]


def gerar(c, valores):
    js, P, ult, versao = previsao(c)
    out = {"concurso": c, "previsao": versao, "previsao_em_utc": ult, "jogos": [f"{r['mandante']} x {r['visitante']}" for r in js],
           "p": P, "montagens": []}
    md = [f"# Combinação ideal — concurso {c}", "",
          f"Probabilidades da previsão {versao} ({ult}). Chances exatas, com os 14 jogos independentes "
          "(comprovado em `motor/lab_rodada.md`). Volantes de R$ 4 (1 duplo), sem base fixa.", "",
          "| Valor | Montagem | Volantes | Chance de 14 | Chance de 13 ou 14 |", "|---|---|---|---|---|"]
    for v in valores:
        linhas = []
        for nome, f, tag in (("Máxima chance de 14", max_14, "14"), ("Máxima chance de 13 ou 14", max_13, "13")):
            vols = f(P, v)
            p14, p13 = metricas(vols, P)
            arq = f"concurso_{c}_ideal_R{v}_{tag}.txt"
            with open(os.path.join(SAIDA, arq), "w", encoding="utf-8") as fh:
                for par in vols:
                    fh.write(";".join(".".join(ch.lower() for ch in m) for m in txt_volante(par)) + "\n")
            out["montagens"].append({"valor": v, "montagem": nome, "volantes": len(vols), "custo": 4 * len(vols),
                                     "p14": p14, "p13": p13, "arquivo": arq,
                                     "volantes_marcas": [txt_volante(par) for par in vols]})
            linhas.append(f"| R$ {v:,} | {nome} | {len(vols)} | {p14:.2%} | {p13:.1%} |".replace(",", "."))
        try:  # lado a lado (H3d): prêmio menos dividido, perdendo no máximo 20% da chance de 14
            import valor_moderado as vm
            mm = vm.montar(c, P, v)
            nome = (f"Valor moderado (prêmio menos dividido: ~{mm['ganhadores_valor']:,.0f} ganhadores se acertar "
                    f"× ~{mm['ganhadores_chance']:,.0f} na máxima chance)").replace(",", ".")
            arq = f"concurso_{c}_ideal_R{v}_valor.txt"
            with open(os.path.join(SAIDA, arq), "w", encoding="utf-8") as fh:
                for par in mm["vols"]:
                    fh.write(";".join(".".join(ch.lower() for ch in m) for m in txt_volante(par)) + "\n")
            out["montagens"].append({"valor": v, "montagem": nome, "volantes": len(mm["vols"]), "custo": 4 * len(mm["vols"]),
                                     "p14": mm["p14"], "p13": mm["p13"], "arquivo": arq, "beta": mm["beta"],
                                     "popularidade": mm["popularidade"],
                                     "volantes_marcas": [txt_volante(par) for par in mm["vols"]]})
            linhas.append(f"| R$ {v:,} | {nome} | {len(mm['vols'])} | {mm['p14']:.2%} | {mm['p13']:.1%} |".replace(",", "."))
        except Exception as e:
            print("valor moderado indisponivel:", e)
        s = dd.cartela_simples(P, v)
        p14, p13 = cartela_metricas(s["sel"], P)
        linhas.append(f"| R$ {v:,} | Cartela única ({s['estrutura']} — R$ {s['custo']}) | 1 | {p14:.2%} | {p13:.1%} |".replace(",", "."))
        out["montagens"].append({"valor": v, "montagem": f"Cartela única {s['estrutura']}", "custo": s["custo"], "p14": p14, "p13": p13,
                                 "cartela": ["".join(R[k] for k in sorted(x)) for x in s["sel"]]})
        md += linhas
    md += ["", "**Máxima chance de 14** cobre as combinações mais prováveis dos 4,8 milhões possíveis: é a montagem de maior "
           "chance de 14 para o dinheiro (o 14 é onde está o prêmio). **Máxima chance de 13 ou 14** espalha os volantes para "
           "terminar perto do resultado mais vezes. Arquivos `.txt` no formato SpeedLoto (um volante por linha)."]
    json.dump(out, open(os.path.join(SAIDA, f"concurso_{c}_ideal.json"), "w", encoding="utf-8"), ensure_ascii=False)
    open(os.path.join(SAIDA, f"concurso_{c}_ideal.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))
    return out


def historico(valor=200):
    """teste nos concursos antigos: 13 e 14 feitos x esperados, por montagem (só odds de antes do jogo)."""
    import camada3 as c3
    import conferencia as cf
    res, _ = cf.resultados()
    odds = c2.odds_por_concurso()
    acum = {k: [0, 0, 0.0, 0.0, 0] for k in ("Máxima chance de 14", "Máxima chance de 13 ou 14", "Cartela única")}
    for c in sorted(set(odds) & set(res)):
        if len(odds[c]) < 14:
            continue
        P = c3.P_de(odds[c]).tolist()
        r = res[c]
        for nome, f in (("Máxima chance de 14", max_14), ("Máxima chance de 13 ou 14", max_13)):
            vols = f(P, valor)
            p14, p13 = metricas(vols, P)
            comb = {x for v in vols for x in v}
            d = min(sum(dig(x, i) != r[i] for i in range(14)) for x in comb)
            a = acum[nome]
            a[0] += d == 0
            a[1] += d <= 1
            a[2] += p14
            a[3] += p13
            a[4] += 1
        s = dd.cartela_simples(P, valor)
        p14, p13 = cartela_metricas(s["sel"], P)
        er = sum(r[i] not in s["sel"][i] for i in range(14))
        a = acum["Cartela única"]
        a[0] += er == 0
        a[1] += er <= 1
        a[2] += p14
        a[3] += p13
        a[4] += 1
    md = [f"# Combinação ideal — teste no histórico (R$ {valor}, só odds de antes do jogo)", "",
          "| Montagem | Concursos | 14 feitos (esperados) | 13 ou 14 feitos (esperados) |", "|---|---|---|---|"]
    for k, a in acum.items():
        md.append(f"| {k} | {a[4]} | {a[0]} ({a[2]:.1f}) | {a[1]} ({a[3]:.1f}) |")
    open(os.path.join(AQUI, "combinacao_ideal_historico.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "historico":
        historico(int(args[1]) if len(args) > 1 else 200)
    else:
        import camada1
        c = int(args[0]) if args else camada1.concurso_aberto()
        gerar(c, [int(a) for a in args[1:]] or [200, 500, 1000, 2592])
