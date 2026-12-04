"""
Alarme do sistema: confere se tudo rodou e, se algo falhou, abre (ou atualiza) um aviso no GitHub
("Alerta do sistema Loteca"). O GitHub manda e-mail ao dono do repositorio. Sem problemas, fecha o aviso.

Confere:
  - robos que falharam nas ultimas 26 h
  - coleta grande sem rodar com sucesso ha mais de 4 dias
  - sabado depois das 11h30: atualizacao de sabado ausente para o concurso da semana
  - noticias da semana sem nenhum fato lido pela IA
  - creditos da The Odds API acabando
  - chave da IA (Anthropic) perto de vencer (data em coleta/dados/chave_ia_vence.txt)
  - resultado ou rateio de concurso encerrado que nao chegou por nenhuma fonte (Caixa ou reserva)
Uso (no GitHub Actions, com GITHUB_TOKEN): python scripts/saude.py
"""
import csv
import datetime as dt
import json
import os

import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("GITHUB_REPOSITORY", "marinholuiz2015-tech/loteca-simulador")
API = f"https://api.github.com/repos/{REPO}"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
H = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"}
TITULO = "⚠ Alerta do sistema Loteca"


def vence_chave_ia():
    """data de vencimento da chave da IA: coleta/dados/chave_ia_vence.txt (AAAA-MM-DD); troque ao renovar a chave."""
    try:
        return dt.date.fromisoformat(open(os.path.join(RAIZ, "coleta", "dados", "chave_ia_vence.txt")).read().split()[0])
    except Exception:
        return dt.date(2026, 12, 24)


def fim_do_concurso(c):
    """horario (UTC) do ultimo jogo do concurso, pela grade gravada na sentinela."""
    try:
        t = [r["inicio_utc"] for r in csv.DictReader(open(os.path.join(RAIZ, "coleta", "dados", "sentinela_aberto.csv"),
                                                          encoding="utf-8")) if r.get("concurso") == str(c) and r.get("inicio_utc")]
        if t:
            return max(dt.datetime.fromisoformat(x.replace("Z", "+00:00")) for x in t)
    except Exception:
        pass
    # reserva (sentinela sem a grade, como no 1286 na pane da FotMob): a previsao sai antes dos jogos e todos
    # os jogos de um concurso cabem em 5 dias depois dela
    try:
        g = [r["gerado_em_utc"] for r in csv.DictReader(open(os.path.join(RAIZ, "motor", "saida", f"concurso_{c}.csv"),
                                                             encoding="utf-8")) if r.get("gerado_em_utc")]
        return min(dt.datetime.fromisoformat(x.replace("Z", "+00:00")) for x in g) + dt.timedelta(days=5) if g else None
    except Exception:
        return None


def atrasos(agora, c_aberto):
    """resultado (36 h depois do ultimo jogo) e rateio (60 h) do concurso anterior ao aberto, por qualquer fonte."""
    out = []
    c = int(c_aberto) - 1
    fim = fim_do_concurso(c)
    if not fim:
        return out
    try:
        hist = json.load(open(os.path.join(RAIZ, "data", "historico_cef.json"), encoding="utf-8")).get("concursos", {})
    except Exception:
        hist = {}
    if agora - fim > dt.timedelta(hours=36) and not (hist.get(str(c)) or {}).get("jogos"):
        out.append(f"O resultado do concurso {c} não chegou por nenhuma fonte (Caixa nem ESPN). "
                   "Digite as 14 letras em Actions › 'Resultado manual da Loteca'.")
    try:
        rat = {r.get("concurso") for r in csv.DictReader(open(os.path.join(RAIZ, "coleta", "dados", "rateio_caixa.csv"),
                                                              encoding="utf-8"))}
    except Exception:
        rat = set()
    if agora - fim > dt.timedelta(hours=60) and str(c) not in rat:
        out.append(f"O rateio do concurso {c} não chegou por nenhuma fonte (Caixa nem Mega Loterias): a conferência "
                   "fica sem prêmio e o modelo de ganhadores sem o dado da semana.")
    return out


def gh(metodo, url, **kw):
    r = requests.request(metodo, url, headers=H, timeout=30, **kw)
    return r.json() if r.content else {}


