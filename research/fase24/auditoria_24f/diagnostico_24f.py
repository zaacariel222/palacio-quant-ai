"""Fase 24-F — DIAGNÓSTICO das perdas do Lab V2 (NÃO é nova confirmação: os dados 2023–2026 já foram examinados).

    python diagnostico_24f.py DADOS4H MANIFESTO_FASE22.json SAIDA.json

Reprocessa o período de confirmação com as configurações congeladas (ESCOLHAS.json, commit 68ffabd) em dois
motores independentes e decompõe o resultado: contabilidade, rebalanceamento, taxas, deslizamento,
deslistados, idade do ativo, liquidez, exposição e ambiente de mercado.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI)); sys.path.insert(0, str(AQUI.parent / "lab_v2"))
import motor_ref as R  # noqa: E402
import motor_v2 as V  # noqa: E402
from lab_v2 import CONF, FIM, desejo as desejo_v2, ms  # noqa: E402

ESCOLHAS = json.load(open(AQUI.parent / "lab_v2" / "ESCOLHAS.json"))["escolhas"]
T_ = V.CUSTO


def volumes(pasta: Path, nomes, t_grade) -> np.ndarray:
    """Volume em USDT (volume-base × fechamento), lido de forma independente do motor_v2."""
    idx = {int(v): i for i, v in enumerate(t_grade)}
    out = np.full((len(t_grade), len(nomes)), np.nan)
    for j, s in enumerate(nomes):
        for linha in csv.reader(open(pasta / f"{s}_4h.csv")):
            i = idx.get(int(float(linha[0])))
            if i is not None:
                out[i, j] = float(linha[5]) * float(linha[4])
    return out


def ret_total(eq_final: float) -> float:
    return round((eq_final - 1) * 100, 2)


def queda(eq: np.ndarray) -> float:
    eq = eq[np.isfinite(eq)]
    return round(float((eq / np.maximum.accumulate(eq) - 1).min()) * 100, 2)


def resumo_ref(r: R.Resultado, ini: int) -> dict:
    ops = [op.retorno for op in r.operacoes]
    ganhos = [x for x in ops if x > 0]; perdas = [x for x in ops if x <= 0]
    return {"retorno_pct": ret_total(r.patrimonio[-1]), "queda_maxima_pct": queda(r.patrimonio[ini:]),
            "operacoes": len(ops), "acerto_pct": round(100 * len(ganhos) / len(ops), 1) if ops else None,
            "profit_factor": round(sum(ganhos) / -sum(perdas), 3) if perdas and sum(perdas) < 0 else None,
            "media_por_operacao_pct": round(100 * float(np.mean(ops)), 3) if ops else None,
            "mediana_por_operacao_pct": round(100 * float(np.median(ops)), 3) if ops else None,
            "taxas_pagas_em_fracao_do_capital_inicial": round(r.taxas_pagas, 4),
            "exposicao_media_pct": round(100 * float(np.mean(r.exposicao[ini:])), 1),
            "posicoes_medias": round(float(np.mean(r.n_posicoes[ini:])), 2)}


def decompor(r: R.Resultado, nomes, status, inicio_ativo, vol20, t_grade) -> dict:
    """Contribuição de cada grupo de operações, em fração do capital inicial (resultado em dinheiro, não %)."""
    linhas = []
    for op in r.operacoes:
        j = op.ativo; i = op.barra_entrada
        idade_dias = (t_grade[i] - inicio_ativo[j]) / 86_400_000
        linhas.append((nomes[j], status.get(nomes[j], "?"), idade_dias, vol20[i - 1, j], op.recebido_saida - op.custo_entrada, op.retorno))
    out = {}
    def grupo(nome, filtro):
        sel = [x for x in linhas if filtro(x)]
        out[nome] = {"operacoes": len(sel), "resultado_em_capital_inicial": round(sum(x[4] for x in sel), 4),
                     "media_por_operacao_pct": round(100 * float(np.mean([x[5] for x in sel])), 2) if sel else None}
    grupo("ativos_hoje_BREAK_(deslistados)", lambda x: x[1] == "BREAK")
    grupo("ativos_hoje_TRADING", lambda x: x[1] == "TRADING")
    grupo("idade_<180_dias", lambda x: x[2] < 180)
    grupo("idade_180_a_730_dias", lambda x: 180 <= x[2] < 730)
    grupo("idade_>=730_dias", lambda x: x[2] >= 730)
    v = np.array([x[3] for x in linhas if np.isfinite(x[3])])
    if len(v) >= 5:
        q = np.quantile(v, [0.2, 0.4, 0.6, 0.8])
        faixas = [(-np.inf, q[0]), (q[0], q[1]), (q[1], q[2]), (q[2], q[3]), (q[3], np.inf)]
        for n, (a, b) in enumerate(faixas, 1):
            grupo(f"liquidez_quintil_{n}_(1=menor)", lambda x, a=a, b=b: np.isfinite(x[3]) and a <= x[3] < b)
        out["liquidez_limites_usdt_por_4h"] = [round(float(x)) for x in q]
    por_ativo = {}
    for x in linhas:
        por_ativo[x[0]] = por_ativo.get(x[0], 0.0) + x[4]
    pior = sorted(por_ativo.items(), key=lambda kv: kv[1])[:10]
    out["10_piores_ativos"] = [{"ativo": a, "status_hoje": status.get(a, "?"), "resultado_em_capital_inicial": round(v, 4)} for a, v in pior]
    out["soma_dos_10_piores"] = round(sum(v for _, v in pior), 4)
    out["soma_de_todos"] = round(sum(por_ativo.values()), 4)
    return out


def ambiente(p: V.Painel, ini: int, status, nomes) -> dict:
    """Ambiente de mercado do universo no período: como o universo se comportou, sem estratégia."""
    c = p.c[ini:]
    primeiro = np.array([c[np.isfinite(c[:, j]), j][0] if np.isfinite(c[:, j]).any() else np.nan for j in range(c.shape[1])])
    ultimo = np.array([c[np.isfinite(c[:, j]), j][-1] if np.isfinite(c[:, j]).any() else np.nan for j in range(c.shape[1])])
    r = ultimo / primeiro - 1
    vivos_inicio = np.isfinite(c[0])
    # comprar e manter SEM rebalanceamento: pesos iguais entre os ativos vivos no início; deslistado sai ao último preço
    bh_sem_reb = float(np.nanmean(np.where(vivos_inicio, r, np.nan)))
    anos = {}
    t = p.t[ini:]
    for a in (2023, 2024, 2025, 2026):
        sel = (t >= ms(a, 1)) & (t < ms(a + 1, 1))
        cc = c[sel]
        f = np.array([cc[np.isfinite(cc[:, j]), j][0] if np.isfinite(cc[:, j]).any() else np.nan for j in range(cc.shape[1])])
        u = np.array([cc[np.isfinite(cc[:, j]), j][-1] if np.isfinite(cc[:, j]).any() else np.nan for j in range(cc.shape[1])])
        ra = u / f - 1
        anos[str(a)] = {"mediana_dos_ativos_pct": round(100 * float(np.nanmedian(ra)), 1),
                        "fracao_de_ativos_em_alta_pct": round(100 * float(np.nanmean(ra > 0)), 1)}
    lacunas = 0
    for j in range(c.shape[1]):
        v = np.isfinite(c[:, j])
        if v.any():
            a, b = np.argmax(v), len(v) - np.argmax(v[::-1])
            lacunas += int((~v[a:b]).sum())
    return {"ativos": int(c.shape[1]), "vivos_no_inicio": int(vivos_inicio.sum()),
            "mediana_do_retorno_por_ativo_no_periodo_pct": round(100 * float(np.nanmedian(r)), 1),
            "fracao_de_ativos_com_retorno_positivo_pct": round(100 * float(np.nanmean(r > 0)), 1),
            "comprar_e_manter_sem_rebalanceamento_pct": round(100 * bh_sem_reb, 2),
            "por_ano": anos, "barras_ausentes_no_meio_das_series": lacunas,
            "ativos_hoje_BREAK": int(sum(1 for s in nomes if status.get(s) == "BREAK"))}


def main(dados, manifesto, saida):
    dados = Path(dados)
    man = json.load(open(manifesto))
    status = {s: v["status"] for s, v in man["incluidos"].items()}
    painel, excl = V.Painel.ler(dados, excluir=V.EXAMINADOS)
    p, ini = painel.recorte(CONF, FIM)
    inicio_ativo = np.array([painel.t[np.isfinite(painel.c[:, j])][0] for j in range(len(painel.nomes))])
    vol = volumes(dados, p.nomes, p.t)
    vol20 = V.media(vol, 20)
    out = {"tipo": "DIAGNÓSTICO — dados 2023–2026 já examinados; não é confirmação independente",
           "gerado_em": datetime.now(timezone.utc).isoformat(), "escolhas_congeladas": ESCOLHAS,
           "ambiente": ambiente(p, ini, status, p.nomes), "familias": {}}
    for f, cfg in ESCOLHAS.items():
        cfg = tuple(cfg)
        d = desejo_v2(p, cfg)
        g, _, ops_v2 = V.carteira(p, d, T_, ini)
        r_pesos = R.simular(p.o, p.c, d, ini, taxa=T_, modo="pesos", taxa_no_reajuste=False)
        r_pesos_tx = R.simular(p.o, p.c, d, ini, taxa=T_, modo="pesos", taxa_no_reajuste=True)
        r_un = R.simular(p.o, p.c, d, ini, taxa=T_, modo="unidades")
        r_un0 = R.simular(p.o, p.c, d, ini, taxa=0.0, modo="unidades")
        r_un_desl = R.simular(p.o, p.c, d, ini, taxa=T_, desliz=0.001, modo="unidades")
        bloco = {
            "motor_v2_retorno_pct": ret_total(np.prod(1 + g)),
            "motor_v2_operacoes": len(ops_v2),
            "referencia_pesos_como_v2_pct": ret_total(r_pesos.patrimonio[-1]),
            "referencia_pesos_cobrando_reajuste_pct": ret_total(r_pesos_tx.patrimonio[-1]),
            "referencia_unidades_sem_rebalanceamento": resumo_ref(r_un, ini),
            "referencia_unidades_sem_taxa_pct": ret_total(r_un0.patrimonio[-1]),
            "referencia_unidades_mais_0,1%_deslizamento_pct": ret_total(r_un_desl.patrimonio[-1]),
            "decomposicao_unidades": decompor(r_un, p.nomes, status, inicio_ativo, vol20, p.t),
        }
        if cfg[0] == "donchian" and len(cfg) == 2:
            bloco["sinal_reescrito_identico"] = bool(np.array_equal(R.sinal_donchian(p.h, p.l, p.c, cfg[1]), d))
        if cfg[0] == "momentum":
            bloco["sinal_reescrito_identico"] = bool(np.array_equal(R.sinal_momentum(p.c, cfg[1]), d))
        out["familias"][f] = bloco
        print(f, json.dumps({k: v for k, v in bloco.items() if k != "decomposicao_unidades"}, ensure_ascii=False), flush=True)
    json.dump(out, open(saida, "w"), indent=1, ensure_ascii=False, default=float)
    print("ambiente", json.dumps(out["ambiente"], ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:4])
