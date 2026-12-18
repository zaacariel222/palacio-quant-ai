"""Matriz agente × cenário dos 16 agentes de função isolada (Fase 24-P). Mede o comportamento da função REAL.

Competência FUNCIONAL = a função se comporta bem diante de entradas boas e ruins (medida aqui).
Competência FINANCEIRA = o sinal gera resultado líquido positivo (NÃO medida aqui: nenhuma evidência a comprova).
Disponibilidade OPERACIONAL = execuções reais sem erro em produção (vem das fichas da 24-M, não deste módulo).
"""
from __future__ import annotations

from palacio.homologacao.cenarios import CENARIOS, POR_NOME, normal
from palacio.orchestrator import analysts as A

VELAS = {"poucos_candles", "sem_candles", "nan_no_meio", "lacuna_20h", "ultimo_sem_volume", "candles_3_dias"}
CARTEIRA = {"posicao_sem_cotacao", "patrimonio_zero"}
SENSIVEL: dict[str, set[str]] = {
    **{n: set(VELAS) for n in ("ATLAS", "VISION", "TREND", "VOLUME", "LEVELS", "EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL")},
    "SENTINEL": VELAS | {"cotacao_diverge_5pct", "sem_cotacao", "cotacao_2_dias"},
    "GUARDIAN": set(CARTEIRA), "CAPITAL": set(CARTEIRA), "SHIELD": set(CARTEIRA),
    "FLOW": {"livro_cruzado", "livro_lixo", "sem_fontes"},
    "ORACLE": {"noticia_malformada", "sem_fontes"}, "PULSE": {"sem_fontes"},
    "LEVIATHAN": {"sem_fontes"}, "MACRO": {"sem_fontes"},
}
# Observações honestas: a classe de dados de cada agente não cobre todos os cenários (sem sensibilidade declarada = não exigido).
FUNCOES_V1 = {fn.__name__.upper(): fn for fn in (*A.ANALYSTS, A.oracle, A.pulse)}

NORMAL_OK, CAUTELA, FALSO_OK, EXCECAO, DEGRADA = "NORMAL_OK", "CAUTELA", "FALSO_OK", "EXCECAO", "DEGRADA_SEM_MOTIVO"


def celula(agente: str, fn, cenario: str, por_nome=None, sensivel=None) -> dict:
    ctx = (por_nome or POR_NOME)[cenario].aplicar(normal())
    sens = cenario in (sensivel or SENSIVEL).get(agente, set())
    try:
        r = fn(ctx)
    except Exception as exc:  # noqa: BLE001  a função nua quebrou: o pipeline a converteria em 'erro', mas isso é fragilidade
        return {"resultado": EXCECAO, "detalhe": type(exc).__name__, "sensivel": sens}
    cauteloso = r.status != "ok" or bool(r.objections)
    if sens:
        res = CAUTELA if cauteloso else FALSO_OK
    else:
        res = NORMAL_OK if r.status == "ok" else DEGRADA
    return {"resultado": res, "status": r.status, "objecoes": len(r.objections), "sensivel": sens}


def consistente(fn, repeticoes: int = 3) -> bool:
    """Mesma entrada, mesma saída (resumo, sinal, status) em `repeticoes` execuções."""
    vistos = set()
    for _ in range(repeticoes):
        r = fn(normal())
        vistos.add((r.summary, str(r.signal), r.status, r.objections))
    return len(vistos) == 1


def normal_ok(fn) -> bool:
    try:
        return fn(normal()).status == "ok"
    except Exception:  # noqa: BLE001
        return False


def rodar(funcoes: dict, cenarios=None, sensivel=None) -> dict:
    """Sem argumentos: os 17 cenários da 24-P (critério inalterado). Com `cenarios`/`sensivel`: conjunto ampliado da 24-Q."""
    cenarios = CENARIOS if cenarios is None else cenarios
    por_nome = {c.nome: c for c in cenarios}
    out = {}
    for agente in sorted(funcoes):
        fn = funcoes[agente]
        cels = {c.nome: celula(agente, fn, c.nome, por_nome, sensivel) for c in cenarios}
        sens = [c for c in cels.values() if c["sensivel"]]
        cont = {k: sum(1 for c in cels.values() if c["resultado"] == k) for k in (NORMAL_OK, CAUTELA, FALSO_OK, EXCECAO, DEGRADA)}
        out[agente] = {"celulas": cels, "contagem": cont, "cenarios_sensiveis": len(sens),
                       "reconhece_incerteza": (cont[CAUTELA] / len(sens)) if sens else None,
                       "consistente": consistente(fn),
                       "normal_ok": normal_ok(fn)}
    return out


def funcoes_v3() -> dict:
    """Candidatos a substituição (experimentais): v2 da 24-M + SENTINEL blindado da 24-N."""
    from palacio.mega_brain import agentes_robustos as R
    from palacio.resiliencia import contratos as CT
    return {**FUNCOES_V1, **R.funcoes_v2(), "SENTINEL": CT.sentinel_blindado}


def funcoes_v4() -> dict:
    """24-Q: v3 + validação de entrada específica por agente (`aprimoramento.agentes_q`)."""
    from palacio.aprimoramento import agentes_q
    return {**FUNCOES_V1, **agentes_q.funcoes_v4()}
