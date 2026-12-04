"""
Loterias externas (Svenska Spel): Stryktipset e Europatipset, rodada a rodada.

Para cada rodada encerrada grava em coleta/dados/svenska_rodadas.jsonl (só acrescenta):
  produto, rodada, fechamento, arrecadação líquida, e para cada um dos 13 jogos as odds de abertura,
  a distribuição OFICIAL do público no fechamento ("svenskaFolket") e o resultado; mais ganhadores e prêmio
  das faixas de 13, 12, 11 e 10 acertos.

Uso:
  python coleta/svenska.py            # completa as rodadas que faltam (desde a 1ª rodada com odds)
  python coleta/svenska.py --ate N    # para no máximo N rodadas novas por produto
Banco de prova do estudo H4 (motor/lab_externas.py).
"""
import json
import os
import sys
import time
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join(AQUI, "dados", "svenska_rodadas.jsonl")
API = "https://api.spela.svenskaspel.se/draw/1/%s/draws"
PRODUTOS = {"stryktipset": 4720, "europatipset": 2051}   # primeiras rodadas com odds na API


def num(s):
    if s in (None, ""):
        return None
    return float(str(s).replace(",", "."))


def pegar(url):
    for t in range(4):
        try:
            return json.load(urllib.request.urlopen(url, timeout=40))
        except Exception:
            time.sleep(2 + 3 * t)
    return None


def compactar(prod, draw, result):
    """rodada da API -> dicionário compacto, ou None se não serve (cancelada, sem odds, sem público)."""
    if not draw or not result or result.get("cancelled"):
        return None
    jogos = []
    for e in draw.get("drawEvents") or []:
        if e.get("cancelled"):
            return None
        o = e.get("startOdds") or e.get("odds") or {}
        sf = e.get("svenskaFolket") or {}
        m = e.get("match") or {}
        ft = [x for x in (m.get("result") or []) if x.get("sportEventResultType") == "Fulltime"]
        odds = [num(o.get("one")), num(o.get("x")), num(o.get("two"))]
        pub = [num(sf.get("refOne") or sf.get("one")), num(sf.get("refX") or sf.get("x")),
               num(sf.get("refTwo") or sf.get("two"))]
        if not ft or None in odds or None in pub or min(odds) <= 1:
            return None
        h, a = int(ft[0]["home"]), int(ft[0]["away"])
        jogos.append({"odds": odds, "publico": pub, "res": "1" if h > a else ("X" if h == a else "2"),
                      "jogo": e.get("eventDescription", ""), "liga": ((m.get("league") or {}).get("name") or "")})
    if len(jogos) != 13:
        return None
    faixas = {}
    for f in result.get("distribution") or []:
        nome = f.get("name", "")
        if nome[:2].isdigit():
            faixas[nome[:2]] = [int(f.get("winners") or 0), num(f.get("amount")) or 0.0]
    if "13" not in faixas:
        return None
    return {"produto": prod, "rodada": draw["drawNumber"], "fechamento": draw.get("regCloseTime"),
            "vendas": num(result.get("currentNetSale") or draw.get("currentNetSale")),
            "preco": num(draw.get("rowPrice")) or 1.0, "jogos": jogos, "faixas": faixas}


def ja_salvas():
    s = set()
    if os.path.exists(ARQ):
        for l in open(ARQ, encoding="utf-8"):
            x = json.loads(l)
            s.add((x["produto"], x["rodada"]))
    return s


def ultima_aberta(prod):
    d = pegar(API % prod) or {}
    nums = [x["drawNumber"] for x in d.get("draws", [])]
    return min(nums) if nums else None


def main():
    ate = int(sys.argv[sys.argv.index("--ate") + 1]) if "--ate" in sys.argv else 10 ** 9
    feitas = ja_salvas()
    with open(ARQ, "a", encoding="utf-8") as f:
        for prod, ini in PRODUTOS.items():
            fim = (ultima_aberta(prod) or ini) - 1
            novas = 0
            for n in range(ini, fim + 1):
                if (prod, n) in feitas or novas >= ate:
                    continue
                d, r = pegar(f"{API % prod}/{n}"), pegar(f"{API % prod}/{n}/result")
                x = compactar(prod, (d or {}).get("draw"), (r or {}).get("result"))
                novas += 1
                if x:
                    f.write(json.dumps(x, ensure_ascii=False) + "\n")
                    f.flush()
                time.sleep(0.25)
            print(prod, "novas:", novas)


if __name__ == "__main__":
    main()
