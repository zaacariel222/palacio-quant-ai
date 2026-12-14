"""Fase 06.3 — registro prospectivo completo, sem tocar nas tabelas da Fase 06.1.

A tabela `previsoes_detalhe` (somente acréscimo) acrescenta a cada previsão: horário UTC, ativo, horizonte, versão da
estratégia, dados considerados (último candle, quantidade, SHA-256 dos fechamentos), motivo e agentes participantes.
Resultado observado e custos continuam na tabela `resultados` (gravada só depois do fim do alvo).

Previsões antigas, gravadas antes desta tabela existir, recebem detalhe DERIVADO do próprio registro original
(`origem = 'derivado_do_registro_original'`); nada é previsto de novo nem alterado.

Relatórios: 24 h, 48 h, 72 h, 7, 15, 30, 60 e 90 dias contados do início; horizonte não transcorrido não tem número.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone

HORIZONTES = {"24h": 1, "48h": 2, "72h": 3, "7d": 7, "15d": 15, "30d": 30, "60d": 60, "90d": 90}
DIA_MS = 86_400_000

ESQUEMA = """
CREATE TABLE IF NOT EXISTS previsoes_detalhe (
  previsao_id INTEGER PRIMARY KEY REFERENCES previsoes(id), registrado_utc TEXT NOT NULL, ativo TEXT NOT NULL,
  horizonte TEXT NOT NULL, versao_estrategia TEXT NOT NULL, dados_considerados TEXT NOT NULL, previsao TEXT NOT NULL,
  motivo TEXT NOT NULL, agentes TEXT NOT NULL, origem TEXT NOT NULL CHECK (origem IN ('registro_original','derivado_do_registro_original')));
