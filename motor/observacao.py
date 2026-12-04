"""
Placar das ideias em observação: tudo o que foi testado e ainda não entrou no motor, com a medida mais recente e
quanto falta para passar no critério. Nada aqui muda a previsão: quando uma ideia passa no teste dela (força ≥ 2 no
teste no tempo, ou o critério do pré-registro), quem liga é o próprio teste.

Lê:  motor/kpis_modelo.json, motor/motivacao.json, motor/pistas.json, motor/pilares.json, motor/nuances.json, motor/lab_externas.json,
     motor/lab_protecao.json, motor/lab_tipo_semana.json
Grava: motor/observacao.json (o painel mostra na aba Desempenho)
Uso: python motor/observacao.py
"""
import datetime
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
LIMITE = 2.0


def ler(nome):
    try:
        return json.load(open(os.path.join(AQUI, nome), encoding="utf-8"))
    except Exception:
        return None


def situacao(f):
    if f is None:
        return "coletando"
    return "passou" if f >= LIMITE else ("promissora" if f >= 0.5 else ("neutra" if f > -0.5 else "atrapalha"))


def item(grupo, nome, forca, jogos=None, nota="", fonte="", status=None):
    return {"grupo": grupo, "nome": nome, "forca": None if forca is None else round(float(forca), 2),
            "limite": LIMITE, "jogos": jogos, "situacao": status or situacao(forca), "nota": nota, "fonte": fonte}


def montar():
    out = []
    k = ler("kpis_modelo.json") or {}
    for nome, v in (k.get("por_kpi") or {}).items():
        out.append(item("Indicadores do jogo", nome, v.get("forca"), v.get("jogos"),
                        "força sobre a odd no teste no tempo (testes de segunda)", "motor/kpis.md",
                        None if v.get("forca") is not None else "coletando"))
    m = ler("motivacao.json")
    if m:
        out.append(item("Motivação pela tabela", "Visitante sem nada em jogo vence menos que a odd", m.get("forca"), 906,
                        "reta final; mesmo sentido todos os anos de 2019 a 2026", "motor/motivacao.md"))
    p = ler("pilares.json") or {}
    mix = ((p.get("odds") or {}).get("mistura") or {}).get("0.15")
    if mix:
        out.append(item("Pilares sem odds", "Pilares (xG, domínio, viagem) somados às odds", mix[3],
                        (p.get("odds") or {}).get("jogos"), "15% de peso nos pilares", "motor/pilares.md"))
    pi = ler("pistas.json") or {}
    for x in pi.get("pistas") or []:
        if "meta_jogos" in x:  # contagem ao vivo pré-registrada (H1b): decide com 300 jogos, z > 2
            out.append(item("Pistas (medidas toda semana)", x["nome"], None, x.get("jogos"),
                            x["nota"] + "; no histórico: +5 pontos, força +0,93 no tempo",
                            "motor/pre_registro.md (H1b)",
                            "passou" if x.get("jogos", 0) >= x["meta_jogos"] and x.get("z", 0) > 2 else
                            f"contando ao vivo ({x.get('jogos', 0)} de {x['meta_jogos']})"))
        else:
            out.append(item("Pistas (medidas toda semana)", x["nome"], x.get("forca"), x.get("jogos"), x["nota"],
                            "motor/pistas.py"))
    if not pi:
        out.append(item("Pistas (medidas toda semana)", "Empate em jogo de clube pequeno", 0.93, 697,
                        "medida de 03/12/2026; o recálculo semanal ainda não rodou", "motor/lab_ineficiencias.md"))
    n = ler("nuances.json") or {}
    for x in n.get("confirmadas") or []:
        out.append(item("Nuances (descoberta e conferência)", f"{x['sinal']} ({x['segmento']})", None,
                        x.get("jogos_descoberta", 0) + x.get("jogos_conferencia", 0),
                        f"z na descoberta {x.get('z')}; confirmou o sentido na conferência; real {x.get('real', 0):.0%} × "
                        f"odd {x.get('previsto', 0):.0%}", "motor/nuances.md", "confirmada, fora do motor"))
    e = ler("lab_externas.json")
    if e:
        out.append(item("Rateio (loterias externas)", "Redução contra o público", None, None,
                        "ganhou da máxima chance na Suécia (+6,1%), empatou na Loteca (H4e)", "motor/lab_externas.md",
                        "ganha lá fora, empata aqui" if e.get("sueca") else "não passou"))
    pr = ler("lab_protecao.json")
    if pr:
        out.append(item("Montagem", "Proteção por motivação (seco vira duplo)", None, pr.get("trocas"),
                        f"{pr.get('ganhos')} ganhos × {pr.get('perdas')} perdas", "motor/lab_protecao.md",
                        "aprovada" if pr.get("aprovada") else "descartada"))
    ts = ler("lab_tipo_semana.json")
    if ts:
        out.append(item("Escolha da semana", "Tipo de semana em que o sistema se paga", None, None,
                        "prêmio alto, público concentrado, grade difícil (H7)", "motor/lab_tipo_semana.md",
                        {"caminho": "aprovada", "melhora": "melhora sem fechar"}.get(ts.get("veredito"), "sem caminho")))
    ordem = {"passou": 0, "promissora": 1, "confirmada, fora do motor": 2, "ganha lá fora, empata aqui": 3,
             "contando ao vivo": 3,
             "neutra": 4, "coletando": 5, "atrapalha": 6}
    out.sort(key=lambda x: (ordem.get(x["situacao"].split(" (")[0], 7), -(x["forca"] if x["forca"] is not None else -9)))
    return {"atualizado_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
            "limite": LIMITE, "ideias": out}


def main():
    d = montar()
    json.dump(d, open(os.path.join(AQUI, "observacao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    perto = [x for x in d["ideias"] if x["forca"] is not None and 0.5 <= x["forca"] < LIMITE]
    print(f"observação: {len(d['ideias'])} ideias; perto do critério: " +
          ", ".join(f"{x['nome']} ({x['forca']})" for x in perto[:5]))


if __name__ == "__main__":
    main()
