"""
Resultados de reserva da Loteca (placar da ESPN), para quando a API da Caixa bloqueia o GitHub (403).

Por que existe: desde 27/11/2026 a Caixa devolve 403 para os servidores do GitHub. Sem resultado, o placar ao
vivo, a conferencia, o "Onde erramos" e todos os testes semanais (KPIs, nuances, motivacao) param de aprender.

O que faz:
  1. pega os concursos ja previstos (motor/registro_previsoes.csv) que ainda nao tem resultado em
     data/historico_cef.json;
  2. para cada jogo, procura o placar final na ESPN (mesma data, mesmos times; liga pela FotMob);
  3. so grava o concurso quando os 14 jogos estao encerrados e casados com seguranca;
  4. grava em data/historico_cef.json no mesmo formato da Caixa, marcado "provisorio": true e
     "fonte": "espn". Quando a Caixa voltar a responder, scripts/fetch_historico_cef.py baixa de novo esses
     concursos e o resultado oficial substitui o provisorio.

Regra da Loteca: vale o placar do tempo normal. Jogo que foi para a prorrogacao/penaltis estava empatado no
tempo normal -> resultado X (os gols da prorrogacao nao entram).

Uso: python coleta/resultados_espn.py [--simular] [concurso ...]
"""
import csv
import datetime
import difflib
import json
import os
import re
import sys
import time
import unicodedata

import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(RAIZ, "data", "historico_cef.json")
REGISTRO = os.path.join(RAIZ, "motor", "registro_previsoes.csv")
SENTINELA = os.path.join(RAIZ, "coleta", "dados", "sentinela_aberto.csv")
ARENA = os.path.join(RAIZ, "coleta", "dados", "arena_odds.csv")
API = "https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard"
HEAD = {"User-Agent": "Mozilla/5.0 (painel pessoal; consulta leve)"}

# liga da FotMob -> codigo da ESPN
LIGAS = {
    "série a": "bra.1", "serie a brasil": "bra.1", "brasileirão": "bra.1", "série b": "bra.2", "série c": "bra.3",
    "copa do brasil": "bra.copa_do_brazil", "copa libertadores": "conmebol.libertadores",
    "copa sudamericana": "conmebol.sudamericana", "laliga": "esp.1", "laliga2": "esp.2",
    "premier league": "eng.1", "championship": "eng.2", "fa cup": "eng.fa", "serie a": "ita.1",
    "bundesliga": "ger.1", "ligue 1": "fra.1", "liga portugal": "por.1", "eredivisie": "ned.1",
    "champions league": "uefa.champions", "europa league": "uefa.europa",
    "conference league": "uefa.europa.conf", "paulista": "bra.camp.paulista", "carioca": "bra.camp.carioca",
    "mineiro": "bra.camp.mineiro", "gaucho": "bra.camp.gaucho", "gaúcho": "bra.camp.gaucho",
    "world cup": "fifa.world", "copa do mundo": "fifa.world", "copa américa": "conmebol.america",
    "saudi pro league": "ksa.1", "mls": "usa.1", "liga profesional": "arg.1",
}
TODAS = sorted(set(LIGAS.values()))
LIXO = {"fc", "cf", "sc", "ec", "cr", "ac", "afc", "club", "clube", "de", "da", "do", "del", "la", "cd", "ud",
        "rc", "sd", "esporte", "futebol", "football", "calcio", "sport", "fbpa"}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"/[a-z]{2}\b", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(t for t in s.split() if t not in LIXO)


