"""Verificação individual dos 24 agentes (Fase 24-N): mesmas checagens para todos, resultado por agente e por verificação.
Resultados possíveis por verificação: OK | FALHOU | NAO_EXERCITADO (a função real não pode ser rodada isoladamente: dito às claras)."""
from __future__ import annotations

from palacio.mega_brain import agentes_robustos as R
from palacio.mega_brain import centro_treinamento as T
from palacio.resiliencia import contratos as CT, monitor as M
from palacio.schemas import AgentReport

OK, FALHOU, NAO = "OK", "FALHOU", "NAO_EXERCITADO"


class _Rel:
    t = 1_800_000_000.0

    def __call__(self):
        return self.t


def _ciclo_de_vida(agente: str) -> tuple[str, str]:
    rel = _Rel()
    c = M.Central(clock=rel)
    p = M.INVENTARIO[agente]
    inicial = c.estado(agente)
    if inicial != (M.IDLE if p.tipo == "oportunidade" else M.UNKNOWN):
        return FALHOU, f"estado inicial {inicial}"
    c.inicio(agente)
    if c.estado(agente) != M.RUNNING:
        return FALHOU, "não ficou RUNNING"
    c.fim(agente, True, 3.0)
    if c.estado(agente) not in (M.HEALTHY, M.IDLE):
        return FALHOU, f"após sucesso: {c.estado(agente)}"
    c.fim(agente, False, qualidade="erro", erro="x")
    if c.estado(agente) != M.DEGRADED:
        return FALHOU, f"após erro: {c.estado(agente)}"
    for d in p.dependencias:
        c.dependencia(d, False)
        if c.estado(agente) != M.BLOCKED:
            return FALHOU, f"dependência {d} fora e estado {c.estado(agente)}"
        c.dependencia(d, True)
    c.fim(agente, True, 3.0)
    if c.estado(agente) not in (M.HEALTHY, M.IDLE):
        return FALHOU, "não recuperou após novo sucesso"
    return OK, "ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação"


def _contrato_de_saida(agente: str) -> tuple[str, str]:
    ctx = T.contexto([100 + (i % 7) * 0.2 for i in range(220)])
    fn = R.funcoes_v2().get(agente) or T.FUNCOES.get(agente)
    if fn is None:
        # agente de IA / pipeline sem função isolada: valida o CONTRATO com relatório sintético (declarado)
        rel = AgentReport(agent=agente, summary="relatório sintético de contrato", uncertainties=("sintético",),
                          mode="ia" if M.INVENTARIO[agente].usa_ia else "calculo", model="teste:modelo" if M.INVENTARIO[agente].usa_ia else None,
                          created_at=ctx.now)
        p = CT.problemas_de_saida(rel, ctx.now)
        return (OK if not p else FALHOU), "contrato validado com relatório SINTÉTICO (a função real não roda isolada)" if not p else str(p)
    try:
        rel = fn(ctx)
    except Exception as exc:  # noqa: BLE001
        return FALHOU, f"exceção em dado limpo: {type(exc).__name__}"
    p = CT.problemas_de_saida(rel, ctx.now)
    return (OK if not p else FALHOU), "saída real em dado limpo cumpre o contrato" if not p else str(p)


def _cenarios_adversos(agente: str) -> tuple[str, str]:
    fn = R.funcoes_v2().get(agente)
    if fn is None:
        return NAO, "sem função isolada ou sem versão endurecida (v1 só em produção)"
    ruins = 0
    n = 0
    for cen in T.cenarios():
        if agente not in cen.usa:
            continue
        n += 1
        r = T.avaliar(agente, fn, cen)
        if r["resultado"] in ("excecao", "falha_silenciosa"):
            ruins += 1
    return (OK if ruins == 0 else FALHOU), f"{n} cenários adversos, {ruins} exceção/falha silenciosa na versão endurecida"


def _entrada(agente: str) -> tuple[str, str]:
    ctx = T.contexto([100 + (i % 7) * 0.2 for i in range(220)])
    try:
        problemas = CT.problemas_de_entrada(agente, ctx)
    except Exception as exc:  # noqa: BLE001
        return FALHOU, f"contrato de entrada levantou {type(exc).__name__}"
    return OK, f"contrato de entrada avaliável ({len(problemas)} pendência(s) no contexto limpo: {', '.join(problemas) or 'nenhuma'})"


def verificar_agente(agente: str) -> dict[str, tuple[str, str]]:
    return {"ciclo_de_vida": _ciclo_de_vida(agente), "contrato_de_saida": _contrato_de_saida(agente),
            "cenarios_adversos": _cenarios_adversos(agente), "contrato_de_entrada": _entrada(agente)}


def verificar_todos() -> dict[str, dict]:
    return {a: verificar_agente(a) for a in M.INVENTARIO}
