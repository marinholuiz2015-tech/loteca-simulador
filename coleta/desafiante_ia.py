"""
Desafiante com IA: o Opus 5.5 dá a sua probabilidade 1/X/2 para cada jogo do concurso aberto, gravada ANTES dos
jogos, e motor/desafiante.py confere no mesmo placar do motor. Não mexe no motor: só entra se provar, ao vivo,
que acerta mais (força > 2 em 20+ concursos).

A IA recebe, por jogo: a chance do motor (mercado), liga e horário, fatos das notícias lidos na semana, escalação
provável do Cartola e alertas da tabela. A pergunta é se, com tudo isso, ela consegue CORRIGIR o mercado.
Uma rodada por previsão registrada do motor (não repete). Precisa de ANTHROPIC_API_KEY.
Saída: coleta/dados/desafiante_ia.csv
"""
import csv
import json
import os
import re
import sys
from datetime import datetime, timezone

import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "coleta", "dados")
SAIDA = os.path.join(DADOS, "desafiante_ia.csv")
REGISTRO = os.path.join(RAIZ, "motor", "registro_previsoes.csv")
MODELO = os.environ.get("MODELO_DESAFIANTE", "claude-opus-5-5")
CAMPOS = ["concurso", "jogo", "mandante", "visitante", "p1", "px", "p2", "motivo", "modelo", "previsao_motor_em_utc",
          "coletado_em_utc"]


def ultima_previsao():
    linhas = list(csv.DictReader(open(REGISTRO, encoding="utf-8")))
    linhas = [r for r in linhas if r.get("versao") in ("provisoria", "oficial", "atualizacao")]
    c = max(int(r["concurso"]) for r in linhas)
    ult = max(r["gerado_em_utc"] for r in linhas if int(r["concurso"]) == c)
    return c, ult, sorted([r for r in linhas if int(r["concurso"]) == c and r["gerado_em_utc"] == ult],
                          key=lambda r: int(r["jogo"]))


def ultimos(arq, c, chave):
    out = {}
    p = os.path.join(DADOS, arq)
    if not os.path.exists(p):
        return out
    for r in csv.DictReader(open(p, encoding="utf-8")):
        if r.get("concurso") == str(c):
            k = chave(r)
            if k not in out or r.get("coletado_em_utc", "") >= out[k].get("coletado_em_utc", ""):
                out[k] = r
    return out


def contexto(c, jogos):
    sent = ultimos("sentinela_aberto.csv", c, lambda r: int(r["jogo"]))
    noti = ultimos("noticias_aberto.csv", c, lambda r: int(r["jogo"]))
    cart = ultimos("cartola_aberto.csv", c, lambda r: (int(r["jogo"]), r["lado"]))
    blocos = []
    for r in jogos:
        j = int(r["jogo"])
        s, n = sent.get(j, {}), noti.get(j, {})
        partes = [f"Jogo {j}: {r['mandante']} x {r['visitante']}",
                  f"chance do motor (mercado, odds sem margem): 1 {float(r['p1']):.1%} · X {float(r['px']):.1%} · 2 {float(r['p2']):.1%}"]
        if s.get("liga"):
            partes.append(f"liga: {s['liga']}, início {s.get('inicio_utc', '')} UTC; descanso mandante {s.get('dias_casa', '?')} d, "
                          f"visitante {s.get('dias_fora', '?')} d; forma (pontos nos últimos 5): {s.get('forma5_casa', '?')} × {s.get('forma5_fora', '?')}")
        for lado in ("mandante", "visitante"):
            ca = cart.get((j, lado))
            if ca and ca.get("forca_pct"):
                partes.append(f"Cartola ({lado}): escalação provável com {ca['forca_pct']}% da força do elenco; fora: {ca.get('desfalques', '')[:200]}")
        try:
            fatos = json.loads(n.get("fatos_ia") or "[]")[:6]
        except ValueError:
            fatos = []
        for f in fatos:
            partes.append(f"notícia: {f.get('time', '')}: {f.get('fato', '')}")
        blocos.append("\n".join(partes))
    return "\n\n".join(blocos)


PERGUNTA = """Você é um analista de futebol muito experiente, calibrado e cético. Para cada um dos 14 jogos abaixo, dê a
SUA probabilidade de vitória do mandante (1), empate (X) e vitória do visitante (2).

A chance do motor vem das odds do mercado de apostas, que já é muito precisa. Só se afaste dela quando os fatos
listados (ou o que você sabe com segurança sobre os times e o momento) indicarem algo que o mercado provavelmente
não considerou. Na dúvida, fique perto do mercado. As três probabilidades de cada jogo devem somar 1.

Responda SOMENTE com um JSON, sem texto antes ou depois, no formato:
[{"jogo": 1, "p1": 0.45, "px": 0.28, "p2": 0.27, "motivo": "frase curta"}, ...]

JOGOS:
"""


def perguntar(texto):
    chave = os.environ.get("ANTHROPIC_API_KEY")
    if not chave:
        raise SystemExit("desafiante IA: sem ANTHROPIC_API_KEY, nada feito")
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=300,
                      headers={"x-api-key": chave, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                      json={"model": MODELO, "max_tokens": 6000, "messages": [{"role": "user", "content": texto}]})
    d = r.json()
    if r.status_code != 200 or "error" in d:
        raise RuntimeError(f"API {r.status_code}: {str(d.get('error', d))[:300]}")
    return "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")


def ler_json(t):
    m = re.search(r"\[.*\]", t, re.S)
    if not m:
        raise ValueError("resposta sem JSON")
    out = {}
    for x in json.loads(m.group(0)):
        p = [float(x["p1"]), float(x["px"]), float(x["p2"])]
        s = sum(p)
        if s <= 0 or min(p) < 0:
            continue
        out[int(x["jogo"])] = ([v / s for v in p], str(x.get("motivo", ""))[:300])
    return out


def main():
    sys.path.insert(0, os.path.join(RAIZ, "motor"))
    import calendario
    c, ult, jogos = ultima_previsao()
    if len(jogos) != 14:
        print(f"desafiante IA: concurso {c} sem 14 jogos na previsão")
        return
    if calendario.versao_do_concurso(c) is None:
        print(f"desafiante IA: concurso {c} fora da janela (jogos já começaram)")
        return
    if os.path.exists(SAIDA) and any(r["concurso"] == str(c) and r["previsao_motor_em_utc"] == ult
                                     for r in csv.DictReader(open(SAIDA, encoding="utf-8"))):
        print(f"desafiante IA: previsão de {ult} do concurso {c} já respondida")
        return
    resp = ler_json(perguntar(PERGUNTA + contexto(c, jogos)))
    agora = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    novo = not os.path.exists(SAIDA)
    with open(SAIDA, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if novo:
            w.writeheader()
        for r in jogos:
            j = int(r["jogo"])
            if j not in resp:
                continue
            p, motivo = resp[j]
            w.writerow({"concurso": c, "jogo": j, "mandante": r["mandante"], "visitante": r["visitante"],
                        "p1": round(p[0], 4), "px": round(p[1], 4), "p2": round(p[2], 4), "motivo": motivo,
                        "modelo": MODELO, "previsao_motor_em_utc": ult, "coletado_em_utc": agora})
    print(f"desafiante IA: concurso {c}, {len(resp)} jogos respondidos ({MODELO})")


if __name__ == "__main__":
    main()
