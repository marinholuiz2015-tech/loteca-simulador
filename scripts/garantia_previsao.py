"""
Garantia da previsao: confere se a previsao que o calendario pede ja foi registrada e, se nao foi, dispara a
coleta semanal na hora (workflow_dispatch).

Por que existe: o GitHub atrasa ou pula horarios agendados (28/11: rodada de sabado pulada; 03/12: a previsao
oficial de quinta nao rodou ate a noite). E concurso de meio de semana (1286, jogos na quarta) nao tinha
nenhum horario agendado antes dos jogos.

O que faz (leve, ~1-2 min; roda varias vezes ao dia pelo workflow garantia_previsao.yml):
  1. le a grade do concurso aberto no Guia da Loteria (sem gravar nada);
  2. descobre o horario do primeiro jogo (sentinela gravada ou ESPN);
  3. pergunta ao calendario (motor/calendario.py) qual previsao vale agora;
  4. se essa versao ainda nao esta no registro (motor/registro_previsoes.csv) para o concurso e a coleta nao
     esta rodando, dispara a coleta (sem o treino pesado de segunda).
Uso: python scripts/garantia_previsao.py [--simular]
"""
import csv
import datetime as dt
import json
import os
import sys

import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "motor"))
sys.path.insert(0, os.path.join(RAIZ, "coleta"))
sys.path.insert(0, os.path.join(RAIZ, "coleta", "sentinela"))
import calendario  # noqa: E402

REGISTRO = os.path.join(RAIZ, "motor", "registro_previsoes.csv")
HIST = os.path.join(RAIZ, "data", "historico_cef.json")
WORKFLOW = "coleta_semanal.yml"


def grade_guia():
    import guia_loteria as g
    try:
        r = requests.get(g.URL, headers=g.UA, timeout=40)
        r.raise_for_status()
        c, linhas = g.ler_pagina(r.text)
        return c, [(l["jogo"], l["mandante"], l["visitante"]) for l in linhas]
    except Exception as e:
        print(f"Guia da Loteria indisponivel: {e}")
        return None, []


def encerrado(c):
    try:
        return str(c) in json.load(open(HIST, encoding="utf-8"))["concursos"]
    except Exception:
        return False


def primeiro_jogo(c, jogos):
    ini = calendario.primeiro_jogo(c)
    if ini or not jogos:
        return ini
    import espn_fatos
    hoje = dt.date.today()
    datas = [hoje + dt.timedelta(days=k) for k in range(-1, 8)]
    inis = []
    for _, m, v in jogos:
        ev, _ = espn_fatos.achar(m, v, datas)
        if ev and ev.get("data"):
            inis.append(dt.datetime.strptime(ev["data"][:16], "%Y-%m-%dT%H:%M"))
    return min(inis) if inis else None


def registradas(c):
    out = set()
    if os.path.exists(REGISTRO):
        for r in csv.DictReader(open(REGISTRO, encoding="utf-8")):
            if r.get("concurso") == str(c):
                out.add(r.get("versao"))
    return out


def gh(metodo, caminho, **kw):
    tok, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not tok or not repo:
        return None
    return requests.request(metodo, f"https://api.github.com/repos/{repo}/{caminho}", timeout=30,
                            headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}, **kw)


def coleta_rodando():
    for st in ("in_progress", "queued"):
        r = gh("GET", f"actions/workflows/{WORKFLOW}/runs", params={"status": st, "per_page": 5})
        if r is not None and r.status_code == 200 and r.json().get("total_count"):
            return True
    return False


def coleta_recente(minutos=90):
    """houve coleta terminada ha pouco? (se ela nao registrou, disparar de novo na hora so repete o erro:
    espera a proxima rodada da garantia)"""
    r = gh("GET", f"actions/workflows/{WORKFLOW}/runs", params={"status": "completed", "per_page": 1})
    try:
        t = dt.datetime.strptime(r.json()["workflow_runs"][0]["updated_at"], "%Y-%m-%dT%H:%M:%SZ")
        return (dt.datetime.utcnow() - t).total_seconds() < minutos * 60
    except Exception:
        return False


def main():
    simular = "--simular" in sys.argv
    c, jogos = grade_guia()
    if not c:  # sem Guia: o maior concurso registrado ainda aberto
        cs = [int(r["concurso"]) for r in csv.DictReader(open(REGISTRO, encoding="utf-8"))] if os.path.exists(REGISTRO) else []
        c = max(cs) if cs else None
    if not c:
        print("garantia: nao sei qual e o concurso aberto")
        return
    if encerrado(c):
        print(f"garantia: concurso {c} ja encerrado (aguardando a grade do proximo)")
        return
    ini = primeiro_jogo(c, jogos)
    v = calendario.versao(None, ini)
    feitas = registradas(c)
    print(f"garantia: concurso {c}, primeiro jogo {ini:%d/%m %H:%M} UTC" if ini else f"garantia: concurso {c}, sem horario",
          f"| agora vale: {v or 'nada'} | ja registradas: {sorted(x for x in feitas if x) or 'nenhuma'}")
    if not v or v in feitas:
        print("garantia: nada a fazer")
        return
    if simular:
        print(f"garantia (simulacao): dispararia a coleta para registrar a previsao {v}")
        return
    if coleta_rodando():
        print("garantia: a coleta ja esta rodando ou na fila")
        return
    if coleta_recente():
        print("garantia: uma coleta terminou ha menos de 90 min sem registrar; tento de novo na proxima rodada")
        return
    r = gh("POST", f"actions/workflows/{WORKFLOW}/dispatches", json={"ref": "main", "inputs": {"treino": "nao"}})
    if r is None:
        print("garantia: sem GITHUB_TOKEN, nao disparei")
    elif r.status_code == 204:
        print(f"garantia: coleta disparada para registrar a previsao {v} do concurso {c}")
    else:
        print(f"garantia: falha ao disparar ({r.status_code}): {r.text[:200]}")
        sys.exit(1)


if __name__ == "__main__":
    main()
