"""
Placar ao vivo do concurso aberto (FotMob), para o painel oficial.

Le os jogos do concurso aberto (coleta/dados/sentinela_aberto.csv: match_id de cada jogo) e grava
docs/dados/ao_vivo.json com placar, situacao e o resultado provisorio (1, X ou 2), mais os pontos que
cada jogo nosso faz na hora. So consulta quando ha jogo na janela (15 min antes do inicio ate 3h depois),
para nao pesar. Uso: python coleta/ao_vivo.py [--forcar]
"""
import csv
import datetime
import json
import os
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import resultados_espn as espn  # reserva quando a FotMob nao responde
except Exception:  # pragma: no cover
    espn = None

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ABERTO = os.path.join(RAIZ, "coleta", "dados", "sentinela_aberto.csv")
SAIDA = os.path.join(RAIZ, "docs", "dados", "ao_vivo.json")
FOT = "https://www.fotmob.com/api/data"
HEAD = {"User-Agent": "Mozilla/5.0 (painel pessoal; consulta leve)"}


REGISTRO = os.path.join(RAIZ, "motor", "registro_previsoes.csv")


def jogos_abertos():
    linhas = list(csv.DictReader(open(ABERTO, encoding="utf-8"))) if os.path.exists(ABERTO) else []
    c = max([int(r["concurso"]) for r in linhas] or [0])
    js = {}
    for r in linhas:  # o arquivo acumula coletas; fica a mais recente de cada jogo
        if int(r["concurso"]) == c and r.get("match_id"):
            js[int(r["jogo"])] = r
    # a FotMob pode nao ter achado o concurso novo: entao a grade vem do registro e o placar so da ESPN
    c_reg = max([int(r["concurso"]) for r in csv.DictReader(open(REGISTRO, encoding="utf-8"))] or [0]) \
        if os.path.exists(REGISTRO) else 0
    if espn and c_reg > c:
        c, js = c_reg, {}
        for gr in espn.grade(c_reg):
            js[gr["jogo"]] = {"mandante": gr["mandante"], "visitante": gr["visitante"], "inicio_utc": "",
                              "match_id": "", "liga": gr["liga"], "_g": gr}
    return (c or None), js


def na_janela(js, agora):
    if any(not r.get("inicio_utc") for r in js.values()):  # sem horario: consulta no fim de semana
        return agora.weekday() in (5, 6, 0)
    for r in js.values():
        try:
            ini = datetime.datetime.strptime(r["inicio_utc"], "%Y-%m-%dT%H:%MZ")
        except Exception:
            continue
        if ini - datetime.timedelta(minutes=15) <= agora <= ini + datetime.timedelta(hours=3):
            return True
    return False


def pela_espn(r, g):
    """placar pela ESPN (a FotMob passou a recusar a consulta direta em nov/2026)."""
    if not espn:
        return False
    if r.get("_g"):
        jogo = r["_g"]
    else:
        try:
            ini = datetime.datetime.strptime(r["inicio_utc"], "%Y-%m-%dT%H:%MZ")
        except Exception:
            return False
        tira = lambda x: re_sub(x)  # noqa: E731
        jogo = {"inicio": ini, "casa": [x for x in (r.get("fot_casa"), tira(r["mandante"])) if x],
                "fora": [x for x in (r.get("fot_fora"), tira(r["visitante"])) if x]}
    liga = espn.chave_liga(r.get("liga"))
    ev = None
    for grupo in ([liga] if liga else [], [l for l in espn.TODAS if l != liga]):
        cands = [e for l in grupo for d in espn.dias_jogo(jogo, []) for e in espn.eventos(l, d)]
        ev, _ = espn.casar(jogo, cands)
        if ev:
            break
    if not ev:
        return False
    st = ev["status"]
    if st in ("STATUS_SCHEDULED", "STATUS_PRE"):
        g["situacao"] = "não começou"
        return True
    if "POSTPONED" in st or "CANCELED" in st or "CANCELLED" in st:
        g["situacao"] = "cancelado"
        return True
    gc, gf = espn.placar_loteca(ev) if ev["encerrado"] else (int(ev["gc"]), int(ev["gf"]))
    g["placar"] = [gc, gf]
    g["resultado"] = "1" if gc > gf else ("X" if gc == gf else "2")
    g["situacao"] = "encerrado" if ev["encerrado"] else ("intervalo" if "HALF" in st else "ao vivo")
    g["fonte"] = "espn"
    return True


def re_sub(x):
    import re
    return re.sub(r"/[A-Z]{2}$", "", x or "")


def main():
    forcar = "--forcar" in sys.argv
    c, js = jogos_abertos()
    if not c:
        return
    agora = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    anterior = json.load(open(SAIDA)) if os.path.exists(SAIDA) else {}
    if not forcar and anterior.get("concurso") == c and not na_janela(js, agora):
        print("ao vivo: nenhum jogo na janela agora")
        return
    out = {"concurso": c, "atualizado_utc": agora.strftime("%Y-%m-%dT%H:%MZ"), "jogos": []}
    for j in sorted(js):
        r = js[j]
        g = {"jogo": j, "mandante": r["mandante"], "visitante": r["visitante"], "inicio_utc": r["inicio_utc"],
             "situacao": "não começou", "placar": None, "resultado": None, "match_id": r["match_id"]}
        try:
            if not r.get("match_id") or r["match_id"].startswith("espn:"):
                raise ValueError("sem jogo da FotMob")
            d = requests.get(f"{FOT}/matchDetails?matchId={r['match_id']}", headers=HEAD, timeout=30).json()
            st = d.get("header", {}).get("status", {})
            tm = d.get("header", {}).get("teams", [])
            if st.get("started") and len(tm) == 2:
                gc, gf = tm[0].get("score"), tm[1].get("score")
                g["placar"] = [gc, gf]
                g["resultado"] = "1" if gc > gf else ("X" if gc == gf else "2")
                g["situacao"] = "encerrado" if st.get("finished") else \
                    ("ao vivo " + "".join(ch for ch in str((st.get("liveTime") or {}).get("short") or "") if ch.isprintable() and ch not in "\u200e\u200f")).strip()
            if st.get("cancelled"):
                g["situacao"] = "cancelado"
            if not st:
                raise ValueError("FotMob sem dados")
        except Exception:
            if not pela_espn(r, g):
                g["situacao"] = "sem dados agora"
        out["jogos"].append(g)
        time.sleep(0.4)
    json.dump(out, open(SAIDA, "w"), ensure_ascii=False, indent=1)
    print(f"ao vivo: concurso {c}, {sum(g['situacao'] == 'encerrado' for g in out['jogos'])} encerrados, "
          f"{sum(g['situacao'].startswith('ao vivo') for g in out['jogos'])} em andamento")


if __name__ == "__main__":
    main()
