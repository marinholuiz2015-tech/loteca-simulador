"""
Fatos do jogo pela ESPN — substituto da FotMob na camada sentinela.

A FotMob parou de responder em nov/2026 (a coleta do 1286 parou no limite de tempo, sem nenhum jogo). Este
modulo gera a MESMA linha (mesmas colunas de coletar_sentinela.CAMPOS) a partir da API publica da ESPN, para os
KPIs, a varredura, o rodizio e o painel continuarem com dado novo:

  ESPN scoreboard  -> jogo, liga, horario, estadio (cidade)
  ESPN summary     -> ultimos 5 jogos de cada time (descanso, jogos em 14 dias, forma, invicto),
                      confrontos diretos, escalacoes (rodizio: titulares trocados desde o jogo anterior)
  Open-Meteo       -> coordenadas da cidade (quando o estadio ainda nao esta no historico), chuva, temperatura
                      e altitude (as mesmas funcoes da coleta antiga)

Os nomes dos times sao gravados com o nome que ja existe no historico da FotMob (fot_casa/fot_fora), quando
ha um parecido, para os KPIs de viagem, altitude e classico (que usam a casa de cada time) continuarem
funcionando. Desfalques ficam vazios (a ESPN nao publica; o Cartola cobre os times brasileiros e o KPI de
desfalques tem forca ~0).
"""
import csv
import datetime as dt
import os
import sys

import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import resultados_espn as E  # noqa: E402

SUMARIO = "https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/summary"
# ligas procuradas primeiro (a grade da Loteca quase sempre esta aqui); depois todas as outras
PRINCIPAIS = ["bra.1", "bra.2", "eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "conmebol.libertadores",
              "conmebol.sudamericana", "bra.copa_do_brazil", "uefa.champions", "uefa.europa", "por.1", "eng.2"]
# nome da liga como a FotMob gravava (para o painel e os estudos por liga nao separarem a mesma liga em duas)
NOME_LIGA = {"bra.1": "Série A", "bra.2": "Série B", "bra.3": "Série C", "bra.copa_do_brazil": "Copa do Brasil",
             "conmebol.libertadores": "Copa Libertadores", "conmebol.sudamericana": "Copa Sudamericana",
             "esp.1": "LaLiga", "esp.2": "LaLiga2", "eng.1": "Premier League", "eng.2": "Championship",
             "eng.fa": "FA Cup", "ita.1": "Serie A", "ger.1": "Bundesliga", "fra.1": "Ligue 1", "por.1": "Liga Portugal",
             "ned.1": "Eredivisie", "uefa.champions": "Champions League", "uefa.europa": "Europa League",
             "uefa.europa.conf": "Conference League", "fifa.world": "World Cup"}
_SUM = {}
_NOMES = None
_LOCAL = None


def sumario(liga, eid):
    k = (liga, eid)
    if k not in _SUM:
        d = None
        for lg in (liga, "all"):
            try:
                r = requests.get(SUMARIO.format(liga=lg), params={"event": eid}, headers=E.HEAD, timeout=20)
                if r.status_code == 200:
                    d = r.json()
                    break
            except Exception:
                pass
        _SUM[k] = d
    return _SUM[k]


def historico_nomes(dados):
    """nomes de time do historico (FotMob) e a casa (lat, lon) de cada mandante."""
    global _NOMES, _LOCAL
    if _NOMES is None:
        _NOMES, _LOCAL = set(), {}
        for arq in ("sentinela_jogos.csv", "sentinela_aberto.csv"):
            p = os.path.join(dados, arq)
            if not os.path.exists(p):
                continue
            for r in csv.DictReader(open(p, encoding="utf-8")):
                for k in ("fot_casa", "fot_fora"):
                    if r.get(k):
                        _NOMES.add(r[k])
                if r.get("fot_casa") and r.get("lat") and r.get("lon"):
                    _LOCAL.setdefault(r["fot_casa"], []).append((float(r["lat"]), float(r["lon"])))
        # casa = estadio mais frequente do mandante (uma final em campo neutro nao vira a casa do time)
        from collections import Counter
        for k, v in list(_LOCAL.items()):
            moda = Counter((round(a, 2), round(b, 2)) for a, b in v).most_common(1)[0][0]
            _LOCAL[k] = next(x for x in v if (round(x[0], 2), round(x[1], 2)) == moda)
    return _NOMES, _LOCAL


def nome_historico(team, dados, extras=()):
    """nome da FotMob ja usado no historico para este time (ou o da ESPN, se nao houver parecido)."""
    nomes, _ = historico_nomes(dados)
    cands = E.nomes(team) + [x for x in extras if x]
    import difflib
    melhor, nota = None, (0.0, 0.0)
    for n in nomes:
        # empate na semelhanca normalizada (ex.: "Barcelona" x "Barcelona SC", "Santos" x "Santos FC"):
        # desempata pelo nome escrito igual
        s = max(((E.parecido(n, c), difflib.SequenceMatcher(None, n.lower(), c.lower()).ratio()) for c in cands),
                default=(0, 0))
        if s > nota:
            melhor, nota = n, s
    return melhor if nota[0] >= 0.86 else (team.get("displayName") or team.get("name") or "")


