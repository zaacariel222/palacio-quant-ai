"""ORACLE otimizado (Fase 24-M, experimental; NÃO ligado à produção).

Causa medida da falha diária (produção, 16 e 17/12/2026):
- cada reunião horária chama o ORACLE duas vezes (BTC e ETH) com as MESMAS 12 manchetes, ≈ 3.970 tokens cada;
- o cache só acerta quando a lista inteira não mudou (a chave inclui o ativo e as 12 manchetes): 5 acertos em 2 dias;
- a cota de 100.000 tokens/dia do ORACLE acaba depois de ≈ 25 chamadas, por volta de 14–15 h UTC; o resto do dia
  fica sem ORACLE (32 falhas em 92 reuniões).

Correção (tudo aqui, sem tocar no gateway oficial):
1. identificação de cada notícia (URL ou título normalizado) e deduplicação semântica (triagem_local);
2. análise POR NOTÍCIA, feita uma vez e compartilhada entre BTC e ETH; só notícias novas vão para a IA;
3. cada análise vale enquanto a notícia estiver dentro da janela (padrão 24 h) e no máximo `validade_h` horas;
   notícia vencida sai da síntese, nunca é reaproveitada;
4. síntese POR ATIVO calculada sem IA a partir das análises por notícia (preserva o que é específico de cada ativo);
5. orçamento por agente distribuído ao longo do dia (não gasta à tarde o que é da noite) e monitor de tokens;
6. disjuntor para indisponibilidade da API (espera crescente) e triagem por regras no lugar, marcada como tal;
7. sem notícia nova, sem chamada.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from palacio.mega_brain import triagem_local as T

# Medido na produção (ai_calls_detalhe, 16–17/12): 3.669 tokens de entrada e 282 de saída por chamada com 12 manchetes.
TOKENS_POR_CHAMADA_ANTIGA = 3_951


@dataclass
class EstimativaTokens:
    """Custo estimado de uma análise em lote. Valores conservadores; o real vem da resposta da API."""
    base_entrada: int = 1_300        # instruções + formato (o prompt antigo do ORACLE tem ≈ 1.100–1.400 tokens)
    por_item_entrada: int = 110      # título + fonte + data, sem a memória de texto livre
    base_saida: int = 60
    por_item_saida: int = 45

    def lote(self, n: int) -> int:
        return self.base_entrada + self.base_saida + n * (self.por_item_entrada + self.por_item_saida)


class OrcamentoDistribuido:
    """Cota diária liberada ao longo do dia: até a hora h (UTC) pode-se gastar cota × (h + 1 + folga) / 24.

    Assim nenhuma tarde consome a cota da noite. `registrar` usa o valor REAL informado pela API."""

    def __init__(self, tokens_dia: int, folga_horas: float = 2.0, clock: Callable[[], float] = time.time):
        self.tokens_dia, self.folga, self._clock = tokens_dia, folga_horas, clock
        self._dia, self.usados = None, 0
        self.recusas = 0

    def _virar_dia(self):
        dia = datetime.fromtimestamp(self._clock(), timezone.utc).date()
        if dia != self._dia:
            self._dia, self.usados = dia, 0

    def liberado(self) -> int:
        self._virar_dia()
        agora = datetime.fromtimestamp(self._clock(), timezone.utc)
        horas = agora.hour + agora.minute / 60 + 1 + self.folga
        return int(self.tokens_dia * min(1.0, horas / 24))

    def pode(self, estimativa: int) -> bool:
        self._virar_dia()            # antes de ler `usados`: na virada do dia o gasto de ontem não conta
        ok = self.usados + estimativa <= min(self.liberado(), self.tokens_dia)
        self.recusas += not ok
        return ok

    def registrar(self, tokens: int) -> None:
        self._virar_dia()
        self.usados += max(0, int(tokens))

    def exportar(self) -> dict:
        """Estado persistível: depois de um reinício, o gasto do dia não volta a zero."""
        self._virar_dia()
        return {"dia": self._dia.isoformat(), "usados": self.usados, "recusas": self.recusas}

    def importar(self, estado: dict) -> None:
        self._virar_dia()
        if estado.get("dia") == self._dia.isoformat():      # estado de outro dia é ignorado
            self.usados, self.recusas = int(estado["usados"]), int(estado.get("recusas", 0))

    def estado(self) -> dict:
        self._virar_dia()
        agora = datetime.fromtimestamp(self._clock(), timezone.utc)
        decorrido = (agora.hour * 60 + agora.minute + 1) / 1440
        return {"cota_dia": self.tokens_dia, "usados": self.usados, "restantes": self.tokens_dia - self.usados,
                "liberado_ate_agora": self.liberado(), "projecao_fim_do_dia": int(self.usados / decorrido),
                "recusas_por_ritmo": self.recusas}


class Disjuntor:
    """Depois de `limite` falhas seguidas, fica aberto (sem chamar) por base × 2^(n-1) s, até `teto` s."""

    def __init__(self, limite: int = 2, base_s: float = 300, teto_s: float = 6 * 3600,
                 clock: Callable[[], float] = time.time):
        self.limite, self.base, self.teto, self._clock = limite, base_s, teto_s, clock
        self.falhas, self.aberto_ate, self.ultimo_erro = 0, 0.0, None

    def fechado(self) -> bool:
        return self._clock() >= self.aberto_ate

    def sucesso(self) -> None:
        self.falhas, self.aberto_ate, self.ultimo_erro = 0, 0.0, None

    def falha(self, erro: str) -> None:
        self.falhas += 1
        self.ultimo_erro = erro[:200]
        if self.falhas >= self.limite:
            self.aberto_ate = self._clock() + min(self.teto, self.base * 2 ** (self.falhas - self.limite))


@dataclass
class Analise:
    id: str
    titulo: str
    publicado_em: str
    ativos: list[str]
    assuntos: list[str]
    tom: int
    relevancia: float
    metodo: str                  # "ia" ou "regras"
    analisada_em: float
    fontes: list[str] = field(default_factory=list)


class OracleOtimizado:
    """`analisar_lote(itens) -> (lista de análises por item, tokens_reais)`; a IA de verdade fica fora, injetada."""

    def __init__(self, analisar_lote: Callable[[list[dict]], tuple[list[dict], int]] | None,
                 tokens_dia: int = 100_000, max_idade_h: float = 24, validade_h: float = 12, max_itens_lote: int = 12,
                 estimativa: EstimativaTokens | None = None, clock: Callable[[], float] = time.time):
        self.analisar_lote, self._clock = analisar_lote, clock
        self.max_idade_h, self.validade_h, self.max_itens = max_idade_h, validade_h, max_itens_lote
        self.estimativa = estimativa or EstimativaTokens()
        self.orcamento = OrcamentoDistribuido(tokens_dia, clock=clock)
        self.disjuntor = Disjuntor(clock=clock)
        self.analises: dict[str, Analise] = {}
        self._trava = threading.RLock()
        self.metricas = {"chamadas": 0, "tokens": 0, "itens_ia": 0, "itens_regras": 0, "reaproveitadas": 0,
                         "sem_novidade": 0, "falhas_api": 0, "adiadas_por_orcamento": 0, "vencidas_descartadas": 0}

    # ---- janela e validade ----
    def _frescos(self, itens: list[dict]) -> list[dict]:
        agora = self._clock()
        saida = []
        for i in itens:
            try:
                t = datetime.fromisoformat(i["published_at"]).timestamp()
            except (KeyError, ValueError):
                continue
            if agora - self.max_idade_h * 3600 <= t <= agora + 900:      # futuro além de 15 min = data inválida
                saida.append(i)
        return saida

    def _valida(self, a: Analise) -> bool:
        agora = self._clock()
        publicada = datetime.fromisoformat(a.publicado_em).timestamp()
        return agora - a.analisada_em <= self.validade_h * 3600 and agora - publicada <= self.max_idade_h * 3600

    def _limpar(self) -> None:
        vencidas = [k for k, a in self.analises.items() if not self._valida(a)]
        for k in vencidas:
            del self.analises[k]
        self.metricas["vencidas_descartadas"] += len(vencidas)

    # ---- análise ----
    def _guardar(self, item: dict, r: dict, metodo: str) -> None:
        self.analises[item["_id"]] = Analise(
            id=item["_id"], titulo=item.get("title", ""), publicado_em=item["published_at"],
            ativos=list(r.get("ativos") or []), assuntos=list(r.get("assuntos") or ["outros"]),
            tom=int(r.get("tom", 0)), relevancia=float(r.get("relevancia", 0)), metodo=metodo,
            analisada_em=self._clock(), fontes=list(item.get("fontes") or []))

    def atualizar(self, itens: list[dict]) -> dict:
        """Processa a lista de manchetes da hora (a mesma para todos os ativos). No máximo UMA chamada de IA.
        Serializado: duas threads com as mesmas manchetes não geram duas chamadas."""
        with self._trava:
            return self._atualizar(itens)

    def _atualizar(self, itens: list[dict]) -> dict:
        self._limpar()
        unicos = T.deduplicar(self._frescos(itens))
        novos = [i for i in unicos if i["_id"] not in self.analises]
        self.metricas["reaproveitadas"] += len(unicos) - len(novos)
        if not novos:
            self.metricas["sem_novidade"] += 1
            return {"chamou_ia": False, "novos": 0, "motivo": "sem notícia nova"}
        lote = novos[:self.max_itens]
        motivo, chamou = None, False
        if self.analisar_lote is None:
            motivo = "IA não configurada"
        elif not self.disjuntor.fechado():
            motivo = f"API indisponível; nova tentativa depois ({self.disjuntor.ultimo_erro})"
        elif not self.orcamento.pode(self.estimativa.lote(len(lote))):
            motivo = "cota do período ainda não liberada (orçamento distribuído)"
            self.metricas["adiadas_por_orcamento"] += 1
        else:
            chamou = True
            try:
                resultados, tokens = self.analisar_lote(lote)
            except Exception as exc:  # noqa: BLE001 — falha da IA nunca derruba a reunião
                self.disjuntor.falha(f"{type(exc).__name__}: {exc}")
                self.metricas["falhas_api"] += 1
                motivo = "falha da API"
                resultados, tokens = None, 0
            self.metricas["chamadas"] += 1
            self.orcamento.registrar(tokens)
            self.metricas["tokens"] += tokens
            if resultados is not None:
                por_id = {r.get("id"): r for r in resultados if isinstance(r, dict)}
                if all(i["_id"] in por_id for i in lote):
                    self.disjuntor.sucesso()
                    for i in lote:
                        self._guardar(i, por_id[i["_id"]], "ia")
                    self.metricas["itens_ia"] += len(lote)
                else:   # resposta incompleta nunca é aceita pela metade
                    self.disjuntor.falha("resposta incompleta")
                    motivo = "resposta incompleta da IA"
        # Notícia sem análise de IA: triagem por regras, só para esta hora (não fica guardada como se fosse IA).
        sem_ia = [i for i in unicos if i["_id"] not in self.analises]
        self._regras_da_hora = {i["_id"]: (i, T.classificar(i)) for i in sem_ia}
        self.metricas["itens_regras"] += len(sem_ia)
        return {"chamou_ia": chamou, "novos": len(novos), "analisados_ia": len(lote) if chamou and not motivo else 0,
                "por_regras": len(sem_ia), "motivo": motivo}

    def sintese(self, symbol: str) -> dict:
        """Relatório do ORACLE para UM ativo, sem chamada de IA: só notícias válidas que afetam o ativo ou o mercado."""
        self._limpar()
        linhas = [(a.titulo, a.ativos, a.tom, a.relevancia, a.metodo, a.publicado_em, a.analisada_em)
                  for a in self.analises.values()]
        for i, r in getattr(self, "_regras_da_hora", {}).values():
            linhas.append((i.get("title", ""), r["ativos"], r["tom"], r["relevancia"], "regras", i["published_at"],
                           self._clock()))
        relevantes = [l for l in linhas if symbol in l[1] or "MERCADO" in l[1]]
        peso = sum(l[3] for l in relevantes)
        tom = sum(l[2] * l[3] for l in relevantes) / peso if peso else 0.0
        especificas = sum(symbol in l[1] for l in relevantes)
        idade_max_analise_h = max(((self._clock() - l[6]) / 3600 for l in relevantes), default=0.0)
        return {"agent": "ORACLE", "symbol": symbol, "noticias_relevantes": len(relevantes),
                "especificas_do_ativo": especificas, "tom_ponderado": round(tom, 3),
                "por_ia": sum(l[4] == "ia" for l in relevantes), "por_regras": sum(l[4] == "regras" for l in relevantes),
                "idade_max_da_analise_h": round(idade_max_analise_h, 2),
                "destaques": [l[0] for l in sorted(relevantes, key=lambda l: -l[3])[:3]],
                "uncertainties": (["parte das notícias classificada por regras (sem IA)"]
                                  if any(l[4] == "regras" for l in relevantes) else [])}

    def estado(self) -> dict:
        return {"orcamento": self.orcamento.estado(), "disjuntor": {"falhas_seguidas": self.disjuntor.falhas,
                "aberto": not self.disjuntor.fechado(), "ultimo_erro": self.disjuntor.ultimo_erro},
                "analises_validas": len(self.analises), "metricas": dict(self.metricas)}


SISTEMA_LOTE = ("Você é ORACLE, analista de notícias. Para CADA item recebido, devolva um objeto com: id (igual ao "
                "recebido), ativos (lista entre BTCUSDT, ETHUSDT, MERCADO), assuntos, tom (-1, 0 ou 1) e relevancia "
                "(0 a 1). Use só o título e a fonte; não invente fatos. Responda apenas JSON: {\"itens\": [...]}.")


def analisador_por_gateway(gateway, agente: str = "ORACLE"):
    """Adaptador para o gateway oficial (UMA chamada por lote). Não é usado em lugar nenhum desta fase: integrar
    exige autorização, porque gasta orçamento real."""
    import json

    def analisar(lote: list[dict]) -> tuple[list[dict], int]:
        itens = [{"id": i["_id"], "titulo": i.get("title", ""), "fonte": i.get("source"),
                  "publicado_em": i.get("published_at")} for i in lote]
        antes = gateway.usage()["by_agent"].get(agente, {}).get("tokens", 0)
        texto, _modelo = gateway.chat(agente, SISTEMA_LOTE, {"itens": itens}, "Classifique os itens.")
        depois = gateway.usage()["by_agent"].get(agente, {}).get("tokens", 0)
        dados = json.loads(texto[texto.find("{"):texto.rfind("}") + 1])
        return list(dados.get("itens") or []), int(depois - antes)   # tokens reais registrados pelo gateway
    return analisar
