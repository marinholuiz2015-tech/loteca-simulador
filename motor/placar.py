"""
Placar da camada 1 AO VIVO: cruza o registro prospectivo
(motor/registro_previsoes.csv) com os resultados oficiais e mede o acerto
contra as metas.

Calendario das previsoes (Brasilia):
  terca/quarta = provisoria | quinta/sexta = OFICIAL | sabado ate 15h = atualizacao
O placar principal usa a ultima previsao OFICIAL de cada concurso (a que vale
para decidir, a tempo dos especialistas e bolões). A atualizacao de sabado e
medida a parte, para saber se esperar mais informacao melhora o acerto.
Gera motor/placar.md. Uso: python motor/placar.py
"""
import csv
import json
import math
import os
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
METAS = {14: .56, 10: .60, 8: .62, 6: .65, 4: .70}
MERCADO_ACERTO = {14: .529, 10: .576, 8: .606, 6: .650, 4: .698}
N_HIST = 280  # concursos do teste no tempo (998-1283)


def faixa(acertos, n, z=1.96):
    """Intervalo de Wilson (95%): onde o acerto verdadeiro provavelmente esta."""
    if not n:
        return None
    p = acertos / n
    d = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / d
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return centro - meia, centro + meia


def fmt_faixa(f):
    return "—" if f is None else f"{f[0]:.1%} a {f[1]:.1%}"


MERCADO = ("| Mercado (histórico 998–1283) | " +
           " | ".join(f"{MERCADO_ACERTO[k]:.1%}" for k in METAS) + " | — |")
MERCADO_FAIXA = ("| Faixa provável do mercado | " +
                 " | ".join(fmt_faixa(faixa(round(MERCADO_ACERTO[k] * k * N_HIST), k * N_HIST)) for k in METAS) +
                 " | — |")


SO_PROVISORIA = set()  # concursos medidos pela previsao provisoria (nao houve a de quinta)
PROVISORIOS = {}  # concurso -> fonte do resultado provisorio (espn/manual) enquanto a Caixa nao entrega


def resultados(concursos):
    with open(os.path.join(REPO, "data", "historico_cef.json"), encoding="utf-8") as f:
        cef = json.load(f)["concursos"]
    res = {}
    PROVISORIOS.clear()
    for c in concursos:
        g = cef.get(str(c))
        if not g:
            continue
        if g.get("provisorio"):
            PROVISORIOS[c] = g.get("fonte", "reserva")
        r = {}
        for j in g["jogos"]:
            a, b = j.get("nuGolEquipeUm"), j.get("nuGolEquipeDois")
            if a is not None and b is not None and not j.get("icSorteioResultado"):
                r[j["nuSequencial"]] = "1" if a > b else ("2" if b > a else "X")
        if r:
            res[c] = r
    return res


def escolhe(linhas, versoes):
    """Ultima previsao de cada concurso dentre as versoes aceitas."""
    ultima, prev = {}, defaultdict(dict)
    for l in linhas:
        if l.get("versao", "oficial") not in versoes:
            continue
        c = int(l["concurso"])
        if c not in ultima or l["gerado_em_utc"] > ultima[c]:
            ultima[c] = l["gerado_em_utc"]
    for l in linhas:
        c = int(l["concurso"])
        if c in ultima and l["gerado_em_utc"] == ultima[c] and l.get("versao", "oficial") in versoes:
            prev[c][int(l["jogo"])] = l
    return prev


