"""Motor do modo sombra: um ciclo por (ativo, candle fechado). Decide com os agentes v4 (sem IA paga), simula a execução no `Livro` próprio
(abertura do candle seguinte + taxa/spread/derrapagem), faz as mesmas negociações das estratégias de referência, registra TUDO e se auto-desliga
por critério objetivo. Nada aqui fala com corretora, carteiras oficiais, banco de produção ou rede externa."""
import hashlib
import json
import os
import time
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

from palacio.homologacao import cenarios as C
from palacio.homologacao.ambiente import Ambiente
from palacio.resiliencia.recuperacao import Checkpoint
from palacio.sombra.bloqueio import Bloqueio, ReguaViolada
from palacio.sombra.livro import CustosSombra, Livro, Referencia
from palacio.sombra.recursos import LimitesSombra, Monitor

RESERVA_MS = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp() * 1000)
H = 3_600_000
VERSAO_SOMBRA = "24-S.1"
REFERENCIAS = ("caixa", "comprar_manter", "sma100")


class ParadaAutomatica(Exception):
    pass


class DadosReservados(Exception):
    pass


def _hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


class Diario:
    """JSON Lines com encadeamento de hash: apagar ou editar uma linha quebra a cadeia (verificável)."""
    def __init__(self, caminho: Path):
        self.caminho = caminho
        self.prev = ""
        if caminho.exists():
            for linha in caminho.read_text(encoding="utf-8").splitlines():
                self.prev = json.loads(linha)["hash"]

    def escrever(self, registro: dict) -> None:
        corpo = json.dumps(registro, sort_keys=True, ensure_ascii=False, default=str)
        h = hashlib.sha256((self.prev + corpo).encode()).hexdigest()
        with self.caminho.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"reg": registro, "prev": self.prev, "hash": h}, ensure_ascii=False, default=str) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.prev = h

    @staticmethod
    def verificar(caminho: Path) -> bool:
        prev = ""
        if not caminho.exists():
            return True
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            d = json.loads(linha)
            corpo = json.dumps(d["reg"], sort_keys=True, ensure_ascii=False, default=str)
            if d["prev"] != prev or d["hash"] != hashlib.sha256((prev + corpo).encode()).hexdigest():
                return False
            prev = d["hash"]
        return True

    @staticmethod
    def ler(caminho: Path) -> list[dict]:
        return [json.loads(l)["reg"] for l in caminho.read_text(encoding="utf-8").splitlines()] if caminho.exists() else []