def problemas():
    agora = dt.datetime.now(dt.timezone.utc)
    brt = agora - dt.timedelta(hours=3)
    out = []
    runs = gh("GET", f"{API}/actions/runs", params={"per_page": 100}).get("workflow_runs", [])
    # robos que falharam (so a execucao mais recente de cada robo conta: se ja rodou bem depois, ok)
    ultimo = {}
    for r in runs:
        ultimo.setdefault(r["name"], r)
    for nome, r in ultimo.items():
        t = dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
        if r.get("conclusion") == "failure" and agora - t < dt.timedelta(hours=26) and "Alarme" not in nome:
            out.append(f"O robô **{nome}** falhou em {(t - dt.timedelta(hours=3)):%d/%m %H:%M}. [ver]({r['html_url']})")
    ok_coleta = [r for r in runs if r["path"].endswith("coleta_semanal.yml") and r.get("conclusion") == "success"]
    if ok_coleta:
        t = dt.datetime.fromisoformat(ok_coleta[0]["created_at"].replace("Z", "+00:00"))
        if agora - t > dt.timedelta(days=4):
            out.append(f"A coleta grande não roda com sucesso desde {(t - dt.timedelta(hours=3)):%d/%m %H:%M}.")
    painel = json.load(open(os.path.join(RAIZ, "docs", "dados", "painel.json"), encoding="utf-8"))
    sem = painel.get("semana") or {}
    if brt.weekday() == 5 and (brt.hour, brt.minute) >= (11, 30) and brt.hour < 15:
        if not sem.get("sabado"):
            out.append(f"Sábado {brt:%H:%M}: a atualização de sábado do concurso {sem.get('concurso')} ainda não saiu. "
                       "Dispare o robô 'Atualizacao de sabado' na aba Actions.")
    c = str(sem.get("concurso", ""))
    try:
        L = [r for r in csv.DictReader(open(os.path.join(RAIZ, "coleta", "dados", "noticias_aberto.csv"), encoding="utf-8"))
             if r.get("concurso") == c]
        if L:
            ult = max(r["coletado_em_utc"] for r in L)
            com = sum(1 for r in L if r["coletado_em_utc"] == ult and r.get("fatos_ia") not in ("", "[]", None))
            if com == 0:
                out.append(f"As notícias do concurso {c} foram coletadas, mas a IA não leu nenhum fato (chave da IA ou erro na leitura).")
    except FileNotFoundError:
        pass
    try:
        resto = int(float(open(os.path.join(RAIZ, "coleta", "dados", "odds_api_creditos.txt")).read().split()[0]))
        if resto < 40:
            out.append(f"Créditos da The Odds API acabando: restam {resto} (renovam todo mês).")
    except Exception:
        pass
    if c:
        out += atrasos(agora, c)
    vence = vence_chave_ia()
    faltam = (vence - brt.date()).days
    if 0 <= faltam <= 7:
        out.append(f"A chave da IA (ANTHROPIC_API_KEY) vence em {faltam} dia(s), em {vence:%d/%m}. Troque no GitHub em "
                   "Settings > Secrets e atualize a data em coleta/dados/chave_ia_vence.txt.")
    return out


def main():
    lista = problemas()
    abertos = [i for i in gh("GET", f"{API}/issues", params={"state": "open", "per_page": 50})
               if isinstance(i, dict) and i.get("title") == TITULO]
    if lista:
        corpo = "O alarme diário encontrou:\n\n" + "\n".join(f"- {x}" for x in lista)
        if abertos:
            gh("POST", f"{API}/issues/{abertos[0]['number']}/comments", json={"body": corpo})
        else:
            gh("POST", f"{API}/issues", json={"title": TITULO, "body": corpo})
        print("ALERTA:\n" + "\n".join(lista))
    else:
        for i in abertos:
            gh("POST", f"{API}/issues/{i['number']}/comments", json={"body": "Tudo normal na última conferência. Fechando o aviso."})
            gh("PATCH", f"{API}/issues/{i['number']}", json={"state": "closed"})
        print("tudo normal")


if __name__ == "__main__":
    main()
