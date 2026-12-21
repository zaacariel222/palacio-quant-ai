"""Sonda OFFLINE do pipeline com provedor FALSO (nenhuma rede, nenhuma chave, nenhum custo): mede, em mercado de
fixture, (a) quantas chamadas de IA o pipeline faz com/sem evento, (b) acertos do cache de produção (ai_cache) com
entrada igual e com 1 candle a mais, (c) quanto do conteúdo enviado é COMPARTILHADO entre agentes de IA.
Fixture sintética: mede o MECANISMO, não a taxa de acerto em mercado real (NÃO VERIFICADA)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
for p in (RAIZ / "src", RAIZ / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def sondar() -> dict:
    from palacio.ai.gateway import Gateway
    from palacio.risk.engine import RiskEngine
    from palacio.risk.limits import load_limits
    from palacio.store import Store
    from test_fase09 import ENV, FLAT, UP, answer, build, ctx

    capturas, chamadas = [], []
    orig_ask = Gateway.ask

    def ask(self, agent, system, data):
        capturas.append((agent, data))
        return orig_ask(self, agent, system, data)

    Gateway.ask = ask
    try:
        engine = RiskEngine(load_limits(RAIZ / "config/risk_limits.yaml"))
        pipeline, broker, gateway = build(engine, Store(), lambda *a: chamadas.append(1) or answer("WAIT"), ENV,
                                          por_evento=True)
        pipeline.run(ctx(broker, FLAT))
        sem_evento = len(chamadas)
        pipeline.run(ctx(broker, UP))
        com_evento = len(chamadas) - sem_evento
        n0 = len(chamadas)
        pipeline.run(ctx(broker, UP))
        repetido_2a = len(chamadas) - n0     # a memória compartilhada muda após o 1º ciclo (fontes_desatualizadas)
        n0 = len(chamadas)
        pipeline.run(ctx(broker, UP))
        repetido = len(chamadas) - n0
        n1 = len(chamadas)
        pipeline.run(ctx(broker, UP + [UP[-1] + 0.1]))
        deslocado = len(chamadas) - n1
    finally:
        Gateway.ask = orig_ask
    ag_por_chamada = [a for a, _ in capturas]
    # conteúdo compartilhado: chaves de primeiro nível com valor idêntico em >= 2 agentes (1ª rodada com evento)
    ultima = {}
    for a, d in capturas[-12:]:
        ultima[a] = d
    todas = {a: d for a, d in capturas if a in ultima}
    por_chave = {}
    for a, d in todas.items():
        for k, v in (d or {}).items():
            por_chave.setdefault(k, {})[a] = json.dumps(v, ensure_ascii=False, default=str, sort_keys=True)
    tot = {a: sum(len(s) for s in (json.dumps(v, ensure_ascii=False, default=str) for v in d.values())) for a, d in todas.items()}
    comp = {a: 0 for a in todas}
    for k, m in por_chave.items():
        vals = list(m.values())
        for a, s in m.items():
            if vals.count(s) >= 2:
                comp[a] += len(s)
    return {
        "rotulo": "fixture sintética, provedor falso, 0 chamadas pagas; mede mecanismo, não mercado real",
        "chamadas_ia_sem_evento_FLAT": sem_evento, "chamadas_ia_com_evento_UP": com_evento,
        "cache_producao_2a_repeticao_chamadas_novas": repetido_2a,
        "cache_producao_3a_repeticao_entrada_igual_chamadas_novas": repetido,
        "cache_producao_um_candle_a_mais_chamadas_novas": deslocado,
        "agentes_que_chamaram_ia_com_evento": sorted(set(ag_por_chamada)),
        "bytes_json_enviados_por_agente": tot, "bytes_compartilhados_por_agente": comp,
        "fracao_compartilhada_pct": {a: round(100 * comp[a] / tot[a], 1) if tot[a] else None for a in tot},
        "chaves_comuns": sorted(k for k, m in por_chave.items() if len(set(m.values())) < len(m) or len(m) > 1 and len(set(m.values())) == 1),
    }


if __name__ == "__main__":
    print(json.dumps(sondar(), ensure_ascii=False, indent=1))