CREATE TRIGGER IF NOT EXISTS previsoes_detalhe_sem_update BEFORE UPDATE ON previsoes_detalhe BEGIN SELECT RAISE(ABORT, 'somente acréscimo'); END;
CREATE TRIGGER IF NOT EXISTS previsoes_detalhe_sem_delete BEFORE DELETE ON previsoes_detalhe BEGIN SELECT RAISE(ABORT, 'somente acréscimo'); END;
"""


def _utc(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat(timespec="seconds")


def preparar(con) -> None:
    con.executescript(ESQUEMA)


def _config_partes(config: str) -> tuple[str, str, str, str]:
    partes = config.split("/", 3)
    if len(partes) != 4:  # chave fora do padrão família/tf/ativo/parâmetro: registra como veio, sem adivinhar
        return config, "desconhecido", "desconhecido", ""
    familia, tf, ativo, param = partes
    return familia, tf, ativo, param


def detalhar(con, previsao_id: int, *, dados: dict, motivo: str, agentes: list[str], origem: str = "registro_original") -> None:
    row = con.execute("SELECT registrado_em_ms, config, versao, posicao, probabilidade, alvo_inicio_ms, alvo_fim_ms "
                      "FROM previsoes WHERE id = ?", (previsao_id,)).fetchone()
    if row is None or con.execute("SELECT 1 FROM previsoes_detalhe WHERE previsao_id = ?", (previsao_id,)).fetchone():
        return
    reg, config, versao, pos, prob, a0, a1 = row
    familia, tf, ativo, param = _config_partes(config)
    previsao = {"posicao_alvo": pos, "probabilidade": prob, "alvo_utc": [_utc(a0), _utc(a1)],
                "leitura": "comprado" if pos > 0 else "em caixa"}
    with con:
        con.execute("INSERT INTO previsoes_detalhe VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (previsao_id, _utc(reg), ativo, tf, f"{familia}{param}@{versao}", json.dumps(dados, ensure_ascii=False),
                     json.dumps(previsao, ensure_ascii=False), motivo, json.dumps(agentes, ensure_ascii=False), origem))


def completar_antigas(con) -> int:
    """Detalhe derivado para previsões gravadas antes desta tabela. Usa só o que foi gravado na época."""
    preparar(con)
    n = 0
    for pid, config, ev in con.execute("SELECT p.id, p.config, p.evidencia FROM previsoes p LEFT JOIN previsoes_detalhe d "
                                       "ON d.previsao_id = p.id WHERE d.previsao_id IS NULL ORDER BY p.id").fetchall():
        e = json.loads(ev)
        detalhar(con, pid, dados={"decidido_no_fechamento_de_utc": _utc(e["decidido_no_fechamento_de"]) if "decidido_no_fechamento_de" in e else None,
                                  "fonte": "Binance data-api (público)", "evidencia_original": e},
                 motivo=f"regra congelada {e.get('familia')} {e.get('parametro')} (configs.json)",
                 agentes=[], origem="derivado_do_registro_original")
        n += 1
    return n


def linhas(con, limite: int = 200) -> list[dict]:
    """Histórico completo das previsões, com resultado e custos quando já liquidadas."""
    preparar(con)
    keys = ("id", "registrado_utc", "ativo", "horizonte", "versao_estrategia", "dados_considerados", "previsao", "motivo",
            "agentes", "origem", "retorno_bruto", "custo", "liquidado_em_ms")
    out = []
    for r in con.execute("SELECT p.id, d.registrado_utc, d.ativo, d.horizonte, d.versao_estrategia, d.dados_considerados, d.previsao, "
                         "d.motivo, d.agentes, d.origem, r.retorno_bruto, r.custo, r.registrado_em_ms FROM previsoes p "
                         "JOIN previsoes_detalhe d ON d.previsao_id = p.id LEFT JOIN resultados r ON r.previsao_id = p.id "
                         "ORDER BY p.id DESC LIMIT ?", (limite,)):
        d = dict(zip(keys, r))
        for k in ("dados_considerados", "previsao", "agentes"):
            d[k] = json.loads(d[k])
        pos = d["previsao"]["posicao_alvo"]
        d["resultado_observado"] = (None if d["retorno_bruto"] is None else
                                    {"retorno_do_ativo_pct": d["retorno_bruto"] * 100, "custo_pct": d["custo"] * 100,
                                     "liquido_da_posicao_pct": (pos * d["retorno_bruto"] - d["custo"]) * 100,
                                     "liquidado_utc": _utc(d["liquidado_em_ms"])})
        d["estado"] = "liquidada" if d["retorno_bruto"] is not None else "aguardando_fim_do_periodo"
        for k in ("retorno_bruto", "custo", "liquidado_em_ms"):
            d.pop(k)
        out.append(d)
    return out


CUSTO_LADO_REF = 0.0015   # taxa 0,10% + deslizamento 0,05% por lado (cenário normal, sem impacto)
AMOSTRA_MIN = 30          # previsões liquidadas por configuração antes de qualquer leitura além de "inconclusivo"


SORTEIOS_ALEATORIOS = 1000


def aleatorio_custos_equivalentes(posicoes: list[float], retornos: list[float], semente: str, regra_pct: float) -> dict:
    """Referência aleatória justa: as MESMAS posições da regra embaralhadas entre os mesmos períodos (mesma exposição),
    pagando CUSTO_LADO_REF a cada mudança de posição. Semente fixa por configuração: o resultado é reproduzível."""
    import random
    rng = random.Random(semente)
    finais = []
    for _ in range(SORTEIOS_ALEATORIOS):
        pos = posicoes[:]
        rng.shuffle(pos)
        acc, anterior = 1.0, 0.0
        for p, g in zip(pos, retornos):
            acc *= 1 + p * g - abs(p - anterior) * CUSTO_LADO_REF
            anterior = p
        acc *= 1 - abs(anterior) * CUSTO_LADO_REF          # sai da posição no fim, como a regra encerraria
        finais.append((acc - 1) * 100)
    finais.sort()
    q = lambda f: finais[min(len(finais) - 1, int(f * len(finais)))]
    return {"sorteios": SORTEIOS_ALEATORIOS, "regra_acima_de_pct_dos_sorteios": 100 * sum(f < regra_pct for f in finais) / len(finais),
            "media_pct": sum(finais) / len(finais), "p5_pct": q(0.05), "p50_pct": q(0.5), "p95_pct": q(0.95),
            "metodo": "posições da regra embaralhadas (mesma exposição), custo de 0,15% por lado a cada mudança, semente = configuração"}


def relatorios(con, agora_ms: int) -> dict:
    row = con.execute("SELECT inicio_ms FROM inicio").fetchone()
    if not row:
        return {"estado": "nao_iniciado"}
    inicio = row[0]
    out = {"inicio_utc": _utc(inicio), "gerado_utc": _utc(agora_ms),
           "aviso": "período não transcorrido não é resultado; resultados de poucas previsões não têm significância", "horizontes": {}}
    for nome, dias in HORIZONTES.items():
        fim = inicio + dias * DIA_MS
        if agora_ms < fim:
            out["horizontes"][nome] = {"estado": "nao_transcorrido", "termina_utc": _utc(fim),
                                       "faltam_horas": math.ceil((fim - agora_ms) / 3_600_000)}
            continue
        por = {}
        pend = con.execute("SELECT COUNT(*) FROM previsoes p LEFT JOIN resultados r ON r.previsao_id = p.id "
                           "WHERE r.previsao_id IS NULL AND p.alvo_inicio_ms >= ? AND p.alvo_fim_ms <= ?", (inicio, fim)).fetchone()[0]
        for config, pos, g, c in con.execute(
                "SELECT p.config, p.posicao, r.retorno_bruto, r.custo FROM previsoes p JOIN resultados r ON r.previsao_id = p.id "
                "WHERE p.alvo_inicio_ms >= ? AND p.alvo_fim_ms <= ? ORDER BY p.alvo_inicio_ms", (inicio, fim)):
            d = por.setdefault(config, {"previsoes": 0, "acumulado": 1.0, "ativo": 1.0, "custos_pct": 0.0, "acertos_direcao": 0, "_pos": [], "_ret": [],
                                        "_pico": 1.0, "_dd": 0.0, "_pico_bh": 1.0, "_dd_bh": 0.0, "_exposto": 0})
            d["previsoes"] += 1
            d["_pos"].append(pos); d["_ret"].append(g)
            d["acumulado"] *= 1 + pos * g - c
            d["ativo"] *= 1 + g
            d["custos_pct"] += c * 100
            d["acertos_direcao"] += (pos > 0) == (g > 0)
            d["_exposto"] += pos > 0
            d["_pico"] = max(d["_pico"], d["acumulado"]); d["_dd"] = max(d["_dd"], 1 - d["acumulado"] / d["_pico"])
            d["_pico_bh"] = max(d["_pico_bh"], d["ativo"]); d["_dd_bh"] = max(d["_dd_bh"], 1 - d["ativo"] / d["_pico_bh"])
        for cfg_nome, d in por.items():
            n = d["previsoes"]
            d["retorno_liquido_pct"] = (d.pop("acumulado") - 1) * 100
            alea = aleatorio_custos_equivalentes(d.pop("_pos"), d.pop("_ret"), cfg_nome, d["retorno_liquido_pct"])
            ativo = d.pop("ativo")
            d["comprar_e_manter_mesmo_periodo_pct"] = (ativo - 1) * 100  # bruto (mantido por compatibilidade)
            # Comparação justa (Fase 06.4): comprar e manter também paga entrada e saída.
            d["comparacao"] = {
                "caixa_pct": 0.0,
                "comprar_e_manter_liquido_pct": (ativo * (1 - CUSTO_LADO_REF) ** 2 - 1) * 100,
                "regra_liquido_pct": d["retorno_liquido_pct"],
                "exposicao_pct": 100 * (e := d.pop("_exposto") / n),
                # Mesma exposição média da regra: fração e no ativo (com entrada e saída) e o resto em caixa.
                "comprar_e_manter_exposicao_equivalente_pct": e * (ativo * (1 - CUSTO_LADO_REF) ** 2 - 1) * 100,
                "drawdown_max_regra_pct": 100 * d.pop("_dd"), "drawdown_max_comprar_e_manter_pct": 100 * d.pop("_dd_bh"),
                "aleatorio_custos_equivalentes": alea,
                "custos": "regra: taxa 0,10% + deslizamento 0,05% por lado + impacto (cenário normal), por mudança de posição; "
                          "comprar e manter: 0,15% na entrada e 0,15% na saída (sem impacto). Spread não é medido à parte: "
                          "o deslizamento de 0,05% por lado o representa (sem histórico de livro de ofertas).",
            }
            d.pop("_pico"); d.pop("_pico_bh")
            d["amostra"] = {"suficiente_para_conclusao": n >= AMOSTRA_MIN,
                            "minimo": AMOSTRA_MIN, "leitura": "inconclusivo" if n < AMOSTRA_MIN else "avaliar com teste estatístico pré-registrado"}
        out["horizontes"][nome] = {"estado": "concluido" if pend == 0 else "concluido_com_pendencias",
                                   "previsoes_sem_resultado": pend, "por_configuracao": por}
    return out
