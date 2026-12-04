"""
Conferencia do motor: quantos pontos fez (e faria) cada jogo indicado pelo motor, concurso a concurso.

Duas partes, sempre separadas:
  AO VIVO     os jogos indicados ficam CONGELADOS no momento da previsao (motor/apostas/indicados.csv, so
              acrescenta, nunca reescreve) e sao conferidos com o resultado. E o fato a verificar.
  SIMULADO    o mesmo motor aplicado a todos os concursos antigos com odds da Arena (895 em diante), usando
              so as odds de antes do jogo. Mostra quantas vezes teria feito 13 e 14 e quanto teria custado.

Jogos indicados (os mesmos que o painel monta):
  minima       aposta minima: 13 secos + 1 duplo (R$ 4)
  simples_200  jogo perfeito ate R$ 200 (a maior chance de 14 que cabe em R$ 200)
  espalhado    desdobre espalhado de R$ 200 (50 volantes de 1 duplo)
  base_4d5t    as marcas do painel: 4 duplos + 5 triplos nos jogos mais incertos (R$ 7.776)
  cartela_644  cartela 6 secos + 4 duplos + 4 triplos (R$ 2.592)

Uso:
  python motor/conferencia.py registrar   # congela os jogos da ultima previsao do concurso aberto
  python motor/conferencia.py             # confere tudo -> motor/conferencia.md e docs/dados/conferencia.json
"""
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import camada3 as c3  # noqa: E402
import desdobre as dd  # noqa: E402

R = "1X2"
INDICADOS = os.path.join(AQUI, "apostas", "indicados.csv")
REGISTRO = os.path.join(AQUI, "registro_previsoes.csv")
HIST = os.path.join(RAIZ, "data", "historico_cef.json")
SAIDA_JSON = os.path.join(RAIZ, "docs", "dados", "conferencia.json")
CAMPOS = ["concurso", "tipo", "versao", "previsao_em_utc", "custo", "p14", "p13", "marcas", "fonte", "congelado_em_utc"]
TIPOS = [("minima", "Aposta mínima (13 secos + 1 duplo)"), ("simples_200", "Jogo perfeito até R$ 200"),
         ("espalhado_200", "Desdobre espalhado R$ 200"), ("cartela_644", "Cartela 6+4+4"),
         ("base_4d5t", "Marcas do painel (4 duplos + 5 triplos)"),
         # lado a lado (H3d, motor/lab_rateio_h3d.md): máxima chance × valor moderado (prêmio menos dividido)
         ("max14_200", "Máxima chance de 14 — R$ 200"), ("moderado_200", "Valor moderado — R$ 200"),
         ("max14_2592", "Máxima chance de 14 — R$ 2.592"), ("moderado_2592", "Valor moderado — R$ 2.592")]
NOME = dict(TIPOS)


def txt(sel):
    return ";".join("".join(R[k] for k in sorted(s)) for s in sel)


def montar(P, c=None, so=None):
    """os jogos indicados para as probabilidades P (14 x 3). so = conjunto de tipos (None = todos)."""
    P = np.asarray(P, dtype=float)
    out = {}
    novos = lado_a_lado(P, c, so)
    if so is not None and not (set(so) - set(novos)):
        return novos
    out.update(novos)
    for tipo, (d, t) in (("minima", (1, 0)), ("cartela_644", (4, 4)), ("base_4d5t", (4, 5))):
        sel = c2.cartela(P, d, t)
        cov = [P[i, list(s)].sum() for i, s in enumerate(sel)]
        p14 = float(np.prod(cov))
        out[tipo] = {"vols": [sel], "custo": 2 ** d * 3 ** t * 2, "p14": p14,
                     "p13": p14 + sum((1 - c) * p14 / c for c in cov if c < 1)}
    s = dd.cartela_simples(P.tolist(), 200)
    out["simples_200"] = {"vols": [s["sel"]], "custo": s["custo"], "p14": s["p14"], "p13": s["p13"]}
    e = dd.espalhado(P.tolist(), 200)
    out["espalhado_200"] = {"vols": [[{a[j], b[j]} for j in range(14)] for a, b in e["volantes"]],
                            "custo": e["custo"], "p14": e["p14"], "p13": e["p13"]}
    return out


