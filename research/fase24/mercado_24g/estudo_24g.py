"""Fase 24-G — estudo EXPLORATÓRIO: as estratégias perderam por ficarem expostas em condições inadequadas?

    python estudo_24g.py DADOS4H SAIDA.json

Os dois períodos (2019–2022 e 2023–2026) JÁ FORAM EXAMINADOS no Lab V2. Nada aqui é confirmação: o objetivo é
gerar hipóteses para pré-registro no Lab V3, que exigirá dados inéditos. Configurações congeladas (68ffabd).
Motor: motor_ref (modo unidades, taxa 0,15% por lado).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
for sub in ("", "../auditoria_24f", "../lab_v2"):
    sys.path.insert(0, str((AQUI / sub).resolve()))
import condicoes as C  # noqa: E402
import motor_ref as R  # noqa: E402
import motor_v2 as V  # noqa: E402
from diagnostico_24f import volumes  # noqa: E402
from lab_v2 import CONF, DEV, FIM, desejo as desejo_v2  # noqa: E402

ESCOLHAS = json.load(open(AQUI.parent / "lab_v2" / "ESCOLHAS.json"))["escolhas"]
CONDS = ["alta", "baixa", "lateral", "volatilidade_extrema", "liquidez_insuficiente", "correlacao_excessiva",
         "mudanca_de_regime", "risco_sistemico"]
LIMITE_LIQ = 1_000_000  # USDT por barra de 4 h (média de 20 barras)


def so_entrada_sem(desejo, proibido):
    """Mantém posições existentes, mas proíbe ENTRAR onde `proibido` é verdadeiro."""
    d = np.zeros_like(desejo, dtype=bool); ant = np.zeros(desejo.shape[1], bool)
    for i in range(len(desejo)):
        d[i] = desejo[i].astype(bool) & (ant | ~proibido[i])
        ant = d[i]
    return d.astype(float)


def resumo(r: R.Resultado, ini: int) -> dict:
    eq = r.patrimonio[ini:]
    ops = [op.retorno for op in r.operacoes]
    return {"retorno_pct": round((eq[-1] - 1) * 100, 2),
            "queda_maxima_pct": round(float((eq / np.maximum.accumulate(eq) - 1).min()) * 100, 2),
            "operacoes": len(ops), "media_por_operacao_pct": round(100 * float(np.mean(ops)), 2) if ops else None,
            "exposicao_media_pct": round(100 * float(np.mean(r.exposicao[ini:])), 1)}


def por_condicao(r: R.Resultado, cond: dict) -> dict:
    out = {}
    for nome in CONDS:
        sel = [op for op in r.operacoes if cond[nome][op.barra_entrada - 1]]
        out[nome] = {"operacoes": len(sel),
                     "media_por_operacao_pct": round(100 * float(np.mean([o.retorno for o in sel])), 2) if sel else None,
                     "resultado_em_capital_inicial": round(sum(o.recebido_saida - o.custo_entrada for o in sel), 4)}
    return out


def periodo(painel, dados, ini_ms, fim_ms) -> dict:
    p, ini = painel.recorte(ini_ms, fim_ms)
    v = volumes(dados, p.nomes, p.t)
    cond = C.condicoes(p.c, v)
    liq_baixa = C.liquidez_baixa(v, LIMITE_LIQ)
    pico = C.pico_de_volume(v)
    tempo = {k: round(100 * float(np.mean(cond[k][ini:])), 1) for k in CONDS}
    ind = cond["indice"][ini:]
    eq_bh = ind / ind[0]
    out = {"tempo_em_cada_condicao_pct": tempo,
           "indice_pesos_iguais_retorno_pct": round((eq_bh[-1] - 1) * 100, 2),
           "familias": {}}
    for f, cfg in ESCOLHAS.items():
        d = desejo_v2(p, tuple(cfg)).astype(bool)
        ruim = cond["baixa"] | cond["risco_sistemico"]
        variantes = {
            "base": d,
            "G1_so_com_amplitude>=50%": d & (cond["amplitude"] >= 0.5)[:, None],
            "G2_fora_em_baixa_ou_risco_sistemico": d & ~ruim[:, None],
            "G3_sem_ativos_de_liquidez_<1M": d & ~liq_baixa,
            "G4_sem_entrar_em_pico_de_volume": so_entrada_sem(d, pico).astype(bool),
            "G6_fora_em_volatilidade_extrema": d & ~cond["volatilidade_extrema"][:, None],
            "G7_G2+G3+G4": so_entrada_sem(d & ~ruim[:, None] & ~liq_baixa, pico).astype(bool),
        }
        res = {}
        for nome, dd in variantes.items():
            r = R.simular(p.o, p.c, dd.astype(float), ini, conferir=False)
            res[nome] = resumo(r, ini)
            if nome == "base":
                res["base"]["por_condicao_na_entrada"] = por_condicao(r, cond)
        r5 = R.simular(p.o, p.c, d.astype(float), ini, fracao_vaga=0.05, conferir=False)
        res["G5_exposicao_maxima_50%"] = resumo(r5, ini)
        out["familias"][f] = res
        print(f, {k: v["retorno_pct"] for k, v in res.items()}, flush=True)
    return out


def main(dados, saida):
    dados = Path(dados)
    painel, _ = V.Painel.ler(dados, excluir=V.EXAMINADOS)
    out = {"tipo": "EXPLORATÓRIO — os dois períodos já foram examinados; gera hipóteses, não confirma nada",
           "gerado_em": datetime.now(timezone.utc).isoformat(), "limite_liquidez_usdt_4h": LIMITE_LIQ,
           "periodos": {}}
    for nome, a, b in (("2019-2022", DEV, CONF), ("2023-2026", CONF, FIM)):
        print("==", nome, flush=True)
        out["periodos"][nome] = periodo(painel, dados, a, b)
        json.dump(out, open(saida, "w"), indent=1, ensure_ascii=False, default=float)


if __name__ == "__main__":
    main(*sys.argv[1:3])