def parecido(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    r = difflib.SequenceMatcher(None, a, b).ratio()
    ta, tb = set(a.split()), set(b.split())
    if ta and tb and (ta <= tb or tb <= ta):
        r = max(r, 0.9)
    return r


def chave_liga(nome):
    n = (nome or "").strip().lower()
    return n if n in TODAS else LIGAS.get(n)  # aceita o codigo da ESPN (linhas da sentinela pela ESPN)


_CACHE = {}


def eventos(liga, dia):
    k = (liga, dia)
    if k in _CACHE:
        return _CACHE[k]
    out = []
    try:
        r = requests.get(API.format(liga=liga), params={"dates": dia}, headers=HEAD, timeout=20)
        if r.status_code == 200:
            for ev in r.json().get("events", []):
                comp = (ev.get("competitions") or [{}])[0]
                times = {c.get("homeAway"): c for c in comp.get("competitors", [])}
                if "home" not in times or "away" not in times:
                    continue
                st = (ev.get("status") or comp.get("status") or {}).get("type", {})
                out.append({"id": ev.get("id"), "venue": comp.get("venue") or {},
                            "liga": liga, "data": ev.get("date"), "status": st.get("name", ""),
                            "encerrado": bool(st.get("completed")),
                            "casa": times["home"].get("team", {}), "fora": times["away"].get("team", {}),
                            "gc": times["home"].get("score"), "gf": times["away"].get("score")})
    except Exception as e:
        print(f"  espn {liga} {dia}: {e}")
    _CACHE[k] = out
    time.sleep(0.25)
    return out


def nomes(team):
    return [team.get(c) for c in ("displayName", "shortDisplayName", "name", "location", "abbreviation") if team.get(c)]


def casar(jogo, candidatos):
    """melhor evento para o jogo; exige os dois times parecidos e horario perto do previsto."""
    melhor, nota = None, 0.0
    ini = jogo.get("inicio")
    for ev in candidatos:
        sc = max((parecido(a, b) for a in jogo["casa"] for b in nomes(ev["casa"])), default=0)
        sf = max((parecido(a, b) for a in jogo["fora"] for b in nomes(ev["fora"])), default=0)
        n = min(sc, sf)
        if ini and ev.get("data"):
            try:
                t = datetime.datetime.strptime(ev["data"][:16], "%Y-%m-%dT%H:%M")
                if abs((t - ini).total_seconds()) > 6 * 3600:
                    continue
            except Exception:
                pass
        if n > nota:
            melhor, nota = ev, n
    return (melhor, nota) if nota >= 0.72 else (None, nota)


def placar_loteca(ev):
    """(gols casa, gols fora) no tempo normal; prorrogacao/penaltis = empate no tempo normal."""
    gc, gf = int(ev["gc"]), int(ev["gf"])
    if "AET" in ev["status"] or "PEN" in ev["status"] or "EXTRA" in ev["status"].upper():
        m = min(gc, gf)
        return m, m
    return gc, gf


def grade(concurso):
    """jogos do concurso: nomes da Caixa/Guia (mandante/visitante), da FotMob, liga e horario."""
    js = {}
    if os.path.exists(SENTINELA):
        for r in csv.DictReader(open(SENTINELA, encoding="utf-8")):
            if r.get("concurso") == str(concurso):
                js[int(r["jogo"])] = r
    if len(js) < 14 and os.path.exists(REGISTRO):  # sem sentinela: nomes do registro
        for r in csv.DictReader(open(REGISTRO, encoding="utf-8")):
            if r.get("concurso") == str(concurso) and int(r["jogo"]) not in js:
                js[int(r["jogo"])] = {"mandante": r["mandante"], "visitante": r["visitante"]}
    datas = {}  # sem FotMob: data do jogo pela Arena, ou a semana seguinte a previsao
    if os.path.exists(ARENA):
        for r in csv.DictReader(open(ARENA, encoding="utf-8")):
            if r.get("concurso") == str(concurso) and r.get("data_jogo"):
                try:
                    datas[int(r["jogo"])] = [datetime.datetime.strptime(r["data_jogo"], "%d/%m/%Y")]
                except Exception:
                    pass
    semana = []
    if os.path.exists(REGISTRO):
        g0 = min((r["gerado_em_utc"] for r in csv.DictReader(open(REGISTRO, encoding="utf-8"))
                  if r.get("concurso") == str(concurso)), default="")
        if g0:
            d0 = datetime.datetime.strptime(g0[:10], "%Y-%m-%d")
            fim = d0 + datetime.timedelta(days=(5 - d0.weekday()) % 7 + 2)  # ate a segunda depois do sabado
            semana = [d0 + datetime.timedelta(days=k) for k in range((fim - d0).days + 1)]
    out = []
    for j in sorted(js):
        r = js[j]
        try:
            ini = datetime.datetime.strptime(r.get("inicio_utc", ""), "%Y-%m-%dT%H:%MZ")
        except Exception:
            ini = None
        tira = lambda s: re.sub(r"-[A-Z]{2,3}$", "", s or "")  # noqa: E731  (chave NOME-UF do registro)
        out.append({"jogo": j, "mandante": r["mandante"], "visitante": r["visitante"], "liga": r.get("liga", ""),
                    "inicio": ini, "dias_possiveis": datas.get(j) or semana,
                    "casa": [x for x in (r.get("fot_casa"), tira(r["mandante"])) if x],
                    "fora": [x for x in (r.get("fot_fora"), tira(r["visitante"])) if x]})
    return out


def dias(ini, ref_dias):
    if ini:
        base = [ini, ini - datetime.timedelta(hours=5)]  # a ESPN separa os dias pelo horario dos EUA
        return sorted({d.strftime("%Y%m%d") for d in base})
    return ref_dias


def dias_jogo(g, ref):
    if g["inicio"]:
        return dias(g["inicio"], ref)
    return sorted({d.strftime("%Y%m%d") for d in g.get("dias_possiveis") or []}) or ref


def siglas(H):
    """UF e pais de cada time, tirados dos concursos oficiais (para a chave NOME-UF continuar igual)."""
    m = {}
    for c in H.values():
        if c.get("provisorio"):
            continue
        for j in c.get("jogos", []):
            for lado in ("Um", "Dois"):
                m[j.get(f"nomeEquipe{lado}")] = (j.get(f"siglaUF{lado}") or "", j.get(f"siglaPais{lado}") or "")
    return m


def separa(nome):
    """'PALMEIRAS/SP' -> ('PALMEIRAS', 'SP'); 'PALMEIRAS-SP' (registro) -> idem."""
    m = re.match(r"^(.*?)[/-]([A-Z]{2,3})$", nome or "")
    if not m:
        return (nome or "").strip(), ""
    return m.group(1).strip(), (m.group(2) if len(m.group(2)) == 2 else "")  # 3 letras = pais, nao UF


def buscar(concurso, H):
    js = grade(concurso)
    if len(js) != 14:
        print(f"concurso {concurso}: grade incompleta ({len(js)} jogos) - nada feito")
        return None
    agora = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    # com horario exato (FotMob) da para saber se ainda falta jogo; sem horario, procura assim mesmo e so grava
    # se os 14 estiverem encerrados (concurso de meio de semana termina antes do fim da janela)
    inis = [g["inicio"] for g in js if g["inicio"]]
    if inis and max(inis) > agora - datetime.timedelta(hours=2):
        print(f"concurso {concurso}: ainda tem jogo por terminar (ultimo comeca {max(inis):%d/%m %H:%M} UTC)")
        return None
    if not inis and min(min(g.get("dias_possiveis") or [agora]) for g in js) > agora:
        print(f"concurso {concurso}: jogos ainda nao comecaram")
        return None
    sg = siglas(H)
    ref = sorted({d for g in js for d in dias_jogo(g, [])})
    if not ref:
        print(f"concurso {concurso}: sem data dos jogos (FotMob) - nada feito")
        return None
    jogos, faltam = [], []
    for g in js:
        ligas = [chave_liga(g["liga"])] if chave_liga(g["liga"]) else []
        ev, nota = None, 0
        for grupo in (ligas, [l for l in TODAS if l not in ligas]):
            cands = [e for l in grupo for d in dias_jogo(g, ref) for e in eventos(l, d)]
            ev, nota = casar(g, cands)
            if ev:
                break
        if not ev or not ev["encerrado"]:
            faltam.append(f"{g['jogo']} {g['mandante']} x {g['visitante']}"
                          + (" (ainda nao encerrado)" if ev else f" (nao achado, melhor nota {nota:.2f})"))
            continue
        gc, gf = placar_loteca(ev)
        nm, ufm = separa(g["mandante"])
        nv, ufv = separa(g["visitante"])
        um, dois = sg.get(nm, (ufm, "")), sg.get(nv, (ufv, ""))
        jogos.append({"nuSequencial": g["jogo"], "nuConcurso": int(concurso), "nomeEquipeUm": nm, "nomeEquipeDois": nv,
                      "siglaUFUm": um[0] or ufm, "siglaUFDois": dois[0] or ufv,
                      "siglaPaisUm": um[1], "siglaPaisDois": dois[1],
                      "nuGolEquipeUm": gc, "nuGolEquipeDois": gf, "icSorteioResultado": 0,
                      "dtJogo": (g["inicio"] or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)).strftime("%d/%m/%Y"),
                      "fonte": "espn", "espn": f"{ev['casa'].get('displayName')} {ev['gc']} x {ev['gf']} "
                                               f"{ev['fora'].get('displayName')} ({ev['status']}, {ev['liga']})"})
    if faltam:
        print(f"concurso {concurso}: {len(jogos)}/14 jogos com resultado - nao gravado. Faltam:")
        for f in faltam:
            print("  -", f)
        return None
    return {"numero": int(concurso), "dataApuracao": None, "acumulado": None, "valorArrecadado": None,
            "indicadorConcursoEspecial": None, "provisorio": True, "fonte": "espn",
            "gravado_em_utc": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%MZ"),
            "jogos": sorted(jogos, key=lambda j: j["nuSequencial"])}