def lado_a_lado(P, c, so=None):
    """máxima chance de 14 × valor moderado, R$ 200 e R$ 2.592 (pares de combinações -> volantes de 1 duplo)."""
    out = {}
    try:
        import combinacao_ideal as ci
        import valor_moderado as vm
    except Exception as e:  # pragma: no cover
        print("lado a lado indisponivel:", e)
        return out
    for v in (200, 2592):
        for tipo, f in ((f"max14_{v}", lambda v=v: ci.max_14(P.tolist(), v)),
                        (f"moderado_{v}", lambda v=v: vm.montar(c, P.tolist(), v)["vols"] if c else None)):
            if so is not None and tipo not in so:
                continue
            try:
                vols = f()
            except Exception as e:
                print(f"{tipo}: {e}")
                continue
            if not vols:
                continue
            p14, p13 = ci.metricas(vols, P.tolist())
            out[tipo] = {"vols": [[{ci.dig(a, i), ci.dig(b, i)} for i in range(14)] for a, b in vols],
                         "custo": 4 * len(vols), "p14": p14, "p13": p13}
    return out


def ler_registro():
    """ultima previsao registrada de cada concurso (a que valia na hora dos jogos)."""
    ult, linhas = {}, defaultdict(list)
    if not os.path.exists(REGISTRO):
        return {}
    for r in csv.DictReader(open(REGISTRO, encoding="utf-8")):
        if r.get("versao") not in ("provisoria", "oficial", "atualizacao"):
            continue
        c = int(r["concurso"])
        linhas[(c, r["gerado_em_utc"])].append(r)
        if c not in ult or r["gerado_em_utc"] > ult[c]:
            ult[c] = r["gerado_em_utc"]
    out = {}
    for c, g in ult.items():
        js = sorted(linhas[(c, g)], key=lambda r: int(r["jogo"]))
        if len(js) == 14:
            out[c] = {"versao": js[0]["versao"], "em": g,
                      "P": [[float(r["p1"]), float(r["px"]), float(r["p2"])] for r in js]}
    return out


def ler_indicados():
    if not os.path.exists(INDICADOS):
        return []
    return list(csv.DictReader(open(INDICADOS, encoding="utf-8")))


