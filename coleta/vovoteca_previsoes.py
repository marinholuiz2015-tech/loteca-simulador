"""
VOVOPREVISÕES da Vovoteca: o que o site publica, em cada post de concurso e nos comentários do próprio site durante
a rodada, sobre quantas apostas seguem "vivas" depois de cada jogo e a previsão final de ganhadores do 14 e do 13.

Fonte pública: API do WordPress da Vovoteca (a mesma usada pela coleta da enquete; robots.txt só bloqueia /wp-admin).
Uma requisição por vez, com pausa. Saída: coleta/dados/vovoteca_previsoes.csv (uma linha por publicação encontrada).
Uso: python coleta/vovoteca_previsoes.py [--paginas N]
"""
import csv
import html
import os
import re
import sys
import time

import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "coleta", "dados", "vovoteca_previsoes.csv")
API = "https://vovoteca.com/wp-json/wp/v2"
HEAD = {"User-Agent": "Mozilla/5.0 (estudo pessoal da Loteca; consulta leve)"}
CAMPOS = ["concurso", "post_id", "origem", "data", "jogos_finalizados", "vivas", "p14_min", "p14_max", "p13_min",
          "p13_max", "acumulado_previsto", "final", "texto"]


def limpo(h):
    t = html.unescape(re.sub(r"<[^>]+>", " ", h or ""))
    return re.sub(r"\s+", " ", t).strip()


def numero(s, resto=""):
    v = int(s.replace(".", "").replace(",", ""))
    return v * 1000 if resto.strip().startswith("MIL") else v


def faixa(trecho):
    """'ENTRE 4 E 8', 'DE 6 A 10', '0-2', '3 APOSTAS', 'ACIMA DE 150', 'ACUMULADO' -> (min, max, acumulado)."""
    t = trecho.upper()
    if "ACUMULAD" in t[:80] and not re.search(r"\d", t[:20]):
        return 0, 0, True
    m = re.match(r"\s*:?\s*([\d\.]+)\s*(?:-|A)\s*([\d\.]+)(\s*MIL)?", t)
    if m:
        mil = m.group(3) or ""
        return numero(m.group(1), mil), numero(m.group(2), mil), False
    m = re.search(r"(?:ENTRE|DE)\s+([\d\.]+)\s+(?:E|A)\s+([\d\.]+)(\s*MIL)?", t)
    if m:
        mil = m.group(3) or ""
        return numero(m.group(1), mil), numero(m.group(2), mil), False
    m = re.search(r"([\d\.]+)\s*(?:-|A)\s*([\d\.]+)\s*APOSTA", t)
    if m:
        return numero(m.group(1)), numero(m.group(2)), False
    m = re.search(r"ACIMA DE\s+([\d\.]+)(\s*MIL)?", t)
    if m:
        v = numero(m.group(1), m.group(2) or "")
        return v, None, False
    m = re.search(r"([\d\.]+)(\s*MIL)?\s*APOSTA", t)
    if m:
        v = numero(m.group(1), m.group(2) or "")
        return v, v, False
    return None, None, False


def extrair(texto):
    """todas as VOVOPREVISÕES de um texto (post ou comentário)."""
    out = []
    for bloco in re.split(r"VOVOPREVIS(?:ÃO|AO|ÕES|OES)\s+LHES\s+DIZ", texto.upper())[1:]:
        b = bloco[:900]
        fin = re.search(r"FINALIZAD[OA]S\s+(?:OS\s+)?(\d+)\s*\.?\s*J", b)
        viv = re.search(r"SEGUEM\s+VIVAS\.?\s*(?:APENAS\s+)?([\d\.]+)", b)
        i14, i13 = b.find("14 ACERTOS"), b.find("13 ACERTOS")
        fim14 = i13 if i13 > i14 else i14 + 140
        p14 = faixa(b[i14 + 10:fim14]) if i14 >= 0 else (None, None, False)
        p13 = faixa(b[i13 + 10:i13 + 140]) if i13 >= 0 else (None, None, False)
        jogos = int(fin.group(1)) if fin else None
        if jogos is None and not viv and (p14[0] is not None or p14[2] or p13[0] is not None):
            jogos = 14  # previsão depois da rodada, sem a palavra "finalizados"
        do = re.search(r"\bDO\s+(\d{4})\b", b[:120])
        out.append({"concurso_citado": int(do.group(1)) if do else None, "jogos_finalizados": jogos, "vivas": numero(viv.group(1)) if viv else None,
                    "p14_min": p14[0], "p14_max": p14[1], "p13_min": p13[0], "p13_max": p13[1],
                    "acumulado_previsto": int(bool(p14[2])), "final": int(jogos == 14),
                    "texto": re.sub(r"\s+", " ", b[:400])})
    return out


