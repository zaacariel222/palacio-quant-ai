"""Fase 24-M: reprodução OFFLINE do ORACLE com as manchetes reais da produção (sem IA, sem rede, sem custo).

    python replay_oracle.py fixture REUNIOES.json FIXTURE.json   # cria a fixture (só hashes dos títulos)
    python replay_oracle.py rodar FIXTURE.json SAIDA.json

A fixture guarda, por reunião, a hora, o ativo e o hash de cada título normalizado (os textos das notícias não vão
para o repositório). Data de publicação: a produção não guardou a de cada item; usa-se a PRIMEIRA vez em que o título
apareceu (conservador: a notícia fica "fresca" por 24 h a partir daí).

Modelo antigo (produção): uma chamada por ativo por hora, cache só com a lista idêntica (TTL 6 h), ≈ 3.951 tokens
medidos por chamada, cota de 100.000 tokens/dia por agente, verificação antes da chamada com estimativa de 4.500.
O modelo antigo é validado contra o observado (25 chamadas ok por dia completo, última ok por volta de 14–15 h UTC).
Modelo novo: OracleOtimizado com analisador falso que devolve análises completas e "gasta" a estimativa de tokens.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.mega_brain import triagem_local as T  # noqa: E402
from palacio.mega_brain.oracle_otimizado import (EstimativaTokens, OracleOtimizado,  # noqa: E402
                                                 TOKENS_POR_CHAMADA_ANTIGA)

COTA, ESTIMATIVA_RESERVA, TTL_CACHE_H = 100_000, 4_500, 6


def criar_fixture(reunioes: Path, saida: Path) -> None:
    dados = json.loads(reunioes.read_text(encoding="utf-8"))
    out = []
    for m in dados:
        titulos = (m.get("noticias") or {}).get("titulos") or []
        if not titulos:
            continue
        out.append({"at": m["at"][:19], "symbol": m["symbol"],
                    "itens": [hashlib.sha256(T.normalizar(t).encode()).hexdigest()[:16] for t in titulos],
                    "oracle_producao": {"status": m["oracle"]["status"], "mode": m["oracle"]["mode"]}})
    saida.write_text(json.dumps(out, indent=0), encoding="utf-8")
    print(len(out), "reuniões com manchetes")


def modelo_antigo(fix: list[dict]) -> dict:
    por_dia = defaultdict(lambda: {"ok": 0, "falhas": 0, "cache": 0, "tokens": 0, "ultima_ok": None})
    cache: dict[str, tuple[float, tuple]] = {}
    for m in fix:
        t = datetime.fromisoformat(m["at"])
        d = por_dia[t.date().isoformat()]
        chave = m["symbol"]
        lista = tuple(m["itens"])
        hit = cache.get(chave)
        if hit and hit[1] == lista and t.timestamp() - hit[0] <= TTL_CACHE_H * 3600:
            d["cache"] += 1
            continue
        if d["tokens"] + ESTIMATIVA_RESERVA > COTA:
            d["falhas"] += 1
            continue
        d["ok"] += 1
        d["tokens"] += TOKENS_POR_CHAMADA_ANTIGA
        d["ultima_ok"] = m["at"][11:16]
        cache[chave] = (t.timestamp(), lista)
    return dict(por_dia)


def modelo_novo(fix: list[dict], est: EstimativaTokens) -> dict:
    relogio = {"t": 0.0}
    primeira_vez: dict[str, str] = {}
    tokens_lote = []

    def analisar(lote):
        n = est.lote(len(lote))
        tokens_lote.append(n)
        return [{"id": i["_id"], "ativos": ["MERCADO"], "assuntos": ["outros"], "tom": 0, "relevancia": 0.5}
                for i in lote], n

    oracle = OracleOtimizado(analisar, tokens_dia=COTA, estimativa=est, clock=lambda: relogio["t"])
    por_dia = defaultdict(lambda: {"chamadas": 0, "tokens": 0, "reunioes": 0, "sinteses_com_regras": 0})
    hora_processada = None
    for m in fix:
        t = datetime.fromisoformat(m["at"] + "+00:00")
        relogio["t"] = t.timestamp()
        for h in m["itens"]:
            primeira_vez.setdefault(h, m["at"] + "+00:00")
        itens = [{"url": f"https://x/{h}", "title": h, "source": "fixture", "published_at": primeira_vez[h]}
                 for h in m["itens"]]
        d = por_dia[t.date().isoformat()]
        d["reunioes"] += 1
        hora = m["at"][:13]
        antes, tok = oracle.metricas["chamadas"], oracle.metricas["tokens"]
        if hora != hora_processada:          # BTC e ETH da mesma hora compartilham a mesma atualização
            r = oracle.atualizar(itens)
            hora_processada = hora
            if r.get("motivo"):
                d.setdefault("adiamentos", []).append(f'{m["at"][11:16]} {r["motivo"]} ({r["novos"]} novas)')
        d["chamadas"] += oracle.metricas["chamadas"] - antes
        d["tokens"] += oracle.metricas["tokens"] - tok
        s = oracle.sintese(m["symbol"])
        d["sinteses_com_regras"] += bool(s["por_regras"])
    return {"por_dia": por_dia, "tokens_total": oracle.metricas["tokens"], "estado": oracle.estado(),
            "tokens_por_lote": {"min": min(tokens_lote), "max": max(tokens_lote),
                                "media": round(sum(tokens_lote) / len(tokens_lote))}}


def rodar(fixture: Path, saida: Path) -> None:
    fix = json.loads(fixture.read_text(encoding="utf-8"))
    antigo = modelo_antigo(fix)
    observado = defaultdict(Counter)
    for m in fix:
        observado[m["at"][:10]][m["oracle_producao"]["status"] + ":" + m["oracle_producao"]["mode"]] += 1
    novos_por_hora = []
    vistos: set[str] = set()
    for m in fix:
        if m["symbol"] == fix[0]["symbol"] or True:
            novos = [h for h in m["itens"] if h not in vistos]
            vistos |= set(m["itens"])
            novos_por_hora.append(len(novos))
    cenarios = {}
    for nome, est in {"estimativa_padrao": EstimativaTokens(),
                      "pessimista_2x_por_item": EstimativaTokens(por_item_entrada=220, por_item_saida=90),
                      "pessimista_base_alta": EstimativaTokens(base_entrada=2600, por_item_entrada=220,
                                                               por_item_saida=90)}.items():
        cenarios[nome] = modelo_novo(fix, est)
    dias_completos = [d for d in antigo if d not in (fix[0]["at"][:10], fix[-1]["at"][:10])]
    tokens_antigo = sum(antigo[d]["tokens"] for d in antigo)
    resumo = {
        "reunioes": len(fix), "periodo": [fix[0]["at"], fix[-1]["at"]],
        "titulos_distintos": len(vistos),
        "manchetes_novas_por_reuniao_media": round(sum(novos_por_hora) / len(novos_por_hora), 2),
        "reunioes_sem_manchete_nova": sum(n == 0 for n in novos_por_hora),
        "antigo": {"por_dia": antigo, "tokens_total": tokens_antigo,
                   "falhas_total": sum(v["falhas"] for v in antigo.values())},
        "observado_producao_por_dia": {k: dict(v) for k, v in observado.items()},
        "novo": {k: {"chamadas": v["estado"]["metricas"]["chamadas"], "tokens_total": v["tokens_total"],
                     "adiadas_pelo_ritmo_do_orcamento": v["estado"]["metricas"]["adiadas_por_orcamento"],
                     "reunioes_sem_oracle": 0,
                     "por_dia": v["por_dia"],
                     "itens_por_regras": v["estado"]["metricas"]["itens_regras"],
                     "tokens_por_lote": v["tokens_por_lote"],
                     "economia_tokens_pct": round((1 - v["tokens_total"] / tokens_antigo) * 100, 1)}
                 for k, v in cenarios.items()},
        "dias_completos_usados_na_validacao": dias_completos,
    }
    saida.write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "fixture":
        criar_fixture(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        rodar(Path(sys.argv[2]), Path(sys.argv[3]))