def bloco(titulo, prev, res):
    acum = {k: [0, 0] for k in METAS}
    merc = [0, 0]  # so o mercado (sem a camada sentinela), mesmos jogos
    p14_soma, n_c = 0.0, 0
    md = [f"## {titulo}", "", "| Concurso | 14 | Top 10 | Top 8 | Top 6 | Top 4 | Chance de 14 (R$4) |",
          "|---|---|---|---|---|---|---|"]
    for c in sorted(set(prev) & set(res)):
        jogos = sorted((l for k, l in prev[c].items() if k in res[c]), key=lambda l: int(l["ordem"]))
        for l in jogos:
            if l.get("pm1"):
                pm = [float(l["pm1"]), float(l["pmx"]), float(l["pm2"])]
                merc[0] += "1X2"[pm.index(max(pm))] == res[c][int(l["jogo"])]
                merc[1] += 1
        cel = []
        for k in METAS:
            top = jogos[:k]
            h = sum(l["favorito"] == res[c][int(l["jogo"])] for l in top)
            acum[k][0] += h
            acum[k][1] += len(top)
            cel.append(f"{h}/{len(top)}")
        # chance de 14 da aposta minima (13 secos + 1 duplo no jogo de maior ganho)
        conf = [float(l["confianca"]) for l in jogos]
        cob = [float(l["cobertura_duplo"]) for l in jogos]
        if len(conf) == 14:
            i = max(range(14), key=lambda q: cob[q] / conf[q])
            p14 = math.prod(conf[q] if q != i else cob[q] for q in range(14))
            p14_soma += p14
            n_c += 1
            cel.append(f"{p14:.3%}")
        else:
            cel.append("—")
        md.append(f"| {c}{'*' if c in SO_PROVISORIA else ''} | " + " | ".join(cel) + " |")
    if not (set(prev) & set(res)):
        md.append("| (aguardando resultados) | | | | | | |")
    md += ["", "| | 14 | Top 10 | Top 8 | Top 6 | Top 4 | Chance de 14 (R$4) |", "|---|---|---|---|---|---|---|",
           "| Acerto | " + " | ".join(f"{acum[k][0] / acum[k][1]:.1%}" if acum[k][1] else "—" for k in METAS) +
           (f" | {p14_soma / n_c:.3%} |" if n_c else " | — |"),
           "| Faixa provável (95%) | " + " | ".join(fmt_faixa(faixa(*acum[k])) for k in METAS) + " | — |",
           "| Meta | " + " | ".join(f"{v:.0%}" for v in METAS.values()) + " | — |", MERCADO, MERCADO_FAIXA, "",
           (f"Nos 14 jogos: motor {acum[14][0]}/{acum[14][1]} × só o mercado {merc[0]}/{merc[1]} "
            "(a diferença mostra o efeito da camada sentinela quando ela está ligada)." if merc[1] else ""), "",
           "Faixa provável: com 95% de confiança o acerto verdadeiro está nesse intervalo. "
           "Uma melhora só é real quando sai da faixa do mercado; dentro dela pode ser sorte.", ""]
    return md, len(set(prev) & set(res))