def coordenadas(nome_casa, venue, pegar, dados):
    """estadio do historico (preciso) quando o jogo e na casa do time; cidade do estadio da ESPN quando o jogo
    e em outro lugar (final em campo neutro, mando trocado) ou o time ainda nao tem historico."""
    _, local = historico_nomes(dados)
    cidade_ll = cidade_coord(venue, pegar)
    if nome_casa in local:
        h = local[nome_casa]
        if not cidade_ll or km(h, cidade_ll) < 100:
            return h
    return cidade_ll


def km(a, b):
    import math
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    x = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(x))


def cidade_coord(venue, pegar):
    end = (venue or {}).get("address") or {}
    cidade = end.get("city")
    if not cidade:
        return None
    pais = E.norm(end.get("country") or "")
    pais = {"england": "united kingdom", "scotland": "united kingdom", "wales": "united kingdom",
            "northern ireland": "united kingdom", "usa": "united states"}.get(pais, pais)
    iso = ISO.get(pais, "")
    q = requests.utils.quote(cidade)
    res = list((pegar(f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=10",
                      f"geo_{E.norm(cidade).replace(' ', '_')}_10.json") or {}).get("results") or [])
    if iso:  # a ESPN escreve a cidade na lingua local ("Milano", "Genova"): busca tambem dentro do pais
        lang = LINGUA.get(iso, "en")
        res += (pegar(f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=10&countryCode={iso}&language={lang}",
                      f"geo_{E.norm(cidade).replace(' ', '_')}_{iso}_{lang}.json") or {}).get("results") or []
    # so aceita a cidade do pais certo (ha "Brentford" no Canada, "Santos" em varios lugares) e, entre as do pais,
    # fica com a mais populosa (antes pegava a primeira: "Milano" virava um vilarejo de 42 habitantes na Umbria)
    ok = [r for r in res if (iso and r.get("country_code") == iso) or (pais and E.norm(r.get("country") or "") == pais)]
    if not ok:
        return None
    r = max(ok, key=lambda r: r.get("population") or 0)
    return float(r["latitude"]), float(r["longitude"])


ISO = {"brazil": "BR", "united kingdom": "GB", "spain": "ES", "italy": "IT", "germany": "DE", "france": "FR",
       "portugal": "PT", "netherlands": "NL", "argentina": "AR", "belgium": "BE", "turkey": "TR", "united states": "US",
       "mexico": "MX", "uruguay": "UY", "chile": "CL", "colombia": "CO", "paraguay": "PY", "ecuador": "EC",
       "peru": "PE", "bolivia": "BO", "venezuela": "VE", "saudi arabia": "SA", "qatar": "QA", "japan": "JP",
       "switzerland": "CH", "austria": "AT", "greece": "GR", "denmark": "DK", "sweden": "SE", "norway": "NO",
       "scotland": "GB", "russia": "RU", "ukraine": "UA", "poland": "PL", "croatia": "HR", "serbia": "RS",
       "czech republic": "CZ", "czechia": "CZ", "canada": "CA", "south korea": "KR", "morocco": "MA"}
LINGUA = {"BR": "pt", "PT": "pt", "ES": "es", "AR": "es", "MX": "es", "UY": "es", "CL": "es", "CO": "es", "PY": "es",
          "EC": "es", "PE": "es", "BO": "es", "VE": "es", "IT": "it", "DE": "de", "AT": "de", "CH": "de", "FR": "fr",
          "BE": "fr", "MA": "fr", "NL": "nl", "TR": "tr", "GR": "el", "DK": "da", "SE": "sv", "NO": "no", "PL": "pl",
          "HR": "hr", "RS": "sr", "CZ": "cs", "RU": "ru", "UA": "uk", "JP": "ja", "KR": "ko", "SA": "ar", "QA": "ar"}


def quando(s):
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def forma(lf, tid, inicio):
    """ultimos 5 jogos antes do jogo -> (dias de descanso, jogos em 14 dias, pontos, invicto, id do anterior)."""
    evs = []
    for t in lf or []:
        if str((t.get("team") or {}).get("id")) != str(tid):
            continue
        for e in t.get("events") or []:
            q = quando(e.get("gameDate", ""))
            if q and q < inicio - dt.timedelta(hours=2):
                evs.append((q, e.get("gameResult"), e.get("id")))
    if not evs:
        return "", "", "", "", None
    evs.sort()
    dias = round((inicio - evs[-1][0]).total_seconds() / 86400, 1)
    j14 = sum((inicio - q).days < 14 for q, _, _ in evs)
    pts = sum({"W": 3, "D": 1}.get(r, 0) for _, r, _ in evs[-5:])
    inv = 0
    for _, r, _ in reversed(evs):
        if r == "L":
            break
        inv += 1
    return dias, j14, pts, min(inv, 5), evs[-1][2]


def titulares(sm, tid):
    for ro in (sm or {}).get("rosters") or []:
        if str((ro.get("team") or {}).get("id")) == str(tid):
            return {(p.get("athlete") or {}).get("id") for p in ro.get("roster") or [] if p.get("starter")}
    return set()


