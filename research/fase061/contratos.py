"""Fase 06.1 — contratos de API da Central de Aprendizado (somente leitura) e implementação de referência.

Os modelos pydantic definem o que o frontend poderá mostrar; `central()` monta a resposta a partir dos
arquivos da pesquisa (memória somente-acréscimo, resultados JSON, previsões prospectivas). Cada item traz
`fonte` (arquivo/tabela e chave) para ser rastreável. Nenhuma rota foi montada na aplicação: publicar as rotas
exige decisão do proprietário e revisão do frontend (que só pode chamar rotas existentes).

Rotas propostas (GET, autenticadas, papel ≥ visualizador):
  /api/pesquisa/central          → CentralAprendizado
  /api/pesquisa/agentes          → list[FichaAgente]
  /api/pesquisa/hipoteses        → list[Hipotese]
  /api/pesquisa/prospectivo      → RelatorioProspectivo
Exportar o esquema JSON: python research/fase061/contratos.py --esquema
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent


class Fonte(BaseModel):
    arquivo: str
    chave: str | None = None


class Hipotese(BaseModel):
    codigo: str
    texto: str
    criterio: str
    estado: Literal["em_avaliacao", "rejeitada", "nao_rejeitada", "inconclusiva"]
    motivo: str | None = None
    evidencia: str | None = None
    fonte: Fonte


class EstrategiaEmAvaliacao(BaseModel):
    configuracao: str
    situacao: Literal["observacao_prospectiva", "rejeitada_no_historico"]
    criterios_que_falharam: list[str] = []
    fonte: Fonte


class FichaAgente(BaseModel):
    agente: str
    especialidade: str
    estado: Literal["funcionando", "indisponivel", "sem_dados"]
    dados_utilizados: list[str]
    analises_registradas: int | None = None
    poder_preditivo: str | None = Field(None, description="resultado do teste com p de Holm; nunca uma nota arbitrária")
    contribuicao_incremental: str | None = None
    redundancia: list[str] = []
    latencia_mediana_ms: float | None = None
    erros_recorrentes: list[str] = []
    o_que_falta: str | None = None
    fonte: Fonte


class QualidadeEvidencia(BaseModel):
    nivel: Literal["confirmatoria", "exploratoria", "prospectiva_em_andamento", "insuficiente"]
    explicacao: str


class CentralAprendizado(BaseModel):
    pesquisando_agora: list[str]
    aprendizados: list[str]
    hipoteses_rejeitadas: list[Hipotese]
    estrategias_em_avaliacao: list[EstrategiaEmAvaliacao]
    porque_da_decisao_atual: str
    qualidade_das_evidencias: QualidadeEvidencia
    informacoes_faltando: list[str]
    gerado_de: list[Fonte]


def central(memory_db: Path = ROOT / "fase06" / "results" / "memoria_fase06.sqlite") -> CentralAprendizado:
    db = sqlite3.connect(f"file:{memory_db}?mode=ro", uri=True)
    hyps = {c: (t, k) for c, t, k in db.execute("SELECT codigo, texto, criterio FROM hipoteses")}
    rejected = []
    for code, verdict, why, ev in db.execute("SELECT codigo, veredito, motivo, evidencia FROM veredito_hipoteses"):
        t, k = hyps.get(code, ("?", "?"))
        rejected.append(Hipotese(codigo=code, texto=t, criterio=k, estado=verdict, motivo=why, evidencia=ev,
                                 fonte=Fonte(arquivo=str(memory_db.name), chave=f"veredito_hipoteses/{code}")))
    strategies = []
    for config, metrics in db.execute("SELECT e.config, r.metricas FROM experimentos e JOIN resultados r ON r.experimento_id = e.id LIMIT 500"):
        c, m = json.loads(config), json.loads(metrics)
        strategies.append(EstrategiaEmAvaliacao(configuracao=f"{c['familia']}/{c['tf']}/{c['ativo']}/{c['parametro']}",
                                                situacao="rejeitada_no_historico", criterios_que_falharam=[k for k, ok in m.items() if ok is False],
                                                fonte=Fonte(arquivo=str(memory_db.name), chave="experimentos")))
    f061 = json.loads((ROOT / "fase061" / "results" / "fase061.json").read_text("utf-8"))
    learned = [f"Fase 06.1: {k} {v}" for k, v in sorted(f061["vereditos"].items())]
    return CentralAprendizado(
        pesquisando_agora=["Teste prospectivo em simulação das configurações em configs.json (previsões gravadas antes do resultado)"],
        aprendizados=["Nenhuma das 145 configurações passou os critérios pré-registrados no holdout 2018–2021",
                      "Custos de operar em 1 h consumiram em média mais que o ganho bruto", *learned],
        hipoteses_rejeitadas=[h for h in rejected if h.estado == "rejeitada"],
        estrategias_em_avaliacao=strategies,
        porque_da_decisao_atual="Sem estratégia aprovada: o sistema permanece em pesquisa e simulação; nenhuma promoção.",
        qualidade_das_evidencias=QualidadeEvidencia(nivel="exploratoria", explicacao="Todo o histórico já foi consultado; só o teste prospectivo pode confirmar."),
        informacoes_faltando=["Notícias (ORACLE)", "Calendário macro (MACRO)", "Dados on-chain (LEVIATHAN)", "Sentimento (PULSE: índice testado e rejeitado)",
                              "Modelos preditivos validados (NEURAL)", "Livro de ofertas histórico (FLOW no histórico)"],
        gerado_de=[Fonte(arquivo=str(memory_db.name)), Fonte(arquivo="fase061/results/fase061.json")],
    )


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--esquema" in sys.argv:
        print(json.dumps({m.__name__: m.model_json_schema() for m in (CentralAprendizado, FichaAgente, Hipotese)}, ensure_ascii=False, indent=1))
    else:
        print(central().model_dump_json(indent=1)[:3000])
