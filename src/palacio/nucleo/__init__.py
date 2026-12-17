"""Fase 24-J — arquitetura EXPERIMENTAL simplificada: seis módulos no lugar de 24 agentes.

    1. mercado       inteligência de mercado e qualidade dos dados
    2. oportunidade  identificação de oportunidades (alta do TREND sem objeção calculada)
    3. risco         bloqueios, parecer da IA (só veto) e motor de risco independente
    4. carteira      tamanho, não acumular, não vender a descoberto
    5. execucao      corretora existente + reconciliação a cada ciclo e após cada ordem
    6. auditoria     registro encadeado e supervisão

A IA é auxiliar: recebe a oportunidade já filtrada e só pode vetar uma entrada. É chamada no máximo duas vezes por
alta do TREND. Não está ligada à produção: nada aqui é usado pelo worker oficial.
"""
from __future__ import annotations

import time
from typing import Callable

from palacio.nucleo import auditoria, carteira, execucao, mercado, oportunidade, risco
from palacio.schemas import Action


class Nucleo:
    def __init__(self, broker, store, parecer_ia: Callable[[dict], dict] | None = None):
        self.broker, self.store, self.parecer_ia = broker, store, parecer_ia

    def run(self, ctx) -> dict:
        inicio = time.perf_counter()
        self.broker.mark(ctx.quotes, ctx.now) if set(ctx.portfolio.positions) <= set(ctx.quotes) else None
        m = mercado.avaliar(ctx)                                                  # 1
        o = oportunidade.identificar(self.store, ctx, m)                          # 2
        acao, motivo, nota_ia, chamou_ia = o.acao, o.motivo, None, False
        divergencia = execucao.reconciliar(self.broker, self.store)              # 5: confere o livro ANTES de decidir
        travas = risco.bloqueios(m, execucao.parado(self.broker))                 # 3a
        if acao is Action.BUY and travas:
            acao, motivo = Action.WAIT, "WAIT: " + "; ".join(travas)
        if acao is Action.BUY and self.parecer_ia and o.nova:                     # 3b (só veto)
            chamou_ia = True
            try:
                parecer = self.parecer_ia({"symbol": ctx.symbol, "motivo": motivo, "consultivo": m.consultivo})
            except Exception as exc:  # noqa: BLE001 — IA indisponível não muda a regra
                parecer, nota_ia = None, f"IA auxiliar indisponível ({type(exc).__name__}); regra seguida"
            acao, nota = risco.aplicar_parecer_ia(acao, parecer)
            nota_ia = nota or nota_ia
            if acao is Action.WAIT and nota:
                motivo = nota
        decisao = carteira.decidir(ctx, acao, motivo, o.episodio, self.broker.max_position_fraction)   # 4
        aprovada, razoes, fill = execucao.executar(self.broker, decisao, ctx)                          # 5 (+3c)
        divergencia = divergencia or (execucao.reconciliar(self.broker, self.store) if fill else None)
        registro = {"symbol": ctx.symbol, "at": ctx.now.isoformat(), "vela": ctx.candles[-1].open_time,
                    "mercado": {"sinal": str(m.sinal), "objecoes": list(m.objecoes),
                                "problemas_dados": list(m.problemas_dados), "consultivo": m.consultivo},
                    "oportunidade": {"acao": str(o.acao), "episodio": o.episodio, "nova": o.nova,
                                     "favoravel": o.favoravel},
                    "travas": list(travas), "ia": {"chamada": chamou_ia, "nota": nota_ia},
                    "decision": decisao.model_dump(mode="json"), "risk_approved": aprovada,
                    "risk_reasons": list(razoes), "fill": fill.model_dump(mode="json") if fill else None,
                    "reconciliacao": divergencia, "duracao_ms": round((time.perf_counter() - inicio) * 1000, 2)}
        auditoria.registrar(self.store, registro)                                 # 6
        return registro


__all__ = ["Nucleo"]
