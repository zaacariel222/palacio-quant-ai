"""Organização dos 24 agentes em 8 níveis. É um MAPA de responsabilidades; não concede nenhuma permissão nova."""
from __future__ import annotations

from dataclasses import dataclass

from palacio.agents.registry import AI_AGENTS

DONO = "PROPRIETARIO"
NIVEIS = {1: "Diretoria executiva", 2: "Conselho de supervisão", 3: "Inteligência e pesquisa", 4: "Análise especializada",
          5: "Contestação independente", 6: "Auditoria", 7: "Controle de riscos", 8: "Execução exclusivamente simulada"}
# Quem responde ao proprietário direto não pode ser calado por superior: independência de contestação, auditoria e risco.
INDEPENDENTES = ("CHALLENGER", "AUDITOR", "GUARDIAN", "SENTINEL")


@dataclass(frozen=True)
class Papel:
    agente: str
    nivel: int
    superior: str
    responsabilidade: str
    dependencias: tuple[str, ...]   # entradas necessárias; sem elas, o agente se abstém
    especialidades: tuple[str, ...]

    @property
    def usa_ia(self) -> bool:
        return self.agente in AI_AGENTS

    @property
    def autoridade(self) -> str:
        return {1: "decide a postura SIMULADA; não libera risco, gasto nem ordem real", 2: "aceita ou devolve análises",
                5: "objeta e exige resposta; não decide", 6: "registra não conformidade e pode invalidar conhecimento",
                7: "VETA; o veto não é revogável por nenhum nível", 8: "registra ordem simulada já aprovada pelo risco"}.get(self.nivel, "produz evidência; não decide")

    @property
    def limites(self) -> str:
        return "sem operação real, sem alterar prompt/risco/permissão, sem aprovar a própria correção" + ("; chamada de IA só com orçamento reservado" if self.usa_ia else "; só código")

    @property
    def comunicacao(self) -> str:
        return f"entrega evidência com fonte, instante e incerteza a {self.superior}" + ("; objeção vai também ao AUDITOR" if self.nivel in (5, 7) else "")

    @property
    def aprovacao(self) -> str:
        return "dependências presentes, contas conferidas, sem contradição aberta e sem veto" if self.nivel <= 2 else "dependências presentes e saída no formato exigido"

    @property
    def contestacao(self) -> str:
        return "conta divergente, conclusão que não segue das evidências, dado vencido ou fonte inexistente"

    @property
    def abstencao(self) -> str:
        return f"falta alguma entrada de: {', '.join(self.dependencias)}; ou dado vencido"


def _p(agente, nivel, superior, resp, deps, esp):
    return Papel(agente, nivel, superior, resp, tuple(deps.split()), tuple(esp.split()))


PAPEIS = {p.agente: p for p in (
    _p("MAGNUS", 1, DONO, "síntese e postura final simulada", "parecer_supervisor parecer_strategist objecoes veto_risco", "decisao"),
    _p("SUPERVISOR", 2, "MAGNUS", "qualidade e inconsistências dos relatórios", "relatorios", "qualidade coerencia"),
    _p("STRATEGIST", 2, "MAGNUS", "hipótese de estratégia a partir das evidências", "relatorios", "estrategia interpretacao"),
    _p("ATLAS", 3, "SUPERVISOR", "monitoramento de mercado e frescor dos dados", "market_data", "dados"),
    _p("ORACLE", 3, "SUPERVISOR", "notícias com fonte verificável", "noticias", "noticias informacao_falsa"),
    _p("PULSE", 3, "SUPERVISOR", "sentimento social", "dados_sociais", "sentimento informacao_falsa"),
    _p("LEVIATHAN", 3, "SUPERVISOR", "grandes investidores", "onchain", "onchain"),
    _p("MACRO", 3, "SUPERVISOR", "contexto macroeconômico", "macro_data", "macro"),
    _p("VISION", 4, "SUPERVISOR", "padrões gráficos", "market_data", "graficos calculo"),
    _p("TREND", 4, "SUPERVISOR", "tendência", "market_data", "tendencia calculo"),
    _p("VOLUME", 4, "SUPERVISOR", "volume", "market_data", "volume calculo"),
    _p("FLOW", 4, "SUPERVISOR", "fluxo de ordens", "order_book", "fluxo"),
    _p("LEVELS", 4, "SUPERVISOR", "suportes e resistências", "market_data", "niveis calculo"),
    _p("EINSTEIN", 4, "SUPERVISOR", "estatística", "market_data", "estatistica calculo"),
    _p("CHRONOS", 4, "SUPERVISOR", "backtesting", "historico", "backtest calculo"),
    _p("MULTIVERSE", 4, "SUPERVISOR", "cenários Monte Carlo", "historico", "cenarios"),
    _p("NEURAL", 4, "SUPERVISOR", "aprendizado de máquina", "historico", "modelos"),
    _p("CHALLENGER", 5, DONO, "contestar conclusões", "relatorios parecer_strategist", "contestacao"),
    _p("AUDITOR", 6, DONO, "fundamentação, rastreabilidade e aprendizado", "registros", "auditoria"),
    _p("GUARDIAN", 7, DONO, "limites de risco", "carteira limites", "risco"),
    _p("CAPITAL", 7, "GUARDIAN", "tamanho de posição", "carteira", "capital calculo"),
    _p("SHIELD", 7, "GUARDIAN", "proteção de posições", "carteira", "protecao"),
    _p("SENTINEL", 7, DONO, "saúde operacional e dados vencidos", "saude", "operacional recuperacao"),
    _p("EXECUTOR", 8, "GUARDIAN", "execução SIMULADA", "ordem_aprovada", "execucao"),
)}


def cadeia(agente: str) -> list[str]:
    out = []
    while agente != DONO:
        if agente in out:
            raise ValueError(f"ciclo na hierarquia: {out}")
        out.append(agente)
        agente = PAPEIS[agente].superior
    return out[1:] + [DONO]


def decisao_final(postura: str, vetos: dict[str, str]) -> dict:
    """Nenhum nível ignora um veto de mecanismo independente."""
    if vetos:
        return {"postura": "ABSTER", "motivo": "veto independente", "vetos": dict(vetos), "solicitada": postura, "simulada": True}
    return {"postura": postura, "motivo": "sem veto", "vetos": {}, "solicitada": postura, "simulada": True}


def markdown() -> str:
    linhas = []
    for n, nome in NIVEIS.items():
        linhas.append(f"\n## Nível {n} — {nome}\n")
        for p in (x for x in PAPEIS.values() if x.nivel == n):
            linhas.append(f"### {p.agente} ({'IA' if p.usa_ia else 'código'})\n"
                          f"- Responsabilidade: {p.responsabilidade}\n- Autoridade: {p.autoridade}\n- Limites: {p.limites}\n"
                          f"- Dependências: {', '.join(p.dependencias)}\n- Superior: {p.superior}\n- Comunicação: {p.comunicacao}\n"
                          f"- Aprovação: {p.aprovacao}\n- Contestação: {p.contestacao}\n- Abstenção: {p.abstencao}\n")
    return "\n".join(linhas)
