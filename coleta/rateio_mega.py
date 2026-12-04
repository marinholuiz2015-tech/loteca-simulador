"""
Rateio de reserva (Mega Loterias), para quando a API da Caixa bloqueia o GitHub (403 desde 27/11/2026).

Sem rateio, a camada 3 (quanto apostar, cofrinho), o valor moderado e o placar financeiro ficam com dado atrasado.
A página de resultados da Mega Loterias traz, para cada concurso, os mesmos números oficiais da Caixa: ganhadores e
prêmio do 14 e do 13, arrecadação, prêmio estimado e acumulados. Conferido com a Caixa em 24 concursos
(1261–1284): todos os campos iguais.

Grava em coleta/dados/rateio_caixa.csv (mesmas colunas) só os concursos que ainda não estão lá. Também grava o
prêmio estimado do concurso aberto em coleta/dados/premio_estimado.csv.
Uso: python coleta/rateio_mega.py [--conferir]
"""
import csv
import json
import os
import re
import sys
from datetime import datetime, timezone

import requests

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")
SAIDA = os.path.join(PASTA, "rateio_caixa.csv")
ESTIMADO = os.path.join(PASTA, "premio_estimado.csv")
BASE = "https://www.megaloterias.com.br/loteca"
HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128.0 Safari/537.36"}
CAMPOS = ["concurso", "data", "ganhadores_14", "premio_14", "ganhadores_13", "premio_13", "pool_14", "pool_13",
          "arrecadacao", "acumulado_proximo", "estimado_proximo"]


def pagina(url):
    r = requests.get(url, headers=HEAD, timeout=30)
    r.raise_for_status()
    return r.text.replace('\\"', '"').replace("\\\\", "\\")


def sorteios(texto):
    out = {}
    for m in re.finditer(r'\{"drawID":\d+,"lotteryID":6,"drawNumber":(\d+).*?"drawDay":"[^"]*"\}', texto):
        try:
            d = json.loads(m.group(0))
            out[int(d["drawNumber"])] = d
        except ValueError:
            continue
    return out


def aberto(texto):
    """(concurso, prêmio estimado) do próximo concurso, na página principal."""
    m = re.search(r"Concurso<!-- --> <span[^>]*>(\d+)</span>.*?Prêmio estimado<!-- --> <span[^>]*>R\$\s*([\d.,]+)", texto, re.S)
    if not m:
        return None, None
    return int(m.group(1)), float(m.group(2).replace(".", "").replace(",", "."))


def linha(n, d, todos, est_aberto):
    try:
        fx = {p["prizeLevel"]: p for p in d["drawResults"][0]["drawPrizes"]}
        g14, v14, g13, v13 = fx[1]["winners"], fx[1]["prize"], fx[2]["winners"], fx[2]["prize"]
    except (KeyError, IndexError, TypeError):
        return None  # concurso ainda sem apuração
    acum = sum(a["amount"] for a in d.get("drawAccumulations") or [] if a.get("description", "").strip() == "Acumulado próximo concurso")
    prox = todos.get(n + 1, {}).get("estimatedPrize") or (est_aberto if est_aberto else 0)
    data = (d.get("drawDate") or "")[:10]
    return {"concurso": n, "data": f"{data[8:10]}/{data[5:7]}/{data[:4]}" if data else "",
            "ganhadores_14": g14, "premio_14": v14, "ganhadores_13": g13, "premio_13": v13,
            "pool_14": round(g14 * v14 if g14 else acum, 2), "pool_13": round(g13 * v13, 2),
            "arrecadacao": d.get("collectedAmount") or 0, "acumulado_proximo": round(acum, 2), "estimado_proximo": prox}


def brl(v, casas=0):
    t = f"{v:,.{casas}f}"
    return "R$ " + t.replace(",", "_").replace(".", ",").replace("_", ".")


def ler():
    if not os.path.exists(SAIDA):
        return {}
    return {int(r["concurso"]): r for r in csv.DictReader(open(SAIDA, encoding="utf-8"))}


def main():
    conferir = "--conferir" in sys.argv
    dados = ler()
    home = pagina(BASE)
    n_aberto, est = aberto(home)
    todos = sorteios(home)
    ultimo = max(todos) if todos else (n_aberto - 1 if n_aberto else None)
    if not ultimo:
        print("rateio de reserva: pagina sem sorteios")
        return
    todos.update(sorteios(pagina(f"{BASE}/resultados/{ultimo}")))
    if n_aberto and est:
        novo = not os.path.exists(ESTIMADO)
        with open(ESTIMADO, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if novo:
                w.writerow(["concurso", "premio_estimado", "fonte", "coletado_em_utc"])
            w.writerow([n_aberto, est, "megaloterias", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")])
        print(f"concurso aberto {n_aberto}: prêmio estimado {brl(est)}")
    difs, novos = 0, 0
    for n in sorted(todos):
        li = linha(n, todos[n], todos, est if n + 1 == n_aberto else None)
        if not li:
            continue
        if n in dados:
            if conferir:
                for k in ("ganhadores_14", "premio_14", "ganhadores_13", "premio_13", "arrecadacao"):
                    if abs(float(dados[n][k]) - float(li[k])) > 0.01:
                        difs += 1
                        print(f"  diferença {n} {k}: caixa {dados[n][k]} x mega {li[k]}")
            elif n + 1 == n_aberto and not float(dados[n].get("estimado_proximo") or 0) and est:
                dados[n]["estimado_proximo"] = est  # completa a estimativa do concurso aberto
            continue
        dados[n] = li
        novos += 1
        print(f"concurso {n}: 14 = {li['ganhadores_14']} ganhadores ({brl(li['premio_14'], 2)}), "
              f"13 = {li['ganhadores_13']} ({brl(li['premio_13'], 2)}), arrecadação {brl(li['arrecadacao'])}")
    if conferir:
        print(f"conferência com a Caixa: {difs} diferença(s)")
    with open(SAIDA, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        for c in sorted(dados):
            w.writerow({k: dados[c].get(k, "") for k in CAMPOS})
    print(f"rateio de reserva: {novos} concurso(s) novo(s), {len(dados)} no total")


if __name__ == "__main__":
    main()
