"""E2E operacional (simulação): dados -> análise -> decisão -> motor de risco -> operação simulada -> controle da posição
-> encerramento -> contabilização -> painel. Ambiente isolado: pastas temporárias, SQLite descartável, corretora FALSA
(tests/fake_testnet.py, nenhuma rede), nenhuma chave real. Cada cenário devolve verificações nomeadas e evidência.

Não altera o motor de risco, nem congelados. A decisão de compra/venda é INJETADA (sintética): no modo regras a análise
real responde WAIT; o que se prova aqui é o encadeamento e as travas, não a qualidade do sinal."""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import sys
import tempfile
import time
from datetime import timedelta
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "src", ROOT / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from fake_testnet import FakeTestnet  # noqa: E402
from palacio import backup_contas  # noqa: E402
from palacio.exchange.cofre import Cofre, nova_chave  # noqa: E402
from palacio.exchange.contas_testnet import ContasTestnet  # noqa: E402
from palacio.risk.engine import RiskEngine  # noqa: E402
from palacio.risk.limits import load_limits  # noqa: E402
from palacio.schemas import Action, Decision, Evidence, Kind, Quote, utcnow  # noqa: E402
from palacio.simulation.broker import SimulatedBroker  # noqa: E402
from palacio.store import Store  # noqa: E402
from test_service_api import make  # noqa: E402

KA, SA = "A" * 64, "a1" * 32


class Prova:
    def __init__(self, nome: str, descricao: str, referencia: str = ""):
        self.nome, self.descricao, self.referencia = nome, descricao, referencia
        self.verificacoes: list[dict] = []
        self.evidencia: dict = {}

    def checar(self, descricao: str, condicao, valor=None) -> bool:
        self.verificacoes.append({"verificacao": descricao, "ok": bool(condicao), "valor": None if valor is None else str(valor)})
        return bool(condicao)

    @property
    def ok(self) -> bool:
        return bool(self.verificacoes) and all(v["ok"] for v in self.verificacoes)

    def saida(self) -> dict:
        return {"cenario": self.nome, "descricao": self.descricao, "resultado": "APROVADO" if self.ok else "REPROVADO",
                "teste_equivalente_na_suite": self.referencia, "verificacoes": self.verificacoes, "evidencia": self.evidencia}


def decisao(action=Action.BUY, qty="5", price="100", symbol="BTCUSDT", key=None, now=None, ttl=60):
    now = now or utcnow()
    ev = Evidence(statement="cotação", source="e2e", observed_at=now, kind=Kind.FACT)
    return Decision(action=action, symbol=symbol, quantity=D(qty), price=D(price), rationale="decisão sintética do E2E",
                    evidence=(ev,), created_at=now, valid_until=now + timedelta(seconds=ttl), dedupe_key=key)


def cot(price="100", vol="2", symbol="BTCUSDT", at=None):
    return {symbol: Quote(symbol=symbol, price=D(price), volatility_pct=None if vol is None else D(vol),
                          observed_at=at or utcnow(), source="e2e")}


def motor() -> RiskEngine:
    return RiskEngine(load_limits(ROOT / "config" / "risk_limits.yaml"))


def broker(store=None, cash="10000") -> SimulatedBroker:
    return SimulatedBroker(motor(), D(cash), store=store or Store())


def testnet(tmp: Path, saldo_usdt="10000", fake=None):
    fake = fake or FakeTestnet()
    fake.nova_conta(KA, SA, usdt=saldo_usdt)
    svc = make(tmp)
    cofre = Cofre(nova_chave())
    svc.testnet = ContasTestnet(tmp / "contas" / "testnet", svc.limits, cofre, fake)
    svc._cofre_e2e = cofre
    c = svc.testnet.de("conta-a")
    c.conectar(KA, SA, "conta-a")
    c.definir_automatico(True, "conta-a")
    return svc, fake, c


def tn_cot(preco="50000", symbol="BTCUSDT"):
    return {symbol: Quote(symbol=symbol, price=D(preco), volatility_pct=D(2), observed_at=utcnow(), source="e2e")}


def tn_dec(qty="0.02", price="50000", key=None, action=Action.BUY):
    return decisao(action, qty, price, "BTCUSDT", key, ttl=120)


def _recusa(fn) -> bool:
    try:
        fn()
    except Exception:  # noqa: BLE001
        return True
    return False