def concurso_do_titulo(t):
    m = re.search(r"LOTECA\s*(\d{3,4})", t.upper())
    return int(m.group(1)) if m else None


def get(url):
    for _ in range(3):
        try:
            r = requests.get(url, headers=HEAD, timeout=40)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 400:
                return []
        except Exception:
            pass
        time.sleep(5)
    return []


def reprocessar():
    """refaz a leitura dos números a partir do texto já gravado (correção do leitor, sem nova coleta)."""
    R = list(csv.DictReader(open(SAIDA, encoding="utf-8")))
    for r in R:
        e = extrair("VOVOPREVISÕES LHES DIZ" + r["texto"])
        if e:
            e[0].pop("concurso_citado", None)
            e[0].pop("texto", None)
            r.update(e[0])
    with open(SAIDA, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(R)
    print(f"reprocessadas {len(R)} linhas")


def main():
    if "--reprocessar" in sys.argv:
        return reprocessar()
    paginas = int(sys.argv[sys.argv.index("--paginas") + 1]) if "--paginas" in sys.argv else 40
    ja = set()
    if os.path.exists(SAIDA):
        ja = {(r["post_id"], r["origem"], r["data"]) for r in csv.DictReader(open(SAIDA, encoding="utf-8"))}
    novas = []
    for pg in range(1, paginas + 1):
        posts = get(f"{API}/posts?search=rateio&per_page=50&page={pg}&_fields=id,date,title,content")
        if not posts:
            break
        for p in posts:
            titulo = limpo(p["title"]["rendered"])
            c = concurso_do_titulo(titulo)
            if not c:
                continue
            fontes = [("post", p["date"], limpo(p["content"]["rendered"]))]
            cp = 1
            while True:
                cs = get(f"{API}/comments?post={p['id']}&per_page=100&page={cp}&search=VOVOPREVIS"
                         "&_fields=date,author_name,content")
                if not cs:
                    break
                fontes += [("comentario", x["date"], limpo(x["content"]["rendered"])) for x in cs
                           if x.get("author_name", "").lower().startswith("vovoteca")]
                if len(cs) < 100:
                    break
                cp += 1
                time.sleep(1)
            for origem, data, texto in fontes:
                for i, e in enumerate(extrair(texto)):
                    chave = (str(p["id"]), origem, f"{data}#{i}")
                    if chave in ja:
                        continue
                    ja.add(chave)
                    # no post, a primeira previsão costuma ser a do concurso do título; as outras, do anterior
                    cc = e.pop("concurso_citado") or c
                    novas.append({"concurso": cc, "post_id": p["id"], "origem": origem, "data": f"{data}#{i}", **e})
            time.sleep(1)
        print(f"página {pg}: {len(novas)} previsões novas até aqui", flush=True)
        time.sleep(1)
    existe = os.path.exists(SAIDA)
    with open(SAIDA, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if not existe:
            w.writeheader()
        w.writerows(novas)
    print(f"vovoteca previsões: {len(novas)} novas gravadas em {SAIDA}")


if __name__ == "__main__":
    main()
