"""
Resultado digitado a mao (ultimo recurso, se a Caixa e a ESPN falharem).

Uso (GitHub > Actions > "Resultado manual da Loteca" > Run workflow):
  concurso   = 1285
  resultados = 12X1X1XX2122... (14 letras, na ordem dos jogos: 1, X ou 2; espacos sao ignorados)

Grava em data/historico_cef.json como provisorio (fonte "manual"). O placar fica 1x0, 0x0 ou 0x1 (so o
resultado 1/X/2 importa para a Loteca). Quando a Caixa voltar a responder, o oficial substitui.
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import resultados_espn as re_  # noqa: E402


def main():
    if len(sys.argv) < 3:
        sys.exit("uso: python coleta/resultados_manual.py CONCURSO RESULTADOS")
    c = int(sys.argv[1])
    res = "".join(ch for ch in sys.argv[2].upper().replace("0", "X") if ch in "1X2")
    if len(res) != 14:
        sys.exit(f"ERRO: preciso de 14 resultados (1, X ou 2); recebi {len(res)}: {res}")
    base = json.load(open(re_.HIST, encoding="utf-8"))
    H = base["concursos"]
    if str(c) in H and not H[str(c)].get("provisorio"):
        sys.exit(f"concurso {c} ja tem resultado oficial da Caixa - nada feito")
    js = re_.grade(c)
    if len(js) != 14:
        sys.exit(f"ERRO: nao achei a grade do concurso {c} ({len(js)} jogos)")
    sg = re_.siglas(H)
    jogos = []
    for g, r in zip(js, res):
        nm, ufm = re_.separa(g["mandante"])
        nv, ufv = re_.separa(g["visitante"])
        um, dois = sg.get(nm, (ufm, "")), sg.get(nv, (ufv, ""))
        gc, gf = {"1": (1, 0), "X": (0, 0), "2": (0, 1)}[r]
        jogos.append({"nuSequencial": g["jogo"], "nuConcurso": c, "nomeEquipeUm": nm, "nomeEquipeDois": nv,
                      "siglaUFUm": um[0] or ufm, "siglaUFDois": dois[0] or ufv, "siglaPaisUm": um[1],
                      "siglaPaisDois": dois[1], "nuGolEquipeUm": gc, "nuGolEquipeDois": gf,
                      "icSorteioResultado": 0, "dtJogo": (g["inicio"] or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)).strftime("%d/%m/%Y"),
                      "fonte": "manual", "placar_ficticio": True})
        print(f"  {g['jogo']:>2} {nm} x {nv}: {r}")
    H[str(c)] = {"numero": c, "dataApuracao": None, "acumulado": None, "valorArrecadado": None,
                 "indicadorConcursoEspecial": None, "provisorio": True, "fonte": "manual",
                 "gravado_em_utc": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%MZ"), "jogos": jogos}
    base["provisorios"] = sorted(int(k) for k, x in H.items() if x.get("provisorio"))
    json.dump(base, open(re_.HIST, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"concurso {c} gravado (manual, provisorio)")


if __name__ == "__main__":
    main()
