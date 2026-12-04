"""
Confirmação ao vivo da H1b (pré-registrada em motor/pre_registro.md): em jogo de clube pequeno — fora da Série A/B
do Brasil e das ligas principais da Europa (Série C/D, estaduais, regionais) — o empate acontece mais que a odd de
quinta promete? No histórico: 26,1% prometido × 31,1% aconteceu (697 jogos), mas foi achado olhando os dados.

Conta só daqui para frente (concurso 1287 em diante), com a previsão registrada antes dos jogos e sem ajuste nenhum.
Critério pré-registrado: depois de 300 jogos, z > 2 → testar o ajuste de empate no motor; senão, descartar.
Saída: motor/monitor_h1b.md
"""
import csv
import json
import math
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import lab_liquidez as ll  # noqa: E402

INICIO = 1287
ALVO = 300
SELECOES = ("world cup", "nations", "friendl", "copa am", "euro", "qualif", "seleç")


def pequeno(liga, liga_id, mandante, visitante):
    g = ll.grupo(liga_id or "")
    if g in ("Série C (Brasil)", "Estaduais e regionais"):
        return True
    if g != "Outros / sem liga":
        return False
    if any(s in (liga or "").lower() for s in SELECOES):
        return False
    return "/" in (mandante or "") or "/" in (visitante or "")  # clube brasileiro (NOME/UF) fora das séries A e B


def main():
    reg = [r for r in csv.DictReader(open(os.path.join(AQUI, "registro_previsoes.csv"), encoding="utf-8"))
           if int(r["concurso"]) >= INICIO and r.get("versao") in ("provisoria", "oficial", "atualizacao")]
    ult = {}
    for r in reg:
        c = int(r["concurso"])
        ult[c] = max(ult.get(c, ""), r["gerado_em_utc"])
    prev = {(int(r["concurso"]), int(r["jogo"])): r for r in reg if r["gerado_em_utc"] == ult[int(r["concurso"])]}
    liga = {}
    arq = os.path.join(RAIZ, "coleta", "dados", "sentinela_aberto.csv")
    if os.path.exists(arq):
        for r in csv.DictReader(open(arq, encoding="utf-8")):
            liga[(int(r["concurso"]), int(r["jogo"]))] = (r.get("liga", ""), r.get("liga_id", ""))
    H = json.load(open(os.path.join(RAIZ, "data", "historico_cef.json"), encoding="utf-8"))["concursos"]
    n = soma_p = soma_x = 0.0
    var = 0.0
    linhas = []
    for (c, j), r in sorted(prev.items()):
        cc = H.get(str(c))
        if not cc:
            continue
        jogo = next((x for x in cc["jogos"] if x["nuSequencial"] == j), None)
        if not jogo or jogo.get("nuGolEquipeUm") is None:
            continue
        lg, lid = liga.get((c, j), ("", ""))
        if not pequeno(lg, lid, r["mandante"], r["visitante"]):
            continue
        px = float(r["px"])
        x = int(jogo["nuGolEquipeUm"] == jogo["nuGolEquipeDois"])
        n += 1
        soma_p += px
        soma_x += x
        var += px * (1 - px)
        linhas.append(f"| {c} | {j} | {r['mandante']} x {r['visitante']} | {lg or '—'} | {px:.0%} | {'empate' if x else '—'} |")
    z = (soma_x - soma_p) / math.sqrt(var) if var else 0.0
    md = ["# H1b ao vivo — empate em jogos de clubes pequenos", "",
          f"Desde o concurso {INICIO}, previsão registrada antes dos jogos, sem ajuste. Critério pré-registrado: com {ALVO} jogos, "
          "z > 2 → testar o ajuste de empate no motor; senão, descartar.", "",
          f"**Jogos: {int(n)} de {ALVO}** · empate prometido {soma_p / n:.1%} × aconteceu {soma_x / n:.1%} · z {z:+.1f}" if n else
          f"**Jogos: 0 de {ALVO}** (aguardando os primeiros resultados)", "",
          ("**Veredito: " + ("confirmar — testar o ajuste de empate no motor**" if z > 2 else "descartar**") if n >= ALVO
           else "Veredito: ainda coletando."), "",
          "| Concurso | Jogo | Partida | Liga | Empate prometido | Resultado |", "|---|---|---|---|---|---|"] + linhas
    open(os.path.join(AQUI, "monitor_h1b.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md[:6]))


if __name__ == "__main__":
    main()
