"""Fase 24-E — módulo ISOLADO de economia do sistema (pesquisa; lê exportações somente-leitura, não toca a operação).

    python custos.py REUNIOES.jsonl AI_CALLS.jsonl CANDLES_1H.txt SAIDA.json

Entradas (exportadas do Postgres oficial com SELECT, sem credenciais):
- REUNIOES.jsonl: uma reunião por linha {at, symbol, acao, ia_usd, posicao, tipo_wait, contrib, duracao_ms};
- AI_CALLS.jsonl: uma chamada por linha {at, day, agent, model, tokens, usd, status};
- CANDLES_1H.txt: "SIMBOLO|open_time_ms|fechamento".

Premissas explícitas (fontes no relatório). Valores em R$ e US$ ficam separados; a conversão só aparece nos
cenários de ponto de equilíbrio, com o câmbio como parâmetro declarado.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean

PREMISSAS = {
    "vps_brl_mes": 108.99,                 # Hostinger KVM 2 (conector, leitura em 16/12/2026)
    "dominio_brl_ano": 333.08,             # domínio .TECH (conector, mesma leitura)
    "taxa_por_lado": 0.0010,               # premissa do sistema (dossiê): taxa 0,10%
    "derrapagem_por_lado": 0.0005,         # premissa do sistema (dossiê): derrapagem 0,05%
    "limite_ia_usd_dia": 0.50,
    "limite_ia_usd_mes": 5.00,
}
AMOSTRA_MINIMA = 30


def ler_jsonl(caminho) -> list[dict]:
    out = []
    for linha in open(caminho, encoding="utf-8", errors="replace"):
        linha = linha.strip()
        if linha.startswith("{"):
            out.append(json.loads(linha))
    return out


def ler_candles(caminho) -> dict[str, dict[int, float]]:
    out: dict[str, dict[int, float]] = defaultdict(dict)
    for linha in open(caminho, encoding="utf-8", errors="replace"):
        p = linha.strip().split("|")
        if len(p) == 3:
            out[p[0]][int(p[1])] = float(p[2])
    return out


def custo_fixo_brl_mes(prem=PREMISSAS) -> float:
    return prem["vps_brl_mes"] + prem["dominio_brl_ano"] / 12


def custo_ida_e_volta(prem=PREMISSAS) -> float:
    return 2 * (prem["taxa_por_lado"] + prem["derrapagem_por_lado"])


def ia_por_agente(chamadas: list[dict]) -> dict:
    g = defaultdict(lambda: {"chamadas": 0, "usd": 0.0, "tokens": 0, "falhas": 0, "modelos": set()})
    for c in chamadas:
        a = g[c["agent"]]
        a["chamadas"] += 1; a["usd"] += float(c["usd"] or 0); a["tokens"] += int(c["tokens"] or 0)
        a["falhas"] += c.get("status") != "ok"; a["modelos"].add(c["model"])
    return {k: {"chamadas": v["chamadas"], "usd": round(v["usd"], 6), "tokens": v["tokens"],
                "usd_por_chamada": round(v["usd"] / v["chamadas"], 6), "falhas": v["falhas"],
                "modelos": sorted(v["modelos"])} for k, v in sorted(g.items(), key=lambda kv: -kv[1]["usd"])}


def ia_por_dia(chamadas: list[dict]) -> dict:
    d = defaultdict(float)
    for c in chamadas:
        d[c["day"]] += float(c["usd"] or 0)
    return {k: round(v, 6) for k, v in sorted(d.items())}


def projecao_ia_mensal(por_dia: dict, ultimos: int = 7) -> float | None:
    dias = list(por_dia.values())[-ultimos:]
    return round(mean(dias) * 30, 4) if dias else None


def custos_unitarios(reunioes: list[dict], chamadas: list[dict], operacoes: int) -> dict:
    total = sum(float(c["usd"] or 0) for c in chamadas)
    n = len(reunioes)
    decisoes = sum(1 for r in reunioes if r.get("acao") not in (None, "WAIT"))
    return {
        "ia_total_usd": round(total, 6),
        "reunioes": n,
        "usd_por_reuniao": round(total / n, 6) if n else None,
        "decisoes_nao_wait": decisoes,
        "usd_por_decisao_nao_wait": round(total / decisoes, 6) if decisoes else "indefinido (nenhuma decisão de compra ou venda)",
        "operacoes": operacoes,
        "usd_por_operacao": round(total / operacoes, 6) if operacoes else "indefinido (nenhuma operação)",
        "reunioes_com_ia": sum(1 for r in reunioes if float(r.get("ia_usd") or 0) > 0),
    }


def ponto_de_equilibrio(capital_brl: float, operacoes_mes: float, ia_usd_mes: float, cambio_brl_por_usd: float,
                        fracao_por_operacao: float = 1.0, prem=PREMISSAS) -> dict:
    """Retorno bruto mensal necessário para empatar: custo fixo + IA + custo de negociação, sobre o capital."""
    fixo = custo_fixo_brl_mes(prem) + ia_usd_mes * cambio_brl_por_usd
    negociacao = operacoes_mes * custo_ida_e_volta(prem) * fracao_por_operacao
    return {"capital_brl": capital_brl, "custo_fixo_mais_ia_brl_mes": round(fixo, 2),
            "parcela_infra_pct_mes": round(100 * fixo / capital_brl, 3),
            "parcela_negociacao_pct_mes": round(100 * negociacao, 3),
            "retorno_bruto_necessario_pct_mes": round(100 * (fixo / capital_brl + negociacao), 3)}


def retorno_futuro(candles: dict, simbolo: str, at_iso: str, horas: int = 24) -> float | None:
    """Retorno do fechamento da hora da reunião até `horas` depois (só para avaliar contribuição; é futuro de propósito)."""
    t = datetime.fromisoformat(at_iso.replace("Z", "+00:00"))
    hora = int(t.timestamp()) // 3600 * 3600 * 1000 - 3_600_000     # candle analisado: aberto em H−1
    serie = candles.get(simbolo, {})
    a, b = serie.get(hora), serie.get(hora + horas * 3_600_000)
    return (b / a - 1) if a and b else None


def contribuicao_agentes(reunioes: list[dict], candles: dict, ia: dict) -> dict:
    g = defaultdict(lambda: {"reunioes": 0, "sinais": defaultdict(int), "modos": defaultdict(int), "objecoes": 0,
                             "acertos": [], "ret_com_objecao": []})
    for r in reunioes:
        fut = retorno_futuro(candles, r["symbol"], r["at"])
        for ag, c in (r.get("contrib") or {}).items():
            a = g[ag]
            a["reunioes"] += 1; a["sinais"][c["sinal"]] += 1; a["modos"][c["modo"]] += 1
            a["objecoes"] += int(c.get("objecoes") or 0)
            if fut is not None and c["sinal"] in ("BUY", "SELL"):
                a["acertos"].append((fut > 0) == (c["sinal"] == "BUY"))
            if fut is not None and int(c.get("objecoes") or 0) > 0:
                a["ret_com_objecao"].append(fut)
    out = {}
    for ag, a in sorted(g.items()):
        n_dir = len(a["acertos"])
        out[ag] = {
            "reunioes": a["reunioes"], "sinais": dict(a["sinais"]), "modos": dict(a["modos"]),
            "fracao_nao_wait_pct": round(100 * (a["reunioes"] - a["sinais"].get("WAIT", 0)) / a["reunioes"], 1),
            "objecoes": a["objecoes"],
            "sinais_direcionais_avaliados_24h": n_dir,
            "acerto_direcional_24h_pct": round(100 * sum(a["acertos"]) / n_dir, 1) if n_dir else None,
            "retorno_medio_24h_quando_objetou_pct": round(100 * mean(a["ret_com_objecao"]), 3) if a["ret_com_objecao"] else None,
            "custo_ia_usd": ia.get(ag, {}).get("usd", 0.0),
            "contribuicao_mensuravel": ("amostra insuficiente" if 0 < n_dir < AMOSTRA_MINIMA else
                                        "nenhuma (só WAIT, sem objeções)" if n_dir == 0 and a["objecoes"] == 0 else
                                        "só objeções" if n_dir == 0 else "avaliável"),
        }
    return out


SUBSTITUICOES = {
    "ORACLE": ("resumo descritivo de mercado em texto", "modelo de texto fixo preenchido por cálculo (preço, variação, ATR, "
               "RSI, níveis) — o próprio relatório de 'calculo' já produz isso quando a IA está pausada"),
    "PULSE": ("leitura de notícias e sentimento", "contagem determinística de títulos corroborados por fonte e palavras-chave "
              "fixas; IA no máximo 1 vez por dia (resumo diário)"),
    "SUPERVISOR": ("moderação da reunião", "regras de quórum e validação de JSON já existentes (determinísticas)"),
    "STRATEGIST": ("proposta de plano quando há oportunidade", "regra do motor (TREND + objeções) já decide 100% dos casos "
                   "replicados (94/94 na 24-A); IA só como explicação opcional"),
    "CHALLENGER": ("contra-argumento", "lista determinística de objeções dos agentes de cálculo (VOLUME, SENTINEL, GUARDIAN)"),
    "MAGNUS": ("síntese da decisão", "a decisão final já é a do motor de regras subordinado ao risco; IA vira só narrativa"),
}


def main(reun, chamadas, candles_arq, saida, operacoes: int = 0):
    R = ler_jsonl(reun); C = ler_jsonl(chamadas); K = ler_candles(candles_arq)
    ia = ia_por_agente(C); dia = ia_por_dia(C)
    proj = projecao_ia_mensal(dia)
    # o limite mensal (US$ 5) é aplicado pelo próprio sistema: a projeção nunca passa dele
    ia_mes = min(proj or 0.0, PREMISSAS["limite_ia_usd_mes"])
    out = {"premissas": PREMISSAS, "periodo": [R[0]["at"], R[-1]["at"]] if R else None,
           "custo_fixo_brl_mes": round(custo_fixo_brl_mes(), 2), "custo_ida_e_volta_pct": 100 * custo_ida_e_volta(),
           "ia_por_dia_usd": dia, "ia_projecao_mensal_usd_sem_limite": proj, "ia_mensal_usd_considerada": ia_mes, "ia_por_agente": ia,
           "unitarios": custos_unitarios(R, C, operacoes),
           # 8,4 entradas por 30 dias (frequência medida na 24-B); fração do capital por operação em dois cenários
           "ponto_de_equilibrio": {f"capital_{cap}_cambio_{cb}_fracao_{fr}": ponto_de_equilibrio(cap, 8.4, ia_mes, cb, fr)
                                   for cap in (5_000, 10_000, 50_000) for cb in (5.0, 6.0) for fr in (0.1, 1.0)},
           "contribuicao_agentes": contribuicao_agentes(R, K, ia),
           "substituicoes_deterministicas_propostas": {k: {"funcao_atual": a, "substituto": b} for k, (a, b) in SUBSTITUICOES.items()}}
    Path(saida).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


if __name__ == "__main__":
    main(*sys.argv[1:5])