def aprendizado(prev, res):
    """O que a semana ensina: erro de motor ou azar? Que tipo de erro? O motor promete o que entrega?"""
    md = ["## Aprendizado — prometido × entregue e tipo de erro (previsão oficial)", "",
          "| Concurso | Favoritos certos | Esperado pelo motor | Leitura | Erros: empate | Erros: zebra | Secos errados (empate/zebra) |",
          "|---|---|---|---|---|---|---|"]
    tot_h = tot_e = tot_v = 0.0
    faixas = {}
    tipos = {"empate": 0, "zebra": 0}
    for c in sorted(set(prev) & set(res)):
        jogos = [l for k, l in prev[c].items() if k in res[c]]
        h = e = v = 0.0
        emp = zeb = s_emp = s_zeb = 0
        for l in jogos:
            p = [float(l["p1"]), float(l["px"]), float(l["p2"])]
            fav = "1X2"[p.index(max(p))]
            r = res[c][int(l["jogo"])]
            ok = fav == r
            h += ok
            e += max(p)
            v += max(p) * (1 - max(p))
            fx = min(int(max(p) * 10), 8) / 10  # faixas de 10 pontos, 80%+ juntas
            faixas.setdefault(fx, [0, 0.0, 0])
            faixas[fx][0] += 1
            faixas[fx][1] += max(p)
            faixas[fx][2] += ok
            if not ok:
                if r == "X":
                    emp += 1
                    s_emp += l.get("classe") == "SECO"
                else:
                    zeb += 1
                    s_zeb += l.get("classe") == "SECO"
        tipos["empate"] += emp
        tipos["zebra"] += zeb
        z = (h - e) / math.sqrt(v) if v else 0
        leitura = ("normal para a grade (diferença dentro do acaso)" if abs(z) < 2 else
                   ("abaixo do prometido: investigar o motor" if z < 0 else "acima do prometido"))
        tag = (f" ({PROVISORIOS[c]}, provisório)" if c in PROVISORIOS else "") + ("*" if c in SO_PROVISORIA else "")
        md.append(f"| {c}{tag} | {h:.0f}/{len(jogos)} | {e:.1f} | {leitura} | {emp} | {zeb} | {s_emp}/{s_zeb} |")
        tot_h, tot_e, tot_v = tot_h + h, tot_e + e, tot_v + v
    if not (set(prev) & set(res)):
        return md + ["| (aguardando resultados) | | | | | | |", ""]
    z = (tot_h - tot_e) / math.sqrt(tot_v) if tot_v else 0
    md += ["", f"**Acumulado:** {tot_h:.0f} favoritos certos × {tot_e:.1f} prometidos (z {z:+.1f}). "
           "Com |z| abaixo de 2 o motor entrega o que promete e os erros são da própria grade (jogos equilibrados "
           "erram muito por natureza); com z abaixo de −2 por várias semanas, o motor está confiante demais. "
           f"Erros do favorito até aqui: {tipos['empate']} por empate e {tipos['zebra']} por zebra "
           "(o histórico da Loteca tem ~26% de empates).", "",
           "| Chance do favorito | Jogos | Prometido | Entregue |", "|---|---|---|---|"]
    for fx in sorted(faixas):
        n, pr, ok = faixas[fx]
        nome = f"{fx:.0%} ou mais" if fx >= 0.8 else f"{fx:.0%} a {fx + 0.1:.0%}"
        md.append(f"| {nome} | {n} | {pr / n:.1%} | {ok / n:.1%} |")
    md += ["", "Por faixa, a leitura só fica séria com ~100 jogos em cada uma (cerca de 2 meses).", ""]
    return md


def main():
    reg = os.path.join(AQUI, "registro_previsoes.csv")
    if not os.path.exists(reg):
        print("Registro vazio: o primeiro concurso registrado sera o 1285.")
        return
    with open(reg, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    oficial = escolhe(linhas, {"oficial"})
    # concurso de meio de semana (ex.: 1286, jogos na quarta) nao tem a previsao de quinta: vale a ultima
    # previsao registrada antes dos jogos (provisoria), marcada no placar
    for c, js in escolhe(linhas, {"provisoria"}).items():
        if c not in oficial:
            oficial[c] = js
            SO_PROVISORIA.add(c)
    atual = escolhe(linhas, {"atualizacao"})
    res = resultados(set(oficial) | set(atual))
    md = ["# Placar ao vivo — Camada 1", "",
          "Previsões registradas antes do fechamento × resultado oficial. "
          "Calendário: terça = provisória, **quinta = oficial**, sábado = atualização.", ""]
    if PROVISORIOS:
        md += [f"Resultado provisório (placar da ESPN ou digitado; a Caixa bloqueia o GitHub) nos concursos "
               f"{', '.join(map(str, sorted(PROVISORIOS)))}. O oficial da Caixa substitui assim que ela responder.", ""]
    b1, n1 = bloco("Previsão OFICIAL (quinta) — vale para decidir", oficial, res)
    b2, n2 = bloco("Atualização de sábado — mede se esperar melhora", atual, res)
    if SO_PROVISORIA & set(res):
        b1 += ["\\* Concurso sem a previsão de quinta (jogos no meio da semana): medido pela última previsão "
               "registrada antes dos jogos.", ""]
    md += b1 + aprendizado(oficial, res) + b2 + [f"Concursos avaliados: {n1} (oficial) / {n2} (atualização). "
                     "Com 10 concursos a faixa do top 4 ainda vai de ~55% a ~82%; leitura séria a partir de ~50 concursos (cerca de 1 ano)."]
    texto = "\n".join(md) + "\n"
    with open(os.path.join(AQUI, "placar.md"), "w", encoding="utf-8") as f:
        f.write(texto)
    print(texto)


if __name__ == "__main__":
    main()
