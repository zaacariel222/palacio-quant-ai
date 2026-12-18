"""Protocolo independente para pesquisas futuras de rentabilidade (Fase 24-P): pré-registro verificável por máquina e guarda dos dados
reservados. Não roda pesquisa nenhuma, não otimiza nada, não altera estratégia oficial: só impede os erros que já custaram caro
(escolher o resultado depois, olhar o futuro, testar sem limite, esquecer custos)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

RESERVA_INICIO = datetime(2026, 12, 16, tzinfo=timezone.utc)      # início do teste oficial de 30 dias: dados daqui em diante são RESERVADOS
CUSTO_MINIMO_POR_LADO_PCT = 0.15                                    # taxa 0,10 % + derrapagem 0,05 % (corretor simulado); estresse 0,20 %
MAX_VARIANTES = 12                                                  # orçamento fixo de variantes testadas: não existe otimização ilimitada
MIN_OPERACOES = 100                                                 # abaixo disso não há conclusão estatística sobre rentabilidade
BASELINES_OBRIGATORIAS = ("caixa", "comprar_e_manter", "sma100")
CORRECOES = ("holm", "bonferroni")


class ReservaViolada(Exception):
    pass


class PreregistroInvalido(Exception):
    pass


@dataclass(frozen=True)
class Preregistro:
    id: str
    hipotese: str                         # afirmação falsificável, escrita ANTES de ver resultados
    dados_ate: datetime                   # último instante de dados que a pesquisa pode ler
    metrica_primaria: str                 # uma só, definida antes (ex.: retorno líquido composto vs caixa)
    criterio_aprovacao: str
    criterio_reprovacao: str
    baselines: tuple[str, ...] = BASELINES_OBRIGATORIAS
    custo_por_lado_pct: float = CUSTO_MINIMO_POR_LADO_PCT
    custo_estresse_por_lado_pct: float = 0.20
    variantes: int = 1
    correcao_multiplos_testes: str = "holm"
    alpha: float = 0.05
    min_operacoes: int = MIN_OPERACOES
    revisor_independente: str = ""        # quem reexecuta: nunca quem escreveu
    autor: str = ""
    publica_resultado_negativo: bool = True
    limitacoes: tuple[str, ...] = field(default_factory=tuple)


def validar(p: Preregistro) -> list[str]:
    erros = []
    if not p.hipotese.strip() or not p.criterio_aprovacao.strip() or not p.criterio_reprovacao.strip():
        erros.append("hipótese e critérios de aprovação/reprovação são obrigatórios e anteriores ao resultado")
    if p.dados_ate.tzinfo is None or p.dados_ate >= RESERVA_INICIO:
        erros.append(f"dados_ate deve ser anterior à reserva ({RESERVA_INICIO.date()}) e ter fuso")
    if not p.metrica_primaria.strip() or "," in p.metrica_primaria:
        erros.append("exatamente UMA métrica primária")
    faltam = [b for b in BASELINES_OBRIGATORIAS if b not in p.baselines]
    if faltam:
        erros.append(f"baselines obrigatórias ausentes: {', '.join(faltam)}")
    if p.custo_por_lado_pct < CUSTO_MINIMO_POR_LADO_PCT or p.custo_estresse_por_lado_pct <= p.custo_por_lado_pct:
        erros.append("custos: no mínimo 0,15 % por lado e um cenário de estresse maior")
    if not 1 <= p.variantes <= MAX_VARIANTES:
        erros.append(f"variantes entre 1 e {MAX_VARIANTES} (sem otimização ilimitada)")
    if p.correcao_multiplos_testes not in CORRECOES:
        erros.append("correção para múltiplos testes obrigatória (holm ou bonferroni)")
    if not 0 < p.alpha <= 0.05:
        erros.append("alpha entre 0 e 0,05")
    if p.min_operacoes < MIN_OPERACOES:
        erros.append(f"mínimo de {MIN_OPERACOES} operações para qualquer conclusão")
    if not p.revisor_independente or p.revisor_independente == p.autor:
        erros.append("revisor independente diferente do autor")
    if not p.publica_resultado_negativo:
        erros.append("resultado negativo precisa ser publicado")
    if not p.limitacoes:
        erros.append("limitações conhecidas devem ser listadas")
    return erros


def exigir(p: Preregistro) -> None:
    erros = validar(p)
    if erros:
        raise PreregistroInvalido("; ".join(erros))


class GuardaReserva:
    """Todo acesso a dados passa por aqui; qualquer leitura que alcance a reserva é recusada e registrada (a tentativa também é um dado)."""

    def __init__(self, prereg: Preregistro):
        exigir(prereg)
        self.prereg, self.tentativas_recusadas = prereg, []

    def ler(self, inicio: datetime, fim: datetime, leitor):
        limite = min(RESERVA_INICIO, self.prereg.dados_ate)
        if fim > limite:
            self.tentativas_recusadas.append((inicio.isoformat(), fim.isoformat()))
            raise ReservaViolada(f"leitura até {fim.isoformat()} ultrapassa o limite {limite.isoformat()}: dados reservados")
        return leitor(inicio, fim)
