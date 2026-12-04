"""
Decisão da semana (Fase 2, motor/lab_regra.md): QUANDO, QUANTO e O QUE jogar no concurso aberto.

Regra (a que o estudo deixou de pé, medida ao vivo):
  - Semana boa (retorno esperado do valor moderado de R$ 2.592 ≥ 100% pelo modelo): jogar R$ 2.592 no valor
    moderado. No histórico: ~3 semanas por ano, prêmio estimado mediano de R$ 3,5 milhões.
  - Semana comum: não jogar. Se quiser manter a chance, no máximo R$ 50 na máxima chance de 14 (custa ~R$ 2.600
    por ano e quase nunca paga).
Retorno esperado pelo modelo: prêmios do 14 e do 13 sorteados das probabilidades calibradas, ganhadores pelo M3,
IR de 30% acima da isenção, entrando como mais um ganhador. Teste H6 (motor/lab_premio_alto.md, 04/12/2026): o modelo
de ganhadores está calibrado nas semanas de prêmio alto (Loteca e base sueca); o "R$ 80 mil prometidos × R$ 17 mil
recebidos" das 14 semanas escolhidas cabe na sorte (chance de 48%). O resultado é muito concentrado: poucos 14 grandes.
Saída: motor/saida/concurso_N_decisao_semana.json
"""
import csv
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import camada2 as c2  # noqa: E402
import camada3 as c3  # noqa: E402
import combinacao_ideal as ci  # noqa: E402
import lab_rateio as h3  # noqa: E402
import lab_rateio_h3d as h3d  # noqa: E402
import valor_moderado as vm  # noqa: E402

N_SIM = 4000


def aviso_h6():
    """texto do aviso a partir do teste H6 (motor/lab_premio_alto.json)."""
    try:
        h = json.load(open(os.path.join(AQUI, "lab_premio_alto.json"), encoding="utf-8"))
    except Exception:
        return "O lucro esperado vem de poucos 14 grandes; na maioria dos anos a regra perde pouco."
    br = lambda v: f"R$ {v:,.0f}".replace(",", ".")  # noqa: E731
    return (f"Modelo conferido nas semanas de prêmio alto: nas {h['semanas']} semanas boas do histórico esperava "
            f"{br(h['esperado'])} e vieram {br(h['recebido'])}, o que cabe na sorte (chance de {h['p_valor']:.0%}). "
            f"O resultado é muito concentrado: em {h['semanas']} semanas boas o normal é receber perto de "
            f"{br(h['mediana'])}, mas pode ir de {br(h['faixa_5'])} a {br(h['faixa_95'])}.")


AVISO = aviso_h6()
POTV = np.array(h3.POTV)


def premio_estimado(c):
    arq = os.path.join(RAIZ, "coleta", "dados", "premio_estimado.csv")
    if os.path.exists(arq):
        v = [float(r["premio_estimado"]) for r in csv.DictReader(open(arq, encoding="utf-8")) if r["concurso"] == str(c)]
        if v:
            return v[-1], "Mega Loterias"
    rat = c2.rateio()
    ant = rat.get(c - 1) or {}
    v = max(ant.get("estimado_proximo") or 0, ant.get("acumulado_proximo") or 0)
    return (v, "rateio do concurso anterior") if v else (None, None)