# ============================================================ 0. fluxo completo
def fluxo_completo() -> Prova:
    pr = Prova("fluxo_completo", "dados -> análise (agentes, modo regras) -> decisão -> risco -> compra simulada -> "
                                 "posição vigiada -> stop-loss -> contabilização -> painel")
    tmp = Path(tempfile.mkdtemp(prefix="e2e_fluxo_"))
    try:
        svc = make(tmp)
        reunioes = svc.run_once()
        pr.checar("dados recebidos e analisados: 1 reunião por ativo", len(reunioes) == 1, len(reunioes))
        rel = reunioes[0]["reports"]
        pr.checar("análise produziu relatórios dos agentes", len(rel) >= 20, len(rel))
        pr.checar("modo regras sem IA: todos os sinais WAIT (nenhuma operação sem sinal)",
                  all(r["signal"] == "WAIT" for r in rel), {r["agent"]: r["signal"] for r in rel if r["signal"] != "WAIT"})
        pr.checar("carteira inalterada sem decisão de compra", not svc.portfolio()["positions"])
        agora = utcnow()
        res, fill = svc.broker.execute(decisao(qty="5", price="100", key="e2e-fluxo", now=agora), cot("100", at=agora), agora)
        pr.checar("motor de risco aprovou e a compra simulada executou", res.approved and fill is not None, res.reasons)
        pr.checar("posição aberta com proteção (stop/take) gravada",
                  "BTCUSDT" in svc.portfolio()["positions"] and bool(svc.portfolio()["protection"].get("BTCUSDT")),
                  svc.portfolio()["protection"])
        pr.checar("custo aplicado (taxa > 0)", fill.fee > 0, fill.fee)
        t = agora + timedelta(seconds=10)
        dentro = svc.broker.protect(cot("101", vol=None, at=t), t)
        pr.checar("preço dentro da faixa: posição mantida", dentro == [] and "BTCUSDT" in svc.portfolio()["positions"])
        t = agora + timedelta(seconds=20)
        feito = svc.broker.protect(cot("90", vol=None, at=t), t)
        pr.checar("queda: stop-loss encerrou a posição inteira", len(feito) == 1 and feito[0][0] == "stop_loss" and feito[0][2], [f[0] for f in feito])
        pr.checar("posição zerada e reconciliação do livro confere", not svc.portfolio()["positions"] and svc.broker.reconcile() is None)
        w = svc.wallet()
        pr.checar("contabilização: perda realizada negativa e taxas > 0", D(str(w["realized_pnl"])) < 0 and D(str(w["fees_paid"])) > 0,
                  {"realized_pnl": w["realized_pnl"], "fees_paid": w["fees_paid"], "trades": w["trades"]})
        pr.checar("painel (wallet) sem posições abertas após o encerramento", not w["open_positions"], w["open_positions"])
        h = svc.health()
        pr.checar("health informa dinheiro real = False", h["real_money"] is False, h["mode"])
        pr.evidencia = {"patrimonio_final": str(w["equity"]), "pnl_realizado": str(w["realized_pnl"]), "taxas": str(w["fees_paid"]),
                        "operacoes": w["trades"], "saude": {"status": h["status"], "mode": h["mode"], "real_money": h["real_money"]}}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pr


# ============================================================ 1. perda de conexão
def perda_de_conexao() -> Prova:
    pr = Prova("perda_de_conexao", "corretora/dados lançam erro ou timeout: sem ordem às cegas, sem derrubar o ciclo",
               "test_service_api::test_service_survives_exchange_outage; test_m2_resiliencia_testnet::test_corretora_fora_do_ar_*")
    tmp = Path(tempfile.mkdtemp(prefix="e2e_rede_"))
    try:
        def fora(url, timeout):
            raise OSError("sem rede (simulado)")
        svc = make(tmp / "a", fora)
        out = svc.run_once()
        pr.checar("fonte de dados fora do ar: ciclo não quebra e não gera reunião", out == [])
        pr.checar("saúde fica 'degraded' e o erro é registrado", svc.health()["status"] == "degraded" and "BTCUSDT" in svc.errors, svc.health()["status"])
        pr.checar("nenhuma posição aberta por causa da falha", not svc.portfolio()["positions"])
        svc2, fake, conta = testnet(tmp / "b")
        fake.fora_do_ar = True
        out = svc2.testnet.replicar(tn_dec(key="rede-1"), tn_cot(), utcnow(), D("10000"))
        pr.checar("compra com a corretora fora: nenhuma ordem chegou à corretora e nada foi executado",
                  not fake.enviadas and all(o.get("resultado") != "executada" for o in out), [o.get("resultado") for o in out])
        pr.checar("carteira da conta não ganhou posição", not conta.carteira().positions)
        fake.fora_do_ar = False
        r = conta.reconciliar(idade_min=0)
        pr.evidencia = {"resultado_primeira_tentativa": [o.get("resultado") for o in out] or "sem cotação da corretora: replicação abortada (nenhuma ordem criada)", "reconciliacao_apos_voltar": {"ok": r.get("ok"), "problemas": r.get("problemas")},
                        "conta_parada_apos_reconciliar": conta.parada,
                        "observacao": "ordem de resultado desconhecido nunca é reenviada sozinha; exige conciliação humana (regra do projeto)"}
        pr.checar("a rede voltando NÃO cria ordem sozinha", not fake.enviadas)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pr