def gravar_indicados(c, prev, fonte):
    ja = {r["tipo"] for r in ler_indicados() if r["concurso"] == str(c) and r["previsao_em_utc"] == prev["em"]}
    faltam = {t for t, _ in TIPOS} - ja
    if not faltam:
        return 0
    agora = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    linhas = []
    for tipo, x in montar(prev["P"], c, None if not ja else faltam).items():
        if tipo in ja:
            continue
        linhas.append({"concurso": c, "tipo": tipo, "versao": prev["versao"], "previsao_em_utc": prev["em"],
                       "custo": x["custo"], "p14": round(x["p14"], 6), "p13": round(x["p13"], 6),
                       "marcas": "|".join(txt(v) for v in x["vols"]), "fonte": fonte, "congelado_em_utc": agora})
    os.makedirs(os.path.dirname(INDICADOS), exist_ok=True)
    novo = not os.path.exists(INDICADOS)
    with open(INDICADOS, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if novo:
            w.writeheader()
        w.writerows(linhas)
    return len(linhas)


def resultados():
    H = json.load(open(HIST, encoding="utf-8"))["concursos"]
    res, prov = {}, {}
    for k, c in H.items():
        js = sorted(c["jogos"], key=lambda j: j["nuSequencial"])
        if len(js) == 14 and all(j.get("nuGolEquipeUm") is not None for j in js):
            res[int(k)] = [0 if j["nuGolEquipeUm"] > j["nuGolEquipeDois"] else
                           (1 if j["nuGolEquipeUm"] == j["nuGolEquipeDois"] else 2) for j in js]
            if c.get("provisorio"):
                prov[int(k)] = c.get("fonte", "reserva")
    return res, prov


def premio(vols, res, Rt):
    """premio de um jogo (lista de volantes); None se o rateio ainda nao saiu."""
    if not Rt or not Rt.get("pool_14"):
        return None
    # entrando no rateio: o bolo dividido pelos ganhadores reais + nos; valor liquido (30% de IR acima da isencao)
    p14 = float(c3.liquido(Rt["pool_14"] / (Rt.get("ganhadores_14", 0) + 1)))
    p13 = float(c3.liquido(Rt["pool_13"] / (Rt.get("ganhadores_13", 0) + 1)))
    tot = 0.0
    for cart in vols:
        ok = [res[j] in cart[j] for j in range(14)]
        er = ok.count(False)
        if er == 0:
            tot += p14 + sum(len(s) - 1 for s in cart) * p13
        elif er == 1:
            tot += len(cart[ok.index(False)]) * p13
    return tot


def pontos(vols, res):
    pts = [sum(res[j] in cart[j] for j in range(14)) for cart in vols]
    return max(pts), sum(p >= 13 for p in pts), sum(p == 14 for p in pts)


def ler_vols(marcas):
    return [[set(R.index(k) for k in m) for m in v.split(";")] for v in marcas.split("|")]


def registrar():
    import camada1
    import calendario
    c = camada1.concurso_aberto()
    prev = ler_registro().get(c)
    if not prev:
        print(f"conferencia: concurso {c} sem previsao registrada ainda")
        return
    if calendario.versao_do_concurso(c) is None:
        print(f"conferencia: concurso {c} fora da janela (jogos ja comecaram) - nada congelado")
        return
    n = gravar_indicados(c, prev, "previsao registrada")
    print(f"conferencia: concurso {c}, previsao {prev['versao']} de {prev['em']}: "
          + (f"{n} jogos indicados congelados" if n else "ja congelada"))


def ao_vivo(res, prov, rat):
    reg = ler_registro()
    for c in sorted(reg):  # previsao registrada antes dos jogos: congela o que faltar (ex.: 1285, 1286, tipos novos)
        if c in res:
            gravar_indicados(c, reg[c], "reconstruído da previsão registrada antes dos jogos")
    por = defaultdict(dict)
    for r in ler_indicados():  # a ultima previsao congelada de cada concurso
        c = int(r["concurso"])
        if r["tipo"] not in por[c] or r["previsao_em_utc"] >= por[c][r["tipo"]]["previsao_em_utc"]:
            por[c][r["tipo"]] = r
    linhas = []
    for c in sorted(por, reverse=True):
        item = {"c": c, "versao": next(iter(por[c].values()))["versao"],
                "previsao_em": next(iter(por[c].values()))["previsao_em_utc"],
                "fonte": next(iter(por[c].values()))["fonte"], "provisorio": prov.get(c),
                "resultado": "".join(R[k] for k in res[c]) if c in res else None, "jogos": {}}
        for tipo, _ in TIPOS:
            r = por[c].get(tipo)
            if not r:
                continue
            vols = ler_vols(r["marcas"])
            x = {"custo": float(r["custo"]), "p14": float(r["p14"]), "p13": float(r["p13"]),
                 "marcas": r["marcas"].split("|")[0] if len(vols) == 1 else None, "volantes": len(vols)}
            if c in res:
                mx, n13, n14 = pontos(vols, res[c])
                x.update(pontos=mx, vol13=n13, vol14=n14, premio=premio(vols, res[c], rat.get(c)))
            item["jogos"][tipo] = x
        linhas.append(item)
    return linhas


def simulado(res, rat):
    odds = c2.odds_por_concurso()
    esp = {}
    arq = os.path.join(AQUI, "historico_desdobre.csv")
    if os.path.exists(arq):
        esp = {int(r["concurso"]): int(r["pontos_espalhado"]) for r in csv.DictReader(open(arq))}
    acum = {t: {"n": 0, "pts": 0, "c13": 0, "c14": 0, "gasto": 0.0, "premios": 0.0, "n_rateio": 0,
                "dist": Counter()} for t, _ in TIPOS}
    detalhe = []
    for c in sorted(set(odds) & set(res)):
        if len(odds[c]) < 14:
            continue
        P = c3.P_de(odds[c])
        linha = {"c": c, "data": next((o.get("data_jogo") for o in odds[c].values() if o.get("data_jogo")), ""),
                 "fav": sum(res[c][j] == int(np.argmax(P[j])) for j in range(14)), "pts": {}, "premio": {}}
        for tipo, (d, t) in (("minima", (1, 0)), ("cartela_644", (4, 4)), ("base_4d5t", (4, 5))):
            sel = c2.cartela(P, d, t)
            linha["pts"][tipo], linha["premio"][tipo] = somar(acum[tipo], [[set(s) for s in sel]], res[c], rat.get(c),
                                                              2 ** d * 3 ** t * 2)
        s = dd.cartela_simples(P.tolist(), 200)
        linha["pts"]["simples_200"], linha["premio"]["simples_200"] = somar(
            acum["simples_200"], [[set(x) for x in s["sel"]]], res[c], rat.get(c), s["custo"])
        if c in esp:
            linha["pts"]["espalhado_200"] = esp[c]
        detalhe.append(linha)
        if c in esp:  # espalhado: pontos do melhor volante ja calculados no historico_desdobre.csv
            a = acum["espalhado_200"]
            a["n"] += 1
            a["pts"] += esp[c]
            a["c13"] += esp[c] >= 13
            a["c14"] += esp[c] == 14
            a["dist"][esp[c]] += 1
    out = {}
    for t, a in acum.items():
        if not a["n"]:
            continue
        out[t] = {"concursos": a["n"], "pontos_medios": round(a["pts"] / a["n"], 2), "fez_13_ou_14": a["c13"],
                  "fez_14": a["c14"], "distribuicao": {str(k): v for k, v in sorted(a["dist"].items())},
                  "gasto": round(a["gasto"]) if a["n_rateio"] else None,
                  "premios": round(a["premios"]) if a["n_rateio"] else None,
                  "retorno": round(a["premios"] / a["gasto"], 3) if a["gasto"] else None}
    return out, sorted(detalhe, key=lambda x: -x["c"])


def somar(a, vols, res, Rt, custo):
    mx, _, _ = pontos(vols, res)
    a["n"] += 1
    a["pts"] += mx
    a["c13"] += mx >= 13
    a["c14"] += mx == 14
    a["dist"][mx] += 1
    pr = premio(vols, res, Rt)
    if pr is not None:
        a["n_rateio"] += 1
        a["gasto"] += custo
        a["premios"] += pr
    return mx, (round(pr) if pr else 0)


def brl(v):
    return "—" if v is None else f"R$ {v:,.0f}".replace(",", ".")


def conferir():
    res, prov = resultados()
    rat = c2.rateio()
    vivo = ao_vivo(res, prov, rat)
    sim, detalhe = simulado(res, rat)
    md = ["# Conferência do motor", "",
          "Pontos que cada jogo indicado pelo motor fez. **Ao vivo** = jogos congelados no momento da previsão "
          "(`motor/apostas/indicados.csv`, nunca reescrito). **Simulado** = o mesmo motor nos concursos antigos, "
          "só com as odds de antes do jogo.", "", "## Ao vivo", "",
          "| Concurso | Previsão | Resultado | " + " | ".join(n for _, n in TIPOS) + " |",
          "|---|---|---|" + "---|" * len(TIPOS)]
    for it in vivo:
        cel = []
        for t, _ in TIPOS:
            x = it["jogos"].get(t)
            if not x or "pontos" not in x:
                cel.append("aguardando")
                continue
            s = f"**{x['pontos']}**" + (f" ({x['vol13']} vol. 13+)" if x["volantes"] > 1 and x["vol13"] else "")
            if x.get("premio"):
                s += f" · {brl(x['premio'])}"
            cel.append(s)
        tag = f" ({it['provisorio']}, provisório)" if it["provisorio"] else ""
        md.append(f"| {it['c']}{tag} | {it['versao']} | {it['resultado'] or '—'} | " + " | ".join(cel) + " |")
    md += ["", "## Simulado no histórico", "",
           "| Jogo | Custo | Concursos | Pontos médios | Fez 13 ou 14 | Fez 14 | Gasto | Prêmios | Retorno |",
           "|---|---|---|---|---|---|---|---|---|"]
    custos = {"minima": 4, "simples_200": "até 200", "espalhado_200": 200, "cartela_644": 2592, "base_4d5t": 7776}
    for t, n in TIPOS:
        x = sim.get(t)
        if x:
            md.append(f"| {n} | R$ {custos[t]} | {x['concursos']} | {x['pontos_medios']} | {x['fez_13_ou_14']} | "
                      f"{x['fez_14']} | {brl(x['gasto'])} | {brl(x['premios'])} | "
                      + (f"{x['retorno']:.0%}" if x["retorno"] is not None else "—") + " |")
    md += ["", "Prêmio pelo rateio oficial da Caixa, entrando como mais um ganhador e já descontado o imposto de "
           "renda (30% acima da isenção). Retorno = prêmios ÷ gasto: abaixo de 100% perde dinheiro em média; um único "
           "14 com poucos ganhadores pode mudar o retorno inteiro (ver o detalhe por concurso no painel). O espalhado não entra no cálculo de "
           "prêmio do simulado (só os pontos do melhor volante)."]
    open(os.path.join(AQUI, "conferencia.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"gerado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "tipos": dict(TIPOS),
               "ao_vivo": vivo, "simulado": sim,
               "simulado_concursos": detalhe}, open(SAIDA_JSON, "w", encoding="utf-8"), ensure_ascii=False)
    print("\n".join(md))


if __name__ == "__main__":
    registrar() if len(sys.argv) > 1 and sys.argv[1] == "registrar" else conferir()