def retorno_esperado(P, Q, S, pool, rng):
    """retorno esperado (14 + 13) de um conjunto S de combinações, pelo modelo."""
    rat = c2.rateio()
    u = max(rat)
    la = math.log(rat[u]["arrecadacao"] / c2.PRECO)
    lpool = math.log(pool)
    fr = [r["pool_13"] / r["arrecadacao"] for r in rat.values() if r.get("pool_13", 0) > 0 and r.get("arrecadacao", 0) > 0]
    pool13 = float(np.median(fr)) * rat[u]["arrecadacao"]
    coef = vm.coef_m3()
    LP, LQ = h3.universo(np.asarray(P, float)), h3.universo(Q)
    cum = np.cumsum(P, 1)
    dig = (rng.random((N_SIM, 14))[:, :, None] > cum[None, :, :]).sum(2).clip(0, 2)
    idx = (dig * POTV).sum(1)
    vz = np.stack([idx + (((dig[:, i] + k) % 3) - dig[:, i]) * POTV[i] for i in range(14) for k in (1, 2)], 1)
    W14 = np.maximum(np.exp(h3d.prever_m3(coef, la, LQ[idx], LP[idx], lpool)) - 0.5, 0)
    lq13, lp13 = np.log(np.exp(LQ[vz]).sum(1)), np.log(np.exp(LP[vz]).sum(1))
    z13 = (coef[0] + coef[1] + coef[2] * la + coef[3] * lq13 + coef[4] * lp13 + coef[5] * lq13 ** 2 + coef[6] * lpool
           + coef[7] * lpool * lq13 + coef[8] * lq13)
    W13 = np.maximum(np.exp(z13) - 0.5, 0)
    mask = np.zeros(len(LP), bool)
    mask[S] = True
    premios = mask[idx] * c3.liquido(pool / (W14 + 1)) + mask[vz].sum(1) * c3.liquido(pool13 / (W13 + 1))
    return float(premios.mean()), float((premios > 0).mean())


def indices(vols):
    """volantes (pares do combinacao_ideal) -> índices do universo (jogo 1 = dígito mais significativo)."""
    out = set()
    for par in vols:
        for c in par:
            out.add(int(sum(ci.dig(c, i) * POTV[i] for i in range(14))))
    return np.array(sorted(out))


def main():
    import camada1
    rng = np.random.default_rng(1)
    c = int(sys.argv[1]) if len(sys.argv) > 1 else camada1.concurso_aberto()
    js, P, ult, versao = ci.previsao(c)
    pool, fonte_pool = premio_estimado(c)
    if not pool:
        print(f"decisão: concurso {c} sem prêmio estimado")
        return
    Q, fonte_q = vm.popularidade(c, P)
    mod = vm.montar(c, P, 2592)
    ev_mod, p_premio_mod = retorno_esperado(P, Q, indices(mod["vols"]), pool, rng)
    ret_mod = ev_mod / 2592
    dific = float(sum(1 - max(p) for p in P))
    boa = ret_mod >= 1.0
    if boa:
        acao = {"valor": 2592, "montagem": "Valor moderado", "vols": mod["vols"], "p14": mod["p14"], "p13": mod["p13"]}
        texto = (f"Semana boa: o retorno esperado do valor moderado é {ret_mod:.0%} (≥ 100%). Jogar R$ 2.592 no valor "
                 f"moderado ({len(mod['vols'])} volantes).")
    else:
        vols = ci.max_14(P, 52)  # 13 volantes = R$ 52
        p14, p13 = ci.metricas(vols, P)
        acao = {"valor": 4 * len(vols), "montagem": "Máxima chance (opcional)", "vols": vols, "p14": p14, "p13": p13}
        texto = (f"Semana comum: o retorno esperado do valor moderado é {ret_mod:.0%} (abaixo de 100%). A regra é não "
                 f"jogar; se quiser manter a chance, no máximo R$ {4 * len(vols)} na máxima chance de 14.")
    out = {"concurso": c, "previsao": versao, "previsao_em_utc": ult, "boa": boa, "texto": texto,
           "retorno_esperado_moderado": ret_mod, "chance_algum_premio_moderado": p_premio_mod,
           "premio_estimado": pool, "fonte_premio": fonte_pool, "popularidade": fonte_q, "dificuldade": dific,
           "acao": {k: v for k, v in acao.items() if k != "vols"},
           "volantes_marcas": [ci.txt_volante(par) for par in acao["vols"]],
           "aviso": AVISO}
    json.dump(out, open(os.path.join(AQUI, "saida", f"concurso_{c}_decisao_semana.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(texto)
    print(f"prêmio estimado R$ {pool:,.0f} ({fonte_pool}) · dificuldade {dific:.2f} · popularidade: {fonte_q}")


if __name__ == "__main__":
    main()