class MotorSombra:
    def __init__(self, pasta, simbolos=("BTCUSDT", "ETHUSDT"), capital: float = 500.0, custos: CustosSombra = CustosSombra(),
                 limites: LimitesSombra = LimitesSombra(), modo: str = "laboratorio", bloquear_rede: bool = True, gancho=lambda ponto: None):
        self.pasta = Path(pasta)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.simbolos, self.capital, self.custos, self.limites, self.modo, self.gancho = tuple(simbolos), float(capital), custos, limites, modo, gancho
        self.bloqueio = Bloqueio()
        self.bloqueio.exigir()                                        # credenciais/módulos proibidos: nem começa
        if bloquear_rede:
            self.bloqueio.ativar()
        self.params = {"versao": VERSAO_SOMBRA, "simbolos": self.simbolos, "capital": self.capital, "custos": asdict(custos), "limites": asdict(limites), "modo": modo}
        self.params_hash = _hash(self.params)
        self.ck = Checkpoint(self.pasta / "sombra_estado.json", fsync=True)
        self.decisoes = Diario(self.pasta / "decisoes.jsonl")
        self.equity = Diario(self.pasta / "patrimonio.jsonl")
        self.eventos = Diario(self.pasta / "eventos.jsonl")
        self.amostras = Diario(self.pasta / "recursos.jsonl")
        est = self.ck.carregar()
        if est and est["params_hash"] != self.params_hash:
            raise ReguaViolada("parâmetros congelados foram alterados desde o início da execução (hash diferente): recusado")
        self.estado = est or {"params_hash": self.params_hash, "ciclo": 0, "marca": {}, "fechamento": {}, "iniciado_em": None, "contadores": {"processados": 0, "ignorados": 0, "recusados_reserva": 0, "bloqueados_por_dados": 0, "erros": 0}}
        self._reconciliar_orfas()
        self.principal = Livro.importar(self.estado["livros"]["sombra"]) if est else Livro("sombra", capital, custos)
        self.refs = {t: (Referencia(t, capital, custos, self.simbolos)) for t in REFERENCIAS}
        if est:
            for t, r in self.refs.items():
                r.livro = Livro.importar(self.estado["livros"][t])
                r.comprou = self.estado["comprou"].get(t, False)
        self._agora_v = None
        self.amb = Ambiente(self.pasta / "ambiente", clock=lambda: self._agora().timestamp(), versao="v4")
        self.monitor = Monitor(self.pasta, limites)
        if not self.estado["iniciado_em"]:
            self.estado["iniciado_em"] = datetime.now(timezone.utc).isoformat()
            self.eventos.escrever({"evento": "inicio", "params_hash": self.params_hash, "params": self.params, "bloqueio": self.bloqueio.verificar()})
        else:
            self.eventos.escrever({"evento": "retomada", "ciclo": self.estado["ciclo"]})

    # ---------------------------------------------------------------- util
    def _agora(self) -> datetime:
        return self._agora_v or datetime.now(timezone.utc)

    def _reconciliar_orfas(self):
        """Queda entre gravar o diário e gravar o checkpoint: linhas de ciclos além do checkpoint viram 'órfãs' e o ciclo é refeito."""
        for nome in ("decisoes.jsonl", "patrimonio.jsonl"):
            p = self.pasta / nome
            if not p.exists():
                continue
            linhas = p.read_text(encoding="utf-8").splitlines()
            boas = [l for l in linhas if json.loads(l)["reg"].get("ciclo", 0) <= self.estado["ciclo"]]
            if len(boas) != len(linhas):
                with (self.pasta / "orfas.jsonl").open("a", encoding="utf-8") as f:
                    f.write("\n".join(l for l in linhas if l not in boas) + "\n")
                p.write_text("\n".join(boas) + ("\n" if boas else ""), encoding="utf-8")
        self.decisoes, self.equity = Diario(self.pasta / "decisoes.jsonl"), Diario(self.pasta / "patrimonio.jsonl")

    def parar(self, motivo: str) -> None:
        (self.pasta / "PARAR").write_text(motivo, encoding="utf-8")
        self.eventos.escrever({"evento": "parada_automatica", "motivo": motivo, "ciclo": self.estado["ciclo"]})
        raise ParadaAutomatica(motivo)

    def parada_acionada(self) -> bool:
        return (self.pasta / "PARAR").exists()

    # ---------------------------------------------------------------- ciclo
    def _contexto(self, simbolo, velas, agora):
        base = C.normal()
        self.estado.setdefault("ult_close", {})[simbolo] = velas[-1].close
        molde = base.quotes["BTCUSDT"]
        # cotação de CADA ativo conhecido (o pipeline exige cotação de toda posição aberta): o ativo do ciclo usa o fechamento atual,
        # os demais usam o último fechamento já processado (no máximo ~1 candle de defasagem na réplica; persistido para sobreviver a reinício)
        quotes = {s_: molde.model_copy(update={"symbol": s_, "price": molde.price.__class__(str(round(px, 8))), "observed_at": agora}) for s_, px in self.estado["ult_close"].items()}
        return replace(base, symbol=simbolo, candles=list(velas), quotes=quotes, now=agora, portfolio=self.amb.broker.portfolio)

    def ciclo(self, simbolo: str, velas: list, agora: datetime | None = None) -> dict:
        if self.parada_acionada():
            return {"resultado": "parado"}
        self.bloqueio.exigir()                                        # a cada ciclo: ambiente continua limpo?
        if _hash(self.params) != self.params_hash:
            self.parar("parâmetros congelados alterados em memória")
        ult = velas[-1]
        if self.modo == "laboratorio" and ult.open_time >= RESERVA_MS:
            self.estado["contadores"]["recusados_reserva"] += 1
            self.eventos.escrever({"evento": "recusa_reserva", "simbolo": simbolo, "candle_ms": ult.open_time})
            raise DadosReservados(f"candle {ult.open_time} pertence ao período reservado")
        if ult.open_time <= self.estado["marca"].get(simbolo, -1):
            self.estado["contadores"]["ignorados"] += 1
            return {"resultado": "ignorado", "motivo": "candle já processado"}
        t0 = time.monotonic()
        self._agora_v = agora or datetime.fromtimestamp(ult.open_time / 1000 + 3600 + 60, tz=timezone.utc)
        n = self.estado["ciclo"] + 1
        # 1) ordens pendentes (decididas no fechamento anterior) executam na ABERTURA deste candle
        fills = {}
        for livro in (self.principal, *(r.livro for r in self.refs.values())):
            fills[livro.nome] = livro.executar_pendentes({simbolo: ult.open}, ult.open_time)
        self.estado["fechamento"][simbolo] = ult.close
        self.gancho("depois_de_executar_pendentes")
        # 2) decisão dos agentes v4
        erro, res, reuniao, acao, ordem = False, {}, None, "WAIT", None
        try:
            res = self.amb.ciclo(self._contexto(simbolo, velas, self._agora_v))
            reuniao = res.get("reuniao")
        except Exception as exc:  # noqa: BLE001
            erro = True
            self.estado["contadores"]["erros"] += 1
            res = {"resultado": "erro", "motivo": f"{type(exc).__name__}: {exc}"[:200]}
        if res.get("resultado") == "processado" and reuniao:
            acao = reuniao["decision"]["action"]
            fill = reuniao.get("fill")
            if fill and acao in ("BUY", "SELL", "CLOSE"):                 # só espelha o que o motor de risco independente APROVOU e executou
                esc = self.capital / 10000.0
                preco = float(fill.get("price") or ult.close)
                qtd = float(fill.get("quantity") or 0) * esc
                lado = "BUY" if str(fill.get("side", acao)).upper().startswith("B") else "SELL"
                if qtd > 0:
                    self.principal.pedir(simbolo, lado, qtd, reuniao["decision"].get("rationale", "")[:120], n)
                    ordem = {"lado": lado, "quantidade_sombra": qtd, "preco_ref": preco}
            self.estado["contadores"]["processados"] += 1
        elif res.get("resultado") in ("bloqueado", "abortado"):
            self.estado["contadores"]["bloqueados_por_dados"] += 1
        # 3) referências decidem com a mesma informação
        fechos = [c.close for c in velas]
        for r in self.refs.values():
            r.decidir(simbolo, fechos, n)
        # 4) registro integral
        agentes = [{"agente": r.get("agent"), "status": r.get("status"), "sinal": str(r.get("signal")), "modo": r.get("mode"), "objecoes": len(r.get("objections", []))}
                   for r in (reuniao or {}).get("reports", [])]
        self.decisoes.escrever({"ciclo": n, "simbolo": simbolo, "candle_ms": ult.open_time, "resultado": res.get("resultado"), "motivo": res.get("motivo"), "acao": acao,
                                "racional": ((reuniao or {}).get("decision") or {}).get("rationale", "")[:300], "risco_aprovou": (reuniao or {}).get("risk_approved"),
                                "tipo_wait": (reuniao or {}).get("tipo_wait"), "ordem_sombra": ordem, "agentes": agentes,
                                "problemas_de_dados": res.get("problemas_de_dados", []), "preenchimentos": {k: [{"status": f["status"], "preco": f.get("preco"), "quantidade": f.get("quantidade"), "custo": f.get("custo_total")} for f in v] for k, v in fills.items() if v},
                                "params_hash": self.params_hash})
        fech = self.estado["fechamento"]
        self.equity.escrever({"ciclo": n, "simbolo": simbolo, "candle_ms": ult.open_time, "patrimonio": {self.principal.nome: self.principal.patrimonio(fech), **{t: r.livro.patrimonio(fech) for t, r in self.refs.items()}},
                              "custos_pagos": {self.principal.nome: self.principal.custos_pagos, **{t: r.livro.custos_pagos for t, r in self.refs.items()}}})
        self.gancho("depois_do_diario")
        # 5) checkpoint atômico
        self.estado["ciclo"] = n
        self.estado["marca"][simbolo] = ult.open_time
        self.estado["livros"] = {"sombra": self.principal.exportar(), **{t: r.livro.exportar() for t, r in self.refs.items()}}
        self.estado["comprou"] = {t: r.comprou for t, r in self.refs.items()}
        self.ck.salvar(self.estado)
        # 6) recursos e parada automática
        dur = time.monotonic() - t0
        am = self.monitor.amostrar()
        self.amostras.escrever({"ciclo": n, "duracao_s": round(dur, 3), **am})
        atraso = max(0.0, (self._agora() - datetime.fromtimestamp(ult.open_time / 1000 + 3600, tz=timezone.utc)).total_seconds() / 3600) if self.modo == "operacao" else 0.0
        motivo = self.monitor.avaliar(am, dur, erro, atraso)
        if motivo:
            self.parar(motivo)
        return {"resultado": res.get("resultado"), "acao": acao, "ciclo": n, "duracao_s": dur}

    def fechar(self):
        try:
            self.amb.fechar()
        finally:
            self.bloqueio.desativar()
