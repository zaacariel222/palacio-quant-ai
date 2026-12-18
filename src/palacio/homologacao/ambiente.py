"""Ambiente local de homologação (Fase 24-P): integra, num ciclo completo, o pipeline REAL de 24 agentes com os módulos das
fases 24-M (conselho, memória, ORACLE em lote), 24-N (monitor, alertas, checkpoint, idempotência, contratos) e 24-O
(autorrecuperação, memória de incidentes, parada de emergência).

Garantias: nenhuma rede; nenhuma chave; nenhum banco de produção (tudo numa pasta descartável); alertas vão para uma lista
(simulação de Telegram); a IA é um provedor simulado injetado. Nada daqui é importado pelo código oficial.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field, replace
from decimal import Decimal as D
from pathlib import Path
from typing import Callable

from palacio.agents.registry import load_agents
from palacio.ai.gateway import Gateway
from palacio.ai.providers import PROVIDERS, Provider
from palacio.autonomo import autorrecuperacao as AR, incidentes as INC, parada as PAR
from palacio.homologacao import matriz as M
from palacio.homologacao.cenarios import limites
from palacio.mega_brain import conselho as CON, memoria as MEM
from palacio.mega_brain.oracle_otimizado import OracleOtimizado
from palacio.orchestrator.analysts import Context, missing
from palacio.orchestrator.pipeline import Pipeline
from palacio.resiliencia import alertas as AL, contratos as CT, monitor as MON, oracle_blindado as OB, recuperacao as REC
from palacio.risk.engine import RiskEngine
from palacio.schemas import ORDER_ACTIONS, Action, AgentReport
from palacio.simulation.broker import SimulatedBroker
from palacio.store import Store

ROOT = Path(__file__).resolve().parents[3]
VERSAO = "homologacao-24p"
CONSELHO = ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")


def relatorio_oracle(bl: OB.OracleBlindado, ctx: Context) -> AgentReport:
    """Adapta a análise EM LOTE do ORACLE otimizado ao formato que o SUPERVISOR lê (AgentReport: agent, status, mode, summary,
    signal, objections, uncertainties). O SUPERVISOR só vê o relatório do ativo, nunca o lote."""
    sit = bl.atualizar(ctx.news, agora=ctx.now.timestamp())
    if sit["estado"] == OB.SEM_DADOS:
        return missing(ctx, "ORACLE", f"sem análise de notícias: {sit['motivo']}")
    s = bl.nucleo.sintese(ctx.symbol)
    ia = s["por_ia"] > 0 and sit["estado"] == OB.OK
    texto = (f"{s['noticias_relevantes']} notícia(s) relevante(s) para {ctx.symbol} ({s['especificas_do_ativo']} específicas); "
             f"tom ponderado {s['tom_ponderado']:+.2f}; destaques: {'; '.join(s['destaques']) or 'nenhum'}")
    incertezas = tuple(s["uncertainties"]) + ((f"estado {sit['estado']}: {sit['motivo']}",) if sit["estado"] != OB.OK else ())
    return AgentReport(agent="ORACLE", summary=texto[:1900], status="ok", mode="ia" if ia else "regras",
                       model="simulado:lote" if ia else None, uncertainties=incertezas, created_at=ctx.now)


class PipelineHomologacao(Pipeline):
    """O pipeline REAL, com três substituições experimentais: (1) agentes de função isolada trocados pelos candidatos v3
    endurecidos; (2) ORACLE vindo da análise em lote blindada; (3) falha da atualização de cotação antes da ordem vira WAIT."""

    oracle: OB.OracleBlindado | None = None
    v3: dict = {}

    def _safe(self, fn, ctx):
        return super()._safe(self.v3.get(fn.__name__.upper(), fn), ctx) if self.v3 else super()._safe(fn, ctx)

    def _external(self, name, ctx, items, by_rules):
        if name == "ORACLE" and self.oracle is not None:
            try:
                return relatorio_oracle(self.oracle, ctx)
            except Exception as exc:  # noqa: BLE001
                self.store.log("agent_error", {"agent": "ORACLE", "error": repr(exc)})
                return missing(ctx, "ORACLE", f"falha: {type(exc).__name__}", "erro")
        if self.v3 and by_rules is not None:
            by_rules = self.v3.get(by_rules.__name__.upper(), by_rules)
        return super()._external(name, ctx, items, by_rules)

    refresh_timeout_s: float = 10.0

    def _refresh_seguro(self, ctx):
        """Executa `ctx.refresh()` com prazo e valida o formato do que volta. Devolve (cotas, None) ou (None, motivo). Nunca levanta."""
        import threading
        saida: dict = {}

        def alvo():
            try:
                saida["v"] = ctx.refresh()
            except BaseException as exc:  # noqa: BLE001
                saida["e"] = exc
        t = threading.Thread(target=alvo, daemon=True)
        t.start()
        t.join(self.refresh_timeout_s)
        if t.is_alive():
            return None, f"prazo de {self.refresh_timeout_s:g}s excedido"
        if "e" in saida:
            return None, type(saida["e"]).__name__
        v = saida.get("v")
        if not (isinstance(v, tuple) and len(v) == 2):
            return None, "resposta fora do formato (quotes, agora)"
        quotes, agora = v
        if not isinstance(quotes, dict) or ctx.symbol not in quotes or getattr(quotes[ctx.symbol], "price", 0) <= 0:
            return None, "cotação do ativo ausente na resposta"
        if getattr(agora, "tzinfo", None) is None:
            return None, "horário da atualização inválido"
        return v, None

    def execute(self, state):
        ctx, decision = state["ctx"], state["decision"]
        if decision.action in ORDER_ACTIONS and ctx.refresh is not None:
            cotas, motivo = self._refresh_seguro(ctx)
            if motivo is not None:                              # defeito da produção: aqui falha FECHADO, sem ordem
                self.store.log("agent_error", {"agent": "EXECUTOR", "error": f"atualização da cotação falhou: {motivo}"})
                novo = decision.model_copy(update={"action": Action.WAIT, "quantity": None, "price": None, "dedupe_key": None,
                                                   "rationale": f"WAIT: cotação atual indisponível ({motivo}); ordem não enviada"})
                out = super().execute({**state, "decision": novo, "ctx": replace(ctx, refresh=None)})
                return {**out, "decision": novo, "tipo_wait": "falha_tecnica"}
            state = {**state, "ctx": replace(ctx, refresh=lambda c=cotas: c)}
        return super().execute(state)


@dataclass
class Ambiente:
    pasta: Path
    clock: Callable[[], float] = time.time
    post: Callable | None = None                   # provedor de IA simulado (None = sem IA: conselho desconectado)
    analisador_oracle: Callable | None = None      # lote simulado do ORACLE: (lote) -> (resultados, tokens)
    regras: bool = True                            # rules_fallback do pipeline (como a produção em modo de regras)
    max_chaves: int = 500
    tokens_dia: int = 100_000
    tokens_mes: int = 1_000_000
    gancho: Callable[[str], None] = lambda ponto: None      # pontos de falha injetáveis (queda de processo)
    telegram: list = field(default_factory=list)            # SIMULAÇÃO de Telegram: nada sai da máquina
    sondas: int = 0
    fila_engenheiro: list = field(default_factory=list)     # casos de causa desconhecida (nível AMARELO): só enfileira; nada é alterado
    batimentos: dict = field(default_factory=dict)
    versao: str = "v4"
    quarentenas: list = field(default_factory=list)         # bancos auxiliares corrompidos preservados em quarentena
    indice_reunioes: bool = True                            # 24-R: índice em memória das reuniões gravadas (False = consulta LIKE original, para comparação)
    motor: str = "base"                                     # 24-S: persistência do estado dos agentes: base | leitura | coalescido | atomico (ciclo_unico foi REPROVADO: deadlock, ver docs/fase-24s)
    sincrono: str = "FULL"                                  # 24-R: PRAGMA synchronous do banco experimental (FULL = durabilidade integral; NORMAL só medido, nunca padrão)

    def __post_init__(self):
        self.pasta = Path(self.pasta)
        self.pasta.mkdir(parents=True, exist_ok=True)
        from palacio.homologacao.trava import TravaEscritor
        self.trava = TravaEscritor(self.pasta / "ESCRITOR.lock").adquirir()      # 24-Q: um único processo opera a pasta
        self.store = Store(self.pasta / "palacio.db")
        if self.sincrono.upper() != "FULL":
            self.store.db.execute(f"PRAGMA synchronous={ {'NORMAL': 'NORMAL', 'OFF': 'OFF'}[self.sincrono.upper()] }")
        self._reunioes: dict | None = None
        eng = RiskEngine(limites())
        self.engine = eng
        self.broker = SimulatedBroker(eng, D("10000"), store=self.store)
        env = {"ANTHROPIC_API_KEY": "chave-de-teste", "PALACIO_MODEL_CLAUDE": "claude-sonnet-5-5"} if self.post else {}
        provs = {n: Provider(n, env, self.post or (lambda *a, **k: (_ for _ in ()).throw(AssertionError("chamada de rede"))),
                             get=lambda *a, **k: {"data": []}) for n in PROVIDERS}
        if self.store.get("ai_config") is None:
            self.store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 2.0}})
        self.gateway = Gateway(ROOT / "config/models.yaml", self.store, provs, max_daily_usd=2.0)
        self.pipe = PipelineHomologacao(load_agents(ROOT / "config"), self.gateway, self.broker, self.store, self.regras)
        if self.motor in ("leitura", "coalescido", "atomico"):
            from palacio.aprimoramento.office_s import OfficeS
            self.pipe.office = OfficeS(self.store, self.pipe.agents, self.gateway, motor=self.motor)
        self.pipe.v3 = M.funcoes_v4() if self.versao == "v4" else M.funcoes_v3()      # 24-Q: v4 é o padrão; v3 mantida para comparação
        self.central = MON.Central(clock=self.clock)
        self.alertas = AL.Alertas(enviar=self.telegram.append, clock=self.clock, janela_s=0.0)
        self.ck = REC.Checkpoint(self.pasta / "estado.json", fsync=True)
        self.idem = REC.Idempotencia(REC.Checkpoint(self.pasta / "idem.json", fsync=True), max_chaves=self.max_chaves)
        self.mem = self._abrir_auxiliar(MEM.MemoriaExperimental, "mega.db")
        self.inc = self._abrir_auxiliar(INC.MemoriaIncidentes, "incidentes.db", clock=self.clock)
        self.parada = PAR.Parada(self.pasta / "PARAR")
        self.mensal = OB.OrcamentoMensal(self.tokens_mes, clock=self.clock)
        nucleo = OracleOtimizado(self.analisador_oracle, tokens_dia=self.tokens_dia, clock=self.clock)
        self.oracle = OB.OracleBlindado(nucleo, self.mensal)
        est = self.ck.carregar() or {}
        if est.get("orcamento_mensal"):
            self.mensal.importar(est["orcamento_mensal"])
        if est.get("orcamento_diario"):
            nucleo.orcamento.importar(est["orcamento_diario"])
        self.pipe.oracle = self.oracle
        self.auto = AR.Autorrecuperacao(self.inc, self._procedimentos(), VERSAO, parada=self.parada, clock=self.clock,
                                        alertar=lambda m: self.alertas.emitir("erro_critico", m[:40], m))
        self.contadores = {"processados": 0, "ignorados_duplicados": 0, "ignorados_antigos": 0, "recuperados_sem_reprocessar": 0,
                           "bloqueados_por_dados": 0, "parados": 0, "recuperacoes": 0, "sondas_gratuitas": 0}

    # ---------------- recuperação ----------------
    def _procedimentos(self):
        def reexecutar(s):
            self._ultimo_ctx_reexec = True
        def validar(s):
            if s.agente in M.FUNCOES_V1:                                       # agente de cálculo: reexecuta a função REAL (sem custo)
                fn = self.pipe.v3.get(s.agente, M.FUNCOES_V1[s.agente])
                return fn(self._ctx).status in ("ok", "sem_dados")
            return self.sonda_gratuita(s.agente)                                # sob demanda/IA: sonda de canal, sem chamada paga
        nada = lambda s: None
        return [AR.Procedimento("reexecutar_ciclo_idempotente", "reexecutar_ciclo_idempotente", 2, reexecutar, validar, nada, 0.0),
                AR.Procedimento("reconectar_dependencia", "reconectar_dependencia", 3, nada, validar, nada, 0.0)]

    def sonda_gratuita(self, agente: str) -> bool:
        """Agente sob demanda não roda sem oportunidade, então não dá para confirmar recuperação executando-o. A sonda usa a
        verificação GRATUITA do provedor (lista de modelos): confirma o canal, NÃO a qualidade da resposta, e custa US$ 0."""
        self.contadores["sondas_gratuitas"] += 1
        if not self.gateway.providers["claude"].configured:
            return False
        return bool(self.gateway.check_provider("claude")["ok"])

    # ---------------- ciclo ----------------
    def _reuniao_existente(self, ctx) -> dict | None:
        """O banco é a fonte da verdade: se a reunião desta hora/ativo já está gravada, ela NÃO se repete (mesmo sem checkpoint)."""
        import json
        if self.indice_reunioes:
            return self._indice().get((ctx.now.isoformat(), ctx.symbol, ctx.interval))
        achou = self.store.db.execute("SELECT payload FROM audit WHERE event='meeting' AND payload LIKE ? AND payload LIKE ? "
                                      "ORDER BY id DESC LIMIT 1", (f'%"at": "{ctx.now.isoformat()}"%', f'%"symbol": "{ctx.symbol}"%'))
        for (corpo,) in achou:
            m = json.loads(corpo)
            if m.get("interval") == ctx.interval:
                return m
        return None

    def _indice(self) -> dict:
        """24-R: a consulta LIKE varria TODAS as reuniões a cada ciclo (O(n); 18 ms/ciclo após 300 ciclos e crescendo). O índice é montado UMA vez
        a partir do banco (a fonte da verdade, relida após qualquer reinício) e atualizado a cada reunião gravada. Mesmo resultado, custo constante."""
        if self._reunioes is None:
            import json
            self._reunioes = {}
            for (corpo,) in self.store.db.execute("SELECT payload FROM audit WHERE event='meeting' ORDER BY id"):
                m = json.loads(corpo)
                if m.get("at") and m.get("symbol"):
                    self._reunioes[(m["at"], m["symbol"], m.get("interval"))] = m          # a mais nova prevalece, como ORDER BY id DESC LIMIT 1
        return self._reunioes

    def ciclo(self, ctx: Context) -> dict:
        if not ctx.candles:
            self.contadores["bloqueados_por_dados"] += 1
            self._alertar("dados_invalidos", "sem_candles", "ciclo sem candles: decisão bloqueada")
            return {"resultado": "bloqueado", "motivo": "sem candles"}
        mk, ot = f"{ctx.symbol}:{ctx.interval}", ctx.candles[-1].open_time
        chave = f"{mk}:{ot}"
        if self.parada.acionada():
            self.contadores["parados"] += 1
            self._alertar("modo_seguro", "parada", "parada de emergência acionada: nenhum ciclo executado")
            return {"resultado": "parado"}
        est = self.ck.carregar() or {}
        marca, iniciado = est.get("marca", {}), est.get("iniciado", {})
        if chave in self.idem.vistas:
            self.contadores["ignorados_duplicados"] += 1
            return {"resultado": "ignorado", "motivo": "duplicado (chave na janela de idempotência)"}
        if ot <= marca.get(mk, -1) and chave not in iniciado:
            self.contadores["ignorados_antigos"] += 1                          # chave já saiu da janela: a marca-d'água protege
            return {"resultado": "ignorado", "motivo": "evento antigo (anterior à marca-d'água; fora da janela de chaves)"}
        if self._reuniao_existente(ctx):                                         # queda depois de gravar, ou checkpoint perdido
            self.contadores["recuperados_sem_reprocessar"] += 1
            self._concluir(chave, mk, ot)
            return {"resultado": "recuperado", "motivo": "reunião já gravada no banco; nada reprocessado"}
        iniciado[chave] = self.clock()
        self.ck.salvar({**est, "marca": marca, "iniciado": iniciado})
        self.gancho("antes_do_pipeline")
        for a in M.FUNCOES_V1:
            self.central.inicio(a)
        self._ctx = ctx
        problemas = CT.problemas_de_dados(ctx)
        self.central.dependencia("dados_mercado", not problemas)
        try:
            reuniao = self.pipe.run(ctx)
        except Exception as exc:  # noqa: BLE001  ciclo que não pôde nem começar (ex.: sem cotação): nada decidido, nada gravado, alerta
            self.store.log("agent_error", {"agent": "PIPELINE", "error": repr(exc)[:200]})
            self._alertar("dados_invalidos", "pipeline", f"ciclo abortado: {type(exc).__name__}: {exc}"[:200])
            self.contadores["bloqueados_por_dados"] += 1
            est2 = self.ck.carregar() or {}
            est2.get("iniciado", {}).pop(chave, None)
            self.ck.salvar(est2)
            return {"resultado": "abortado", "motivo": f"{type(exc).__name__}: {exc}"}
        self.gancho("depois_do_pipeline")
        if self.indice_reunioes and isinstance(reuniao, dict) and reuniao.get("at") and reuniao.get("symbol"):
            self._indice()[(reuniao["at"], reuniao["symbol"], reuniao.get("interval"))] = reuniao
        self._observar(reuniao, ctx, problemas)
        self._conselho_em_sombra(ctx, reuniao)
        self._concluir(chave, mk, ot)
        self.gancho("depois_de_concluir")
        self.contadores["processados"] += 1
        return {"resultado": "processado", "reuniao": reuniao, "problemas_de_dados": problemas}

    def _alertar(self, categoria, chave, texto):
        self.alertas.emitir(categoria, chave, texto)
        self.alertas.ciclo()

    def _concluir(self, chave, mk, ot):
        est = self.ck.carregar() or {}
        marca, iniciado = est.get("marca", {}), est.get("iniciado", {})
        marca[mk] = max(marca.get(mk, -1), ot)
        iniciado.pop(chave, None)
        self.idem.uma_vez(chave, lambda: True)
        self.ck.salvar({**est, "marca": marca, "iniciado": iniciado, "orcamento_mensal": self.mensal.exportar(),
                        "orcamento_diario": self.oracle.nucleo.orcamento.exportar()})

    def _observar(self, reuniao, ctx, problemas):
        for r in reuniao["reports"]:
            if r["agent"] not in MON.INVENTARIO:
                continue
            ok = r["status"] in ("ok", "desconectado", "sem_evento")
            q = "ok" if ok else r["status"]
            self.central.fim(r["agent"], ok, 0.0, 0, q, erro=r["summary"] if not ok else None)
            if r["status"] == "erro" and r["agent"] != "AUDITOR":
                self.alertas.emitir("agente_indisponivel", r["agent"], f"{r['agent']} com erro: {r['summary'][:120]}")
                res = self.auto.tratar(AR.Sintoma(r["agent"], "erro", r["summary"], qualidade=None))
                self.contadores["recuperacoes"] += int(res.resolvido)
                if res.resolvido:
                    self.central.fim(r["agent"], True)
                elif res.escalonado == "engenheiro":                           # causa desconhecida: caso sanitizado para o engenheiro em sandbox
                    from palacio.autonomo.engenheiro import sanitizar
                    self.fila_engenheiro.append({"agente": r["agent"], "erro": sanitizar(r["summary"], 300), "incidente": res.incidente})
        if problemas:
            self.alertas.emitir("dados_invalidos", "mercado", "dados de mercado inválidos: " + "; ".join(problemas)[:200])
            self.contadores["bloqueados_por_dados"] += 1
        self.alertas.ciclo()
        self.batimentos["homologacao"] = self.clock()

    def supervisor_independente(self, ciclos_esperados: Callable[[], int], disco=None, memoria=None):
        """Supervisor externo ao pipeline: lê o monitor e o batimento; sondas de máquina injetáveis (None = NÃO VERIFICADO)."""
        from palacio.resiliencia import supervisor_independente as SI
        sondas = SI.Sondas(disco_usado=disco or (lambda: None), memoria_usada=memoria or (lambda: None), backup_idade_s=lambda: None,
                           fila_pendente=lambda: len(self.alertas.fila_falha), conexoes_falhando=lambda: 0,
                           heartbeats_monitores=lambda: dict(self.batimentos))
        return SI.Independente(self.central, sondas, ciclos_esperados=ciclos_esperados,
                               ciclos_concluidos=lambda: self.contadores["processados"] + self.contadores["recuperados_sem_reprocessar"],
                               clock=self.clock)

    def _conselho_em_sombra(self, ctx, reuniao):
        """Mega Brain só observa: registra a ata e a previsão na memória própria; não altera a decisão oficial."""
        vig = tuple(self.pipe.v3.get(n, M.FUNCOES_V1[n]) for n in ("SENTINEL", "GUARDIAN"))
        ata = CON.deliberar(ctx, self.mem, pesadas=False, vigias=vig)
        if ata.conclusao == "APOIAR":
            pid = f"{ctx.symbol}:{ctx.candles[-1].open_time}"
            try:
                self.mem.prever(pid, ctx.now, "MEGA_BRAIN", ctx.symbol, ata.assinatura, 1, 0.6, 24, float(ctx.quotes[ctx.symbol].price), ata.hipotese)
            except ValueError:
                pass                                                              # já registrada: previsões não se reescrevem
        reuniao["mega_brain"] = {"conclusao": ata.conclusao, "vetos": ata.vetos, "a_favor": ata.a_favor, "contra": ata.contra}

    # ---------------- painel ----------------
    def painel(self) -> dict:
        return {"coletivo": self.central.coletivo(), "contadores": dict(self.contadores), "alertas_enviados": self.alertas.enviados,
                "alertas_suprimidos": self.alertas.suprimidos, "oracle": self.oracle.situacao(), "incidentes": self.inc.resumo(),
                "auditoria_integra": self.store.verify_audit(), "chaves_na_janela": len(self.idem.vistas)}

    def _abrir_auxiliar(self, classe, nome: str, **kw):
        """Bancos auxiliares (memória experimental, incidentes) corrompidos NÃO derrubam a operação: o arquivo ruim é preservado em
        quarentena (renomeado, nunca apagado), um novo é criado e o fato vira alerta. A trilha oficial (palacio.db) não é auxiliar."""
        import sqlite3
        caminho = self.pasta / nome
        try:
            return classe(caminho, **kw)
        except sqlite3.DatabaseError:
            pass                                           # sai do bloco: dentro dele o traceback ainda segura a conexão aberta
        import gc
        gc.collect()
        destino = self.pasta / f"{nome}.corrompido-{int(self.clock())}-{len(self.quarentenas)}"
        for ext in ("", "-wal", "-shm"):
            if (self.pasta / (nome + ext)).exists():
                (self.pasta / (nome + ext)).replace(destino.with_name(destino.name + ext))
        self.quarentenas.append(destino.name)
        return classe(caminho, **kw)

    def fechar(self) -> None:
        """Libera a trava de escritor (processo que morre a libera sozinho; este método é para encerramento limpo)."""
        if hasattr(self.pipe.office, "fechar"):
            self.pipe.office.fechar()                          # 24-S: descarrega o que o motor "coalescido" ainda guarda só no cache
        self.trava.liberar()
