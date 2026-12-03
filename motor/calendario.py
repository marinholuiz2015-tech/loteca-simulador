"""
Calendario das previsoes, pelo horario do PRIMEIRO JOGO do concurso (nao mais so pelo dia da semana).

Antes: terca/quarta = provisoria, quinta/sexta = oficial, sabado ate 15h = atualizacao. Isso so funciona com
jogos no fim de semana: no concurso 1286 (jogos na quarta) a previsao "oficial" nunca saiu e a de quinta
chegaria depois dos jogos.

Agora, com h = horas ate o primeiro jogo do concurso:
  h <= 0          -> nao registra (os jogos ja comecaram)
  0 < h <= 8      -> atualizacao (ultima leitura antes da bola rolar: sabado de manha ou quarta de manha)
  8 < h <= 60     -> OFICIAL (quinta/sexta num fim de semana; segunda/terca num concurso de quarta)
  h > 60          -> quinta/sexta = oficial (especialistas e boloes fecham na quinta); outros dias = provisoria
Sem o horario do primeiro jogo: a regra antiga do dia da semana.
"""
import csv
import os
from datetime import datetime, timedelta, timezone

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
DADOS = os.path.join(REPO, "coleta", "dados")


def primeiro_jogo(c):
    """horario (UTC, sem fuso) do primeiro jogo do concurso, pela sentinela (FotMob ou ESPN)."""
    arq = os.path.join(DADOS, "sentinela_aberto.csv")
    inis = []
    if os.path.exists(arq):
        for r in csv.DictReader(open(arq, encoding="utf-8")):
            if r.get("concurso") == str(c) and r.get("inicio_utc"):
                try:
                    inis.append(datetime.strptime(r["inicio_utc"], "%Y-%m-%dT%H:%MZ"))
                except ValueError:
                    pass
    return min(inis) if inis else None


def versao_por_dia(agora_br):
    d = agora_br.weekday()
    if d in (1, 2):
        return "provisoria"
    if d in (3, 4):
        return "oficial"
    if d == 5 and agora_br.hour < 15:
        return "atualizacao"
    return None


def versao(agora_utc=None, inicio=None):
    agora_utc = (agora_utc or datetime.now(timezone.utc)).replace(tzinfo=None)
    agora_br = agora_utc - timedelta(hours=3)
    if inicio is None:
        return versao_por_dia(agora_br)
    h = (inicio - agora_utc).total_seconds() / 3600
    if h <= 0:
        return None
    if h <= 8:
        return "atualizacao"
    if h <= 60:
        return "oficial"
    return "oficial" if agora_br.weekday() in (3, 4) else "provisoria"


def versao_do_concurso(c, agora_utc=None):
    return versao(agora_utc, primeiro_jogo(c))