def pendentes(H):
    feitos = {k for k, c in H.items() if not c.get("provisorio")}
    cs = set()
    if os.path.exists(REGISTRO):
        for r in csv.DictReader(open(REGISTRO, encoding="utf-8")):
            cs.add(r["concurso"])
    ult = max([int(k) for k in H] or [0])
    return sorted((int(c) for c in cs if c not in feitos and c not in H and int(c) > ult - 30))


def main():
    simular = "--simular" in sys.argv
    pedidos = [int(a) for a in sys.argv[1:] if a.isdigit()]
    base = json.load(open(HIST, encoding="utf-8"))
    H = base["concursos"]
    alvo = pedidos or pendentes(H)
    if not alvo:
        print("resultados de reserva: nenhum concurso previsto sem resultado")
        return
    gravou = 0
    for c in alvo:
        if str(c) in H and not H[str(c)].get("provisorio"):
            print(f"concurso {c}: ja tem resultado oficial da Caixa")
            continue
        d = buscar(c, H)
        if not d:
            continue
        print(f"concurso {c}: 14/14 jogos (ESPN, provisorio)")
        for j in d["jogos"]:
            print(f"  {j['nuSequencial']:>2} {j['nomeEquipeUm']} {j['nuGolEquipeUm']} x {j['nuGolEquipeDois']} "
                  f"{j['nomeEquipeDois']}   <- {j['espn']}")
        if not simular:
            H[str(c)] = d
            gravou += 1
    if gravou:
        base["provisorios"] = sorted(int(k) for k, c in H.items() if c.get("provisorio"))
        with open(HIST, "w", encoding="utf-8") as f:
            json.dump(base, f, ensure_ascii=False, separators=(",", ":"))
        print(f"gravados {gravou} concurso(s) provisorio(s) em data/historico_cef.json")


if __name__ == "__main__":
    main()