def trocas(sm, tid, ant_id, liga):
    atual = titulares(sm, tid)
    if len(atual) < 11 or not ant_id:
        return ""
    prev = titulares(sumario(liga, ant_id), tid)
    return len(atual - prev) if len(prev) >= 11 else ""


def confronto(sm, inicio, id_casa):
    n = saldo = 0
    for s in (sm or {}).get("seasonseries") or []:
        if s.get("type") != "head-to-head":
            continue
        for e in sorted(s.get("events") or [], key=lambda e: e.get("date", ""), reverse=True):
            q = quando(e.get("date", ""))
            if not q or q >= inicio - dt.timedelta(hours=2) or not (e.get("statusType") or {}).get("completed"):
                continue
            try:
                g = {str(c.get("team", {}).get("id") or c.get("id")): int(c.get("score")) for c in e["competitors"]}
            except Exception:
                continue
            gm = g.get(str(id_casa))
            gv = next((v for k, v in g.items() if k != str(id_casa)), None)
            if gm is None or gv is None:
                continue
            n += 1
            saldo += (gm > gv) - (gv > gm)
            if n >= 8:
                break
    return (n, saldo) if n else ("", "")


def achar(mandante, visitante, datas, liga_dica=None):
    """evento da ESPN do jogo da Loteca, procurando nas datas dadas."""
    jogo = {"inicio": None, "casa": [E.separa(mandante)[0]], "fora": [E.separa(visitante)[0]]}
    dias = sorted({d.strftime("%Y%m%d") for d in datas})
    dica = [E.chave_liga(liga_dica)] if E.chave_liga(liga_dica) else []
    for grupo in (dica, [l for l in PRINCIPAIS if l not in dica], [l for l in E.TODAS if l not in PRINCIPAIS + dica]):
        cands = [e for l in grupo for d in dias for e in E.eventos(l, d)]
        ev, nota = E.casar(jogo, cands)
        if ev:
            return ev, nota
    return None, 0.0


def fatos_espn(c, j, mandante, visitante, datas, campos, pegar, clima, altitude, dados,
               resultado=None, historico=True, liga_dica=None):
    linha = {k: "" for k in campos}
    linha.update(concurso=c, jogo=j, mandante=mandante, visitante=visitante,
                 coletado_em_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    ev, nota = achar(mandante, visitante, datas, liga_dica)
    linha["similaridade"] = round(nota, 2)
    if not ev:
        return linha, "nao achado"
    if resultado and ev["encerrado"]:
        gc, gf = E.placar_loteca(ev)
        if ("1" if gc > gf else "2" if gf > gc else "X") != resultado:
            return linha, "resultado diferente"
    inicio = quando(ev["data"])
    sm = sumario(ev["liga"], ev["id"]) or {}
    idc, idf = ev["casa"].get("id"), ev["fora"].get("id")
    lf = sm.get("lastFiveGames")
    rc, rf = forma(lf, idc, inicio), forma(lf, idf, inicio)
    longo = {str((ro.get("team") or {}).get("id")): (ro.get("team") or {}).get("displayName")
             for ro in sm.get("rosters") or []}  # nome completo ("Athletico Paranaense" e nao "Athletico-PR")
    for t in lf or []:
        longo.setdefault(str((t.get("team") or {}).get("id")), (t.get("team") or {}).get("displayName"))
    casa = nome_historico(ev["casa"], dados, [longo.get(str(idc))])
    fora = nome_historico(ev["fora"], dados, [longo.get(str(idf))])
    venue = (sm.get("gameInfo") or {}).get("venue") or ev.get("venue") or {}
    ll = coordenadas(casa, venue, pegar, dados)
    lat, lon = ll if ll else ("", "")
    # historico com SEM_CLIMA=1: o clima fica para o passo "clima" (NASA POWER e lenta); assim a coleta dos fatos anda
    # muitos mais jogos por rodada
    sem_clima = historico and os.environ.get("SEM_CLIMA") == "1"
    chuva, temp = clima(lat, lon, inicio, historico) if ll and not sem_clima else ("", "")
    alt = altitude(lat, lon) if ll else ""
    hn, hs = confronto(sm, inicio, idc)
    linha.update(match_id=f"espn:{ev['id']}", fot_casa=casa, fot_fora=fora, liga=NOME_LIGA.get(ev["liga"], ev["liga"]), liga_id=ev["liga"],
                 inicio_utc=inicio.strftime("%Y-%m-%dT%H:%MZ"),
                 dias_casa=rc[0], dias_fora=rf[0], jogos14_casa=rc[1], jogos14_fora=rf[1],
                 forma5_casa=rc[2], forma5_fora=rf[2], invicto5_casa=rc[3], invicto5_fora=rf[3],
                 trocas_casa=trocas(sm, idc, rc[4], ev["liga"]), trocas_fora=trocas(sm, idf, rf[4], ev["liga"]),
                 h2h_n=hn, h2h_saldo=hs, lat=lat, lon=lon, chuva_mm=chuva, temp_c=temp, altitude_m=alt)
    return linha, "ok"