# ============================================================ 2. processo interrompido
def processo_interrompido() -> Prova:
    pr = Prova("processo_interrompido_e_retomada", "kill no meio (antes/depois de gravar) e retomada sem duplicar ordem",
               "test_fase24p_recuperacao (kill externo pelo pid); test_m2_resiliencia_testnet::test_reinicio_com_ordem_enviando_*; "
               "test_auditoria_externa::test_d1_reinicio_no_meio_da_importacao_*")
    tmp = Path(tempfile.mkdtemp(prefix="e2e_kill_"))
    try:
        db = tmp / "store.db"
        b1 = broker(Store(db))
        d = decisao(key="e2e-kill", qty="5")
        r1, f1 = b1.execute(d, cot("100"), utcnow())
        pr.checar("compra executada no processo 1", r1.approved and f1 is not None)
        del b1  # "kill": nenhum fechamento limpo
        b2 = broker(Store(db))
        pr.checar("processo 2 recarrega a posição do banco", "BTCUSDT" in b2.portfolio.positions, dict(b2.portfolio.positions))
        r2, f2 = b2.execute(d, cot("100"), utcnow())
        pr.checar("mesma decisão após o 'reinício' NÃO executa de novo", f2 is None and r2.reasons == ("ordem duplicada",), r2.reasons)
        pr.checar("uma única execução registrada", len(b2.fills) == 1, len(b2.fills))
        svc, fake, conta = testnet(tmp / "t")
        fake.falhar = "depois"
        out = svc.testnet.replicar(tn_dec(key="kill-2"), tn_cot(), utcnow(), D("10000"))
        pr.checar("corretora processou e a resposta se perdeu: resultado 'incerta'", out[0]["resultado"] == "incerta", out[0]["resultado"])
        novo = ContasTestnet(tmp / "t" / "contas" / "testnet", svc.limits, svc._cofre_e2e, fake)
        c2 = novo.de("conta-a")
        c2.reconciliar(idade_min=0)
        pr.checar("após reabrir e reconciliar: exatamente 1 compra na corretora", len([o for o in fake.enviadas if o["side"] == "BUY"]) == 1)
        pr.checar("posição recuperada pela reconciliação (sem reenviar)", "BTCUSDT" in c2.carteira().positions, dict(c2.carteira().positions))
        out2 = novo.replicar(tn_dec(key="kill-2"), tn_cot(), utcnow(), D("10000"))
        pr.checar("repetir a mesma decisão depois do reinício não envia segunda ordem", len(fake.enviadas) == 1, [o["resultado"] for o in out2])
        pr.evidencia = {"execucoes_simulador": len(b2.fills), "ordens_na_corretora_falsa": len(fake.enviadas)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pr


# ============================================================ 3. dados incorretos
def dados_incorretos() -> Prova:
    pr = Prova("dados_incorretos", "preço <=0, NaN, timestamp velho, cotação inconsistente: nada é operado",
               "test_risk::test_blocks / test_rejects_invalid_numbers; test_fase10_testnet::test_preco_da_decisao_distante_*")
    caso = {}
    for rotulo, preco in (("preco_zero", "0"), ("preco_negativo", "-5"), ("preco_NaN", "NaN"), ("preco_infinito", "Infinity")):
        try:
            cot(preco)
            caso[rotulo] = "ACEITO"
        except Exception as exc:  # noqa: BLE001
            caso[rotulo] = f"recusado na entrada ({type(exc).__name__})"
        pr.checar(f"cotação com {rotulo} é recusada antes de chegar ao motor", caso[rotulo].startswith("recusado"), caso[rotulo])
    b = broker()
    agora = utcnow()
    r, f = b.execute(decisao(), cot("100", at=agora - timedelta(seconds=300)), agora)
    pr.checar("timestamp velho (300 s): bloqueado como desatualizado", f is None and any("desatualizada" in x for x in r.reasons), r.reasons)
    r, f = b.execute(decisao(price="90"), cot("100"), utcnow())
    pr.checar("cotação inconsistente com o preço da decisão: bloqueada", f is None and any("distante" in x for x in r.reasons), r.reasons)
    r, f = b.execute(decisao(), cot("100", vol=None), utcnow())
    pr.checar("volatilidade desconhecida: bloqueada", f is None and any("volatilidade desconhecida" in x for x in r.reasons), r.reasons)
    r, f = b.execute(decisao(), {}, utcnow())
    pr.checar("sem cotação: bloqueada", f is None and any("sem cotação" in x for x in r.reasons), r.reasons)
    for rotulo, kw in (("quantidade_zero", dict(qty="0")), ("quantidade_negativa", dict(qty="-1")), ("preco_decisao_NaN", dict(price="NaN"))):
        pr.checar(f"decisão com {rotulo} é recusada na construção do contrato", _recusa(lambda kw=kw: decisao(**kw)))
    pr.checar("nenhuma execução ocorreu em todo o cenário", not b.fills and not b.portfolio.positions)
    pr.evidencia = {"entradas_recusadas": caso}
    return pr


# ============================================================ 4. ordem duplicada
def ordem_duplicada() -> Prova:
    pr = Prova("ordem_duplicada", "mesmo id/chave: uma única ordem, no simulador e na corretora (client id)",
               "test_risk::test_duplicate_is_not_executed_twice; test_m2_resiliencia_testnet::test_mesma_decisao_em_8_threads_*; "
               "test_fase10_testnet::test_mesma_decisao_nunca_vira_duas_ordens")
    b = broker()
    d = decisao(key="candle-1")
    b.execute(d, cot(), utcnow())
    r, f = b.execute(d, cot(), utcnow())
    pr.checar("simulador: mesma decisão duas vezes -> 'ordem duplicada'", f is None and r.reasons == ("ordem duplicada",), r.reasons)
    r, f = b.execute(decisao(key="candle-1", qty="1"), cot(), utcnow())
    pr.checar("simulador: outra decisão com a mesma chave do candle também é barrada", f is None, r.reasons)
    pr.checar("simulador: 1 execução", len(b.fills) == 1)
    tmp = Path(tempfile.mkdtemp(prefix="e2e_dup_"))
    try:
        svc, fake, conta = testnet(tmp)
        for _ in range(3):
            svc.testnet.replicar(tn_dec(key="dup-1"), tn_cot(), utcnow(), D("10000"))
        pr.checar("testnet falsa: 3 envios da mesma decisão -> 1 ordem na corretora", len(fake.enviadas) == 1, len(fake.enviadas))
        pr.evidencia = {"execucoes_simulador": len(b.fills), "ordens_corretora": len(fake.enviadas)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pr


# ============================================================ 5. saldo insuficiente
def saldo_insuficiente() -> Prova:
    pr = Prova("saldo_insuficiente", "caixa/saldo menor que a ordem: recusa sem efeito colateral",
               "test_fase10_testnet::test_rejeicao_da_corretora_fica_registrada; test_protection (exposição projetada)")
    b = broker(cash="100")
    r, f = b.execute(decisao(qty="5", price="100"), cot(), utcnow())
    pr.checar("simulador com caixa 100: compra de 500 é recusada", f is None and not r.approved, r.reasons)
    pr.checar("caixa e posições intactos", b.portfolio.cash == D("100") and not b.portfolio.positions)
    tmp = Path(tempfile.mkdtemp(prefix="e2e_saldo_"))
    try:
        svc, fake, conta = testnet(tmp, saldo_usdt="10")
        out = svc.testnet.replicar(tn_dec(qty="0.02", key="saldo-1"), tn_cot(), utcnow(), D("10000"))
        pr.checar("testnet falsa com 10 USDT: corretora rejeita (ou o código recusa antes) e fica registrado",
                  out[0]["resultado"] in ("rejeitada_pela_corretora", "recusada"), out[0]["resultado"])
        pr.checar("nenhuma posição criada na carteira da conta", not conta.carteira().positions)
        pr.checar("nenhuma ordem executada na corretora", not fake.enviadas)
        pr.evidencia = {"resultado_testnet": out[0]["resultado"], "motivos": out[0].get("motivos")}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pr


# ============================================================ 6. retorno após reinicialização
def retorno_apos_reinicializacao() -> Prova:
    pr = Prova("retorno_apos_reinicializacao", "Service novo sobre a mesma pasta recupera carteira e parada",
               "test_service_api::test_service_analyses_each_candle_once_even_after_restart; test_emergency_stop_is_persisted; "
               "test_protection::test_protection_survives_restart_and_tampering_halts")
    tmp = Path(tempfile.mkdtemp(prefix="e2e_boot_"))
    try:
        s1 = make(tmp)
        s1.run_once()
        agora = utcnow()
        s1.broker.execute(decisao(key="boot-1", now=agora), cot(at=agora), agora)
        antes = s1.portfolio()
        s1.emergency_stop(by="e2e")
        del s1
        s2 = make(tmp)
        depois = s2.portfolio()
        pr.checar("posições recuperadas iguais", antes["positions"] == depois["positions"], depois["positions"])
        pr.checar("caixa recuperado igual", str(antes["cash"]) == str(depois["cash"]), depois["cash"])
        pr.checar("parada de emergência persistiu após reiniciar", bool(s2.store.get("halt", False)))
        s2.broker.sync_halt()
        pr.checar("o simulador do processo novo está em HALT", s2.broker.halted)
        pr.checar("livro reconcilia no processo novo", s2.broker.reconcile() is None)
        pr.evidencia = {"posicoes": {k: str(v) for k, v in depois["positions"].items()}, "halt": True}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pr


# ============================================================ 7. falha parcial (preenchimento parcial)
class FakeParcial(FakeTestnet):
    """Executa só metade da quantidade pedida e encerra o resto (status EXPIRED), como ordem a mercado parcial."""
    def _ordem(self, conta, q):
        q = dict(q)
        pedida = q["quantity"]
        q["quantity"] = str(D(pedida) / 2)
        status, corpo = super()._ordem(conta, q)
        if status != 200:
            return status, corpo
        o = conta["ordens"][-1]
        o["origQty"], o["status"] = pedida, "EXPIRED"
        return status, json.dumps(o).encode()


def falha_parcial() -> Prova:
    pr = Prova("falha_parcial_preenchimento", "corretora executa só metade: a carteira registra exatamente o executado",
               "test_auditoria_externa::test_d1_historico_parcial_*, test_d5_venda_parcial_incerta_*")
    tmp = Path(tempfile.mkdtemp(prefix="e2e_parc_"))
    try:
        svc, fake, c = testnet(tmp, fake=FakeParcial())
        svc.testnet.replicar(tn_dec(qty="0.02", key="parc-1"), tn_cot(), utcnow(), D("10000"))
        ordens = c.ordens()
        pos = c.carteira().positions
        pr.checar("ordem registrada como 'parcial'", bool(ordens) and ordens[0]["status"] == "parcial", [o["status"] for o in ordens])
        pedida = D(fake.enviadas[0]["origQty"]) if fake.enviadas else None
        pr.checar("posição = exatamente a metade da quantidade pedida à corretora", pedida is not None and pos.get("BTCUSDT") == pedida / 2, {"pedida": pedida, "posicao": dict(pos)})
        pr.checar("apenas 1 ordem enviada", len(fake.enviadas) == 1)
        out2 = svc.testnet.replicar(tn_dec(qty="0.02", key="parc-1"), tn_cot(), utcnow(), D("10000"))
        pr.checar("repetir a mesma decisão não completa a ordem por conta própria", len(fake.enviadas) == 1, [o["resultado"] for o in out2])
        pr.evidencia = {"status": ordens[0]["status"] if ordens else None, "posicao": {k: str(v) for k, v in pos.items()}}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pr


# ============================================================ 8. parada global
def parada_global() -> Prova:
    pr = Prova("parada_global", "parada de emergência: nenhuma COMPRA nova; saída (CLOSE/stop-loss) continua permitida por desenho",
               "test_risk::test_halt_blocks_buys_but_allows_close; test_protection::test_stop_works_while_halted_*; "
               "test_fase10_testnet::test_parada_de_emergencia_*")
    tmp = Path(tempfile.mkdtemp(prefix="e2e_halt_"))
    try:
        svc = make(tmp)
        agora = utcnow()
        svc.broker.execute(decisao(key="h-1", qty="5", now=agora), cot(at=agora), agora)
        info = svc.emergency_stop(by="e2e")
        svc.broker.sync_halt()
        pr.checar("emergency_stop devolve halted=True", info["halted"] is True)
        t = agora + timedelta(seconds=400)
        r, f = svc.broker.execute(decisao(key="h-2", qty="1", now=t), cot(at=t), t)
        pr.checar("compra nova após a parada é bloqueada ('sistema em HALT')", f is None and "sistema em HALT" in r.reasons, r.reasons)
        s = svc.broker.protect(cot("90", vol=None, at=t + timedelta(seconds=1)), t + timedelta(seconds=1))
        pr.checar("stop-loss continua funcionando durante a parada (saída protetora permitida)", len(s) == 1 and s[0][2] is not None)
        pr.checar("posição encerrada pela proteção", not svc.portfolio()["positions"])
        try:
            svc.resume()
            retomou = True
        except RuntimeError as exc:
            retomou = str(exc)
        pr.checar("retomada só ocorre com o livro reconciliado (resume executa e limpa o halt)", retomou is True and not svc.store.get("halt", False), retomou)
        svc2, fake, conta = testnet(tmp / "t")
        conta.parada_emergencia("e2e")
        out = svc2.testnet.replicar(tn_dec(key="h-t"), tn_cot(), utcnow(), D("10000"))
        pr.checar("conta testnet parada: compra recusada e nenhuma ordem enviada", not fake.enviadas and out[0]["resultado"] == "recusada", out[0].get("motivos"))
        pr.evidencia = {"motivo_testnet": out[0].get("motivos"), "pnl_apos_stop": str(svc.wallet()["realized_pnl"])}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pr


# ============================================================ 9. restauração de backup
def restauracao_de_backup() -> Prova:
    pr = Prova("restauracao_de_backup", "backup -> corrompe o original -> restaura em pasta vazia -> hash confere; pacote adulterado é recusado",
               "test_fase064_backup_contas; test_ensaio_restauracao; test_ensaio_perda_total")
    tmp = Path(tempfile.mkdtemp(prefix="e2e_bkp_"))
    try:
        svc, fake, conta = testnet(tmp / "t")
        svc.testnet.replicar(tn_dec(key="b-1"), tn_cot(), utcnow(), D("10000"))
        origem = tmp / "t" / "contas"
        bancos = sorted(origem.rglob("*.db"))
        pr.checar("há banco(s) de carteira para salvar", bool(bancos), [b.name for b in bancos])
        pacote = backup_contas.uma_vez(origem, tmp / "bkp")
        pr.checar("pacote gerado e verificado (manifesto + sha256)", pacote is not None and bool(backup_contas.verificar(pacote)))
        man = backup_contas.verificar(pacote)
        sha_origem = {n: hashlib.sha256((origem / n).read_bytes()).hexdigest() for n in man["carteiras"]}
        alvo = origem / next(iter(man["carteiras"]))
        alvo.write_bytes(b"CORROMPIDO" * 100)
        corrompido = False
        try:
            sqlite3.connect(f"file:{alvo.as_posix()}?mode=ro&immutable=1", uri=True).execute("select count(*) from sqlite_master").fetchall()  # immutable: ignora o WAL ainda aberto
        except sqlite3.DatabaseError:
            corrompido = True
        pr.checar("original corrompido de fato (SQLite recusa abrir)", corrompido)
        dest = tmp / "restaurado"
        man2 = backup_contas.restaurar(pacote, dest)
        sha_rest = {n: hashlib.sha256((dest / n).read_bytes()).hexdigest() for n in man2["carteiras"]}
        pr.checar("hash do restaurado == sha256 do manifesto", all(sha_rest[n] == man2["carteiras"][n]["sha256"] for n in sha_rest))
        pr.checar("banco restaurado abre e passa integrity_check",
                  sqlite3.connect(dest / next(iter(man2["carteiras"]))).execute("pragma integrity_check").fetchone()[0] == "ok")
        pr.checar("restaurar sobre pasta não vazia é recusado (nada sobrescrito)", _recusa(lambda: backup_contas.restaurar(pacote, dest)))
        pr.checar("contas da testnet restauradas ficam travadas até conferência humana (marca RESTAURADO)", (dest / "testnet" / "RESTAURADO").exists())
        ruim = tmp / "bkp" / "adulterado.tar.gz"
        ruim.write_bytes(pacote.read_bytes()[:-50] + b"x" * 50)
        pr.checar("pacote adulterado é recusado na verificação", _recusa(lambda: backup_contas.verificar(ruim)))
        pr.evidencia = {"sha256_origem_antes_de_corromper": sha_origem, "sha256_restaurado": sha_rest}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pr


# ============================================================ 10. venda duplicada
def venda_duplicada() -> Prova:
    pr = Prova("venda_duplicada", "fechar duas vezes / vender sem posição: nenhuma segunda venda",
               "test_protection::test_automatic_exit_*; test_m2_resiliencia_testnet::test_stop_loss_concorrente_com_vigilancia_vende_uma_vez")
    b = broker()
    agora = utcnow()
    b.execute(decisao(qty="5", key="v-1", now=agora), cot(at=agora), agora)
    t = agora + timedelta(seconds=5)
    r1, f1 = b.execute(decisao(Action.CLOSE, key="v-2", now=t), cot(at=t), t)
    pr.checar("1º fechamento executa e zera a posição", f1 is not None and not b.portfolio.positions, r1.reasons)
    t2 = t + timedelta(seconds=5)
    r2, f2 = b.execute(decisao(Action.CLOSE, key="v-3", now=t2), cot(at=t2), t2)
    pr.checar("2º fechamento (nova id) não vende nada", f2 is None, r2.reasons)
    r3, f3 = b.execute(decisao(Action.SELL, qty="5", key="v-4", now=t2), cot(at=t2), t2)
    pr.checar("venda a descoberto é recusada", f3 is None and not r3.approved, r3.reasons)
    pr.checar("stop-loss após fechamento manual não vende de novo", b.protect(cot("50", vol=None, at=t2), t2) == [])
    pr.checar("exatamente 2 execuções (compra + 1 venda)", len(b.fills) == 2, len(b.fills))
    tmp = Path(tempfile.mkdtemp(prefix="e2e_vd_"))
    try:
        svc, fake, conta = testnet(tmp)
        svc.testnet.replicar(tn_dec(key="vt-1"), tn_cot(), utcnow(), D("10000"))
        for _ in range(3):
            svc.testnet.replicar(tn_dec(key="vt-sell", action=Action.CLOSE, qty="0.02"), tn_cot(), utcnow(), D("10000"))
        vendas = [o for o in fake.enviadas if o["side"] == "SELL"]
        pr.checar("testnet falsa: 3 pedidos de venda com a mesma chave -> 1 venda", len(vendas) == 1, len(vendas))
        pr.evidencia = {"execucoes_simulador": len(b.fills), "vendas_corretora": len(vendas)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pr


CENARIOS = [fluxo_completo, perda_de_conexao, processo_interrompido, dados_incorretos, ordem_duplicada, saldo_insuficiente,
            retorno_apos_reinicializacao, falha_parcial, parada_global, restauracao_de_backup, venda_duplicada]


def executar_todos() -> dict:
    inicio = time.time()
    saidas = []
    for fn in CENARIOS:
        try:
            saidas.append(fn().saida())
        except Exception as exc:  # noqa: BLE001 — um cenário que quebra é achado, não é escondido
            saidas.append({"cenario": fn.__name__, "resultado": "REPROVADO", "erro": f"{type(exc).__name__}: {exc}"})
    return {"gerado_em": utcnow().isoformat(),
            "ambiente": "isolado: tmp dirs, SQLite descartável, corretora falsa, sem rede, sem chaves reais",
            "dinheiro_real": False, "duracao_s": round(time.time() - inicio, 1),
            "nivel_de_evidencia": "TESTADO EM AMBIENTE ISOLADO (nao e operacao real)",
            "resumo": {s["cenario"]: s["resultado"] for s in saidas}, "cenarios": saidas}
