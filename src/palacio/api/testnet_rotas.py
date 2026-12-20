"""Rotas da Binance Spot TESTNET por conta (Fase 10). Contrato: docs/fase-10/CONTRATO_BINANCE_TESTNET.md.

- Só contas pessoais: o token de serviço e a leitura anônima são recusados (não existe "Testnet do sistema").
- Conectar, alterar limites, ativar a execução automática, liquidar, retomar e desconectar exigem 2FA (aal2).
- Parar, desativar a execução automática e consultar não exigem 2FA: deixam a conta mais segura.
- Nenhuma resposta contém a chave ou o segredo; só o final mascarado.
"""
from decimal import Decimal

from fastapi import APIRouter, Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from palacio.auth import Auth, Principal
from palacio.exchange.cofre import CofreIndisponivel
from palacio.exchange.contas_testnet import LimitesConta
from palacio.exchange.testnet import DinheiroRealBloqueado, TestnetError


class Credenciais(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    api_key: str = Field(min_length=16, max_length=128, repr=False)
    api_secret: str = Field(min_length=16, max_length=128, repr=False)


class Automatico(BaseModel):
    ativo: bool


class Parada(BaseModel):
    liquidar: bool = False


class Confirmacao(BaseModel):
    confirmacao: str


class Conclusao(BaseModel):
    confirmacao: str | None = None


class Entrega(BaseModel):
    symbol: str
    confirmacao: str


class Liberar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    symbol: str = Field(pattern=r"^[A-Z0-9]{5,20}$")
    aceito_risco: bool = False  # quem libera declara que a ordem pode acabar executada duas vezes


class ErroTestnet(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


def add_testnet_routes(app: FastAPI, svc, auth: Auth, user, reader) -> None:
    from palacio.api.app import RateLimit
    limite_conexao = RateLimit(5)
    router = APIRouter(prefix="/api/binance-testnet", dependencies=[Depends(reader)], tags=["binance testnet (Fase 10)"])

    @app.exception_handler(ErroTestnet)
    async def falhou(request: Request, exc: ErroTestnet):
        return JSONResponse({"detail": exc.message, "code": exc.code}, exc.status)

    def conta(principal: Principal = Depends(user)):
        if principal.user_id in ("servico", "anonimo"):
            raise ErroTestnet(403, "conta_pessoal_obrigatoria", "a Testnet é individual: entre com a sua conta")
        if svc.testnet is None or not svc.testnet.disponivel:
            motivo = svc.testnet.motivo if svc.testnet else "carteira por conta indisponível"
            raise ErroTestnet(503, "testnet_indisponivel", f"integração com a Testnet indisponível: {motivo}")
        return svc.testnet.de(principal.user_id)

    def com_2fa(principal: Principal):
        auth.require(principal, "visualizador", mfa=True)

    def corretora(exc: Exception):
        if isinstance(exc, DinheiroRealBloqueado):
            return ErroTestnet(403, "dinheiro_real_bloqueado", str(exc))
        if isinstance(exc, TestnetError) and exc.credencial_invalida:
            return ErroTestnet(400, "credencial_invalida",
                               "a Testnet recusou a chave (confira se é uma chave HMAC de testnet.binance.vision)")
        if isinstance(exc, CofreIndisponivel):
            return ErroTestnet(503, "testnet_indisponivel", str(exc))
        return ErroTestnet(502, "corretora_indisponivel", f"Testnet indisponível: {getattr(exc, 'message', exc)}")

    def conectada(c):
        if not c.conectada:
            raise ErroTestnet(409, "conta_nao_conectada", "conecte a sua chave da Testnet primeiro")

    @router.get("/status")
    def status(c=Depends(conta)):
        return {**c.resumo(), "limites_oficiais": svc.limits.model_dump(mode="json")}

    @router.put("/credenciais")
    def conectar(body: Credenciais, principal: Principal = Depends(user), c=Depends(conta)):
        com_2fa(principal)
        limite_conexao.check(principal.user_id)
        try:
            c.conectar(body.api_key, body.api_secret, principal.user_id)
        except ValueError as exc:
            raise ErroTestnet(422, "credencial_formato", str(exc)) from None
        except (TestnetError, DinheiroRealBloqueado, CofreIndisponivel) as exc:
            raise corretora(exc) from None
        return c.resumo()

    @router.delete("/credenciais")
    def desconectar(principal: Principal = Depends(user), c=Depends(conta)):
        com_2fa(principal)
        try:
            c.desconectar(principal.user_id)
        except ValueError as exc:
            raise ErroTestnet(409, "posicoes_abertas", str(exc)) from None
        return c.resumo()

    @router.get("/saldo")
    def saldo(c=Depends(conta)):
        conectada(c)
        try:
            info = c.cliente().conta()
        except (TestnetError, CofreIndisponivel) as exc:
            raise corretora(exc) from None
        ativos = {"USDT", "BNB"} | {s.removesuffix("USDT") for s in c.limites().allowed_symbols}
        saldos = [{"ativo": b["asset"], "livre": b["free"], "bloqueado": b["locked"]}
                  for b in info.get("balances", []) if b["asset"] in ativos]
        return {"ambiente": "testnet", "dinheiro_real": False, "saldos": sorted(saldos, key=lambda b: b["ativo"]),
                "outros_ativos": max(0, len(info.get("balances", [])) - len(saldos)),
                "pode_negociar": info.get("canTrade"), "saque_reportado_pela_corretora": info.get("canWithdraw"),
                "observacao": "saldo de teste da Binance Spot Testnet; não tem valor e não pode ser sacado pelo Palácio"}

    @router.get("/posicoes")
    def posicoes(c=Depends(conta)):
        p = c.carteira()
        precos, itens = {}, []
        for s in p.positions:
            try:
                precos[s] = Decimal(svc.testnet.cotacao(s).price)
            except TestnetError:
                pass
        for s, q in p.positions.items():
            preco, custo = precos.get(s), p.avg_cost.get(s, Decimal(0))
            niveis = p.protection.get(s, {})
            itens.append({"symbol": s, "quantidade": str(q), "custo_medio": str(custo),
                          "preco_atual": None if preco is None else str(preco),
                          "resultado_aberto": None if preco is None else str(q * (preco - custo)),
                          "stop_loss": str(niveis["stop"]) if niveis else None,
                          "take_profit": str(niveis["take"]) if niveis else None})
        equity = c.equity(precos)
        inicio = p.day_start_equity
        return {"capital_alocado": str(c.capital()), "caixa": str(p.cash), "posicoes": itens,
                "patrimonio": None if equity is None else str(equity),
                "resultado_do_dia_pct": None if equity is None or not inicio else
                str(round((equity - inicio) / inicio * 100, 4)),
                "perdas_consecutivas": p.consecutive_losses, "parada": c.parada}

    @router.get("/ordens")
    def ordens(limit: int = Query(100, ge=1, le=1000), c=Depends(conta)):
        return c.ordens(limit)

    @router.get("/execucoes")
    def execucoes(limit: int = Query(200, ge=1, le=2000), c=Depends(conta)):
        return c.execucoes(limit)

    @router.get("/historico")
    def historico(tipo: str = Query("testnet_decisao"), limit: int = Query(100, ge=1, le=1000), c=Depends(conta)):
        permitidos = {"testnet_decisao", "testnet_ordem", "testnet_reconciliacao", "testnet_parada",
                      "testnet_parada_emergencia", "testnet_protecao_repetida", "testnet_reenvio_recusado", "testnet_posicao_entregue",
                      "testnet_recuperacao", "testnet_recuperacao_concluida", "testnet_retomada", "testnet_limites", "testnet_conectada",
                      "testnet_desconectada", "testnet_automatico"}
        if tipo not in permitidos:
            raise ErroTestnet(422, "tipo_invalido", "tipo inválido; use " + ", ".join(sorted(permitidos)))
        return {"tipo": tipo, "trilha_integra": c.store.verify_audit(), "eventos": c.store.events(tipo, limit)}

    @router.put("/limites")
    def limites(body: LimitesConta, principal: Principal = Depends(user), c=Depends(conta)):
        com_2fa(principal)
        try:
            c.definir_limites(body, principal.user_id)
        except ValueError as exc:
            raise ErroTestnet(422, "limite_mais_frouxo" if "restritivo" in str(exc) or "oficial" in str(exc)
                              else "limite_invalido", str(exc)) from None
        return c.resumo()

    @router.put("/automatico")
    def automatico(body: Automatico, principal: Principal = Depends(user), c=Depends(conta)):
        if body.ativo:
            com_2fa(principal)
        try:
            c.definir_automatico(body.ativo, principal.user_id)
        except ValueError as exc:
            raise ErroTestnet(409, "conta_nao_conectada", str(exc)) from None
        return c.resumo()

    @router.post("/parada-emergencia")
    def parada(body: Parada | None = None, principal: Principal = Depends(user), c=Depends(conta)):
        liquidar = bool(body and body.liquidar)
        if liquidar:
            com_2fa(principal)
        return {**c.parada_emergencia(principal.user_id, liquidar), "status": c.resumo()}

    @router.post("/pausar")
    def pausar(principal: Principal = Depends(user), c=Depends(conta)):
        return c.pausar(principal.user_id)

    @router.post("/parar-e-proteger")
    def parar_e_proteger(principal: Principal = Depends(user), c=Depends(conta)):
        return c.parar_e_proteger(principal.user_id)

    @router.post("/parar-e-liquidar")
    def parar_e_liquidar(body: Confirmacao, principal: Principal = Depends(user), c=Depends(conta)):
        com_2fa(principal)
        try:
            return c.parar_e_liquidar(principal.user_id, body.confirmacao)
        except ValueError as exc:
            raise ErroTestnet(422, "confirmacao_invalida", str(exc)) from None

    @router.post("/encerrar-sem-reenviar")
    def encerrar_sem_reenviar(body: Entrega, principal: Principal = Depends(user), c=Depends(conta)):
        com_2fa(principal)
        try:
            return c.encerrar_sem_reenviar(body.symbol, principal.user_id, body.confirmacao)
        except ValueError as exc:
            raise ErroTestnet(409, "entrega_recusada", str(exc)) from None
        except (TestnetError, CofreIndisponivel) as exc:
            raise corretora(exc) from None

    @router.post("/recuperacao/verificar")
    def verificar_recuperacao(c=Depends(conta)):
        conectada(c)
        return c.verificar_recuperacao()

    @router.post("/recuperacao/concluir")
    def concluir_recuperacao(dados: Conclusao | None = None, principal: Principal = Depends(user),
                             c=Depends(conta)):
        com_2fa(principal)
        conectada(c)
        try:
            return c.concluir_recuperacao(principal.user_id, dados.confirmacao if dados else None)
        except ValueError as exc:
            raise ErroTestnet(409, "recuperacao_bloqueada", str(exc)) from None

    @router.post("/retomar")
    def retomar(principal: Principal = Depends(user), c=Depends(conta)):
        com_2fa(principal)
        conectada(c)
        try:
            return c.retomar(principal.user_id)
        except ValueError as exc:
            raise ErroTestnet(409, "retomada_bloqueada", str(exc)) from None

    @router.post("/conciliar-posicao")
    def conciliar_posicao(body: Liberar, principal: Principal = Depends(user), c=Depends(conta)):
        """Histórico que não fecha: depois de conferir na corretora, a posição gravada passa a valer."""
        com_2fa(principal)
        try:
            return c.conciliar_posicao(body.symbol, principal.user_id, body.aceito_risco)
        except ValueError as exc:
            raise ErroTestnet(409, "conciliacao_recusada", str(exc)) from None
        except (TestnetError, CofreIndisponivel) as exc:
            raise corretora(exc) from None

    @router.post("/liberar-reenvio")
    def liberar_reenvio(body: Liberar, principal: Principal = Depends(user), c=Depends(conta)):
        """Depois de conferir na corretora que a venda desconhecida NÃO foi executada."""
        com_2fa(principal)
        conectada(c)
        try:
            return c.liberar_reenvio(body.symbol, principal.user_id, body.aceito_risco)
        except ValueError as exc:
            raise ErroTestnet(409, "conciliacao_impossivel", str(exc)) from None

    @router.post("/reconciliar")
    def reconciliar(c=Depends(conta)):
        conectada(c)
        return c.reconciliar()

    app.include_router(router)
