"""24-T: execução PAGA controlada (somente Claude Haiku, 1 repetição). Nada roda sem: chave no ambiente de QUEM EXECUTA, flag explícita, preço conhecido,
orçamento disponível (avaliação + consumo da produção informado) e reserva do custo MÁXIMO antes de cada chamada. Sem chave: zero chamadas, zero rede.
O custo é recalculado a partir do `usage` devolvido pela API (não do estimado) e gravado em um livro-razão append-only; a execução é retomável por dia."""
import hashlib
import json
import os
import threading
import time
import urllib.request
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from palacio.cognicao.condicoes import RAIZ, prompt_do_papel

MODELO = "claude-haiku-5-5"
AGENTES_IA = ("ORACLE", "MAGNUS", "STRATEGIST", "CHALLENGER", "SUPERVISOR", "PULSE")
MAX_TOKENS = 700                     # mesmo teto da produção. O dia 1 usou 400 e cortou 70/70 respostas de "contexto" (defeito do instrumento).
MAX_FALHAS_SEGUIDAS = 5
PAUSAS_S = (10, 30, 60, 120)        # espera crescente entre falhas seguidas (queda curta de internet se resolve sozinha)
TETO_ANTIGO = 400                    # registros sem o campo "teto" são do dia 1
URL = "https://api.anthropic.com/v1/messages"


class LimiteExcedido(Exception):
    pass


class ChaveAusente(Exception):
    pass


class ModeloProibido(Exception):
    pass


def precos(modelo: str = MODELO):
    import yaml
    t = yaml.safe_load((RAIZ / "config/models.yaml").read_text(encoding="utf-8"))["prices"]
    if modelo not in t:
        raise ModeloProibido(f"preço desconhecido para {modelo}")
    return t[modelo]


def custo_usd(entrada: int, saida: int, modelo: str = MODELO) -> float:
    pin, pout = precos(modelo)
    return (entrada * pin + saida * pout) / 1e6


def estimar_maximo(system: str, user: str, max_tokens: int = MAX_TOKENS) -> float:
    """Pior caso: 1 token por BYTE UTF-8 na entrada (limite superior real; a estimativa antiga de 1 token a cada 2 caracteres falhava com
    texto não latino/emoji) + margem de envelope + teto de saída inteiro."""
    return custo_usd(len((system + user).encode("utf-8")) + 64, max_tokens)


_TRAVAS_PROCESSO: dict[str, threading.RLock] = {}


@dataclass
class Guarda:
    livro: Path
    producao_hoje_usd: float                 # consumo JÁ registrado pela produção no dia (UTC) — informado por quem executa
    producao_mes_usd: float
    teto_avaliacao: float = 0.84             # autorizado nesta fase (adicional)
    teto_dia_avaliacao: float = 0.10         # parcela diária máxima da avaliação (o resto do dia é da produção)
    teto_dia_total: float = 0.50
    teto_mes_total: float = 5.0
    margem_dia: float = 0.10                 # reserva para a produção crescer durante a execução

    def _caminho_reservas(self) -> Path:
        return self.livro.with_suffix(".reservas")

    @contextmanager
    def exclusivo(self):
        """Exclusão entre threads E processos (arquivo de trava do SO). Dentro dele o saldo é sempre relido do disco: duas Guardas sobre o
        mesmo livro (ou dois processos) não leem o mesmo saldo e não reservam o mesmo dinheiro duas vezes."""
        self.livro.parent.mkdir(parents=True, exist_ok=True)
        chave = str(self.livro.resolve())
        tr = _TRAVAS_PROCESSO.setdefault(chave, threading.RLock())
        with tr:
            with self.livro.with_suffix(".lock").open("a+b") as f:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0)
                    while True:
                        try:
                            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
                            break
                        except OSError:
                            continue
                else:
                    import fcntl
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    if os.name == "nt":
                        import msvcrt
                        f.seek(0)
                        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                    else:
                        import fcntl
                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    def _ler(self, caminho: Path) -> list[dict]:
        return [json.loads(x) for x in caminho.read_text(encoding="utf-8").splitlines() if x.strip()] if caminho.exists() else []

    def _sincronizar(self, caminho: Path, lista: list, chave: str) -> list:
        """Incremental: o livro só cresce, então só se lê o que foi acrescentado desde a última leitura (por este ou por outro processo).
        Arquivo menor que o já lido (truncado/isolado) = releitura completa. Só linhas COMPLETAS entram (a metade final espera a recuperação)."""
        off = self._offsets.get(chave, 0)
        tam = caminho.stat().st_size if caminho.exists() else 0
        if tam < off:
            lista.clear()
            off = 0
        if tam > off:
            with caminho.open("rb") as f:
                f.seek(off)
                dados = f.read()
            corte = dados.rfind(b"\n") + 1
            for x in dados[:corte].decode("utf-8").splitlines():
                if x.strip():
                    lista.append(json.loads(x))
            off += corte
        self._offsets[chave] = off
        return lista

    @property
    def _offsets(self) -> dict:
        if getattr(self, "_off", None) is None:
            self._off = {}
        return self._off

    def _linhas(self):
        """Mantido em memória e sincronizado de forma incremental com o disco; `reservar` e `registrar` sincronizam sob a trava."""
        if getattr(self, "_cache", None) is None:
            self._cache = []
        return self._sincronizar(self.livro, self._cache, "livro")

    def _reservas(self) -> list[dict]:
        if getattr(self, "_cache_res", None) is None:
            self._cache_res = []
        return self._sincronizar(self._caminho_reservas(), self._cache_res, "reservas")

    def _reservas_abertas(self, linhas: list[dict], reservas: list[dict]) -> list[dict]:
        """Reserva sem registro correspondente no livro = chamada que pode ter sido feita e cobrada e não foi gravada (queda, falha de
        escrita, reinício no meio da chamada). Continua contando o custo MÁXIMO: nunca se esquece dinheiro possivelmente gasto."""
        gravadas: dict[tuple, list[int]] = {}
        for i, r in enumerate(linhas):
            if r.get("status") != "pulado":
                gravadas.setdefault((r.get("agente"), r.get("chamada")), []).append(i)
        abertas = []
        for r in reservas:
            k = (r["agente"], r["chamada"])
            if r.get("cancelar"):                                  # só é gravado quando se PROVA que nada saiu para a rede (ex.: chave ausente)
                for i, a in enumerate(abertas):
                    if (a["agente"], a["chamada"]) == k:
                        del abertas[i]
                        break
                continue
            # Só casa com linha do livro GRAVADA DEPOIS da reserva (n_livro = tamanho do livro na hora de reservar). Uma linha antiga
            # com a mesma chave não pode "consumir" uma reserva nova (achado G1 da auditoria).
            candidatas = [i for i in gravadas.get(k, []) if i >= r.get("n_livro", 0)]
            if candidatas:
                gravadas[k].remove(candidatas[0])
            else:
                abertas.append(r)
        return abertas

    def gasto(self, dia: str | None = None) -> float:
        linhas = self._linhas()
        base = sum(r["custo_usd"] for r in linhas if r.get("status") != "pulado" and (dia is None or r["dia"] == dia))
        extra = sum(r["maximo"] for r in self._reservas_abertas(linhas, self._reservas()) if dia is None or r["dia"] == dia)
        return base + extra

    def reservar(self, maximo: float, dia: str, agente: str = "?", chamada: str = "?") -> None:
        """Atômico entre threads e processos: relê livro e reservas do disco, confere os tetos e GRAVA a reserva (fsync) antes de devolver.
        Se não conseguir gravar, levanta exceção e a chamada paga NÃO acontece (falha fechada)."""
        with self.exclusivo():
            isolar_linha_incompleta(self.livro)
            isolar_linha_incompleta(self._caminho_reservas())      # queda no meio da gravação da reserva não inutiliza a Guarda
            self._verificar_tetos(maximo, dia)
            reg = {"dia": dia, "agente": agente, "chamada": chamada, "maximo": round(maximo, 10), "em": time.time(), "n_livro": len(self._linhas())}
            with self._caminho_reservas().open("a", encoding="utf-8") as f:
                f.write(json.dumps(reg, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())

    def cancelar_reserva(self, agente: str, chamada: str, dia: str) -> None:
        with self.exclusivo():
            with self._caminho_reservas().open("a", encoding="utf-8") as f:
                f.write(json.dumps({"dia": dia, "agente": agente, "chamada": chamada, "cancelar": True, "em": time.time()}) + "\n")
                f.flush()
                os.fsync(f.fileno())

    def _verificar_tetos(self, maximo: float, dia: str) -> None:
        g_total, g_dia = self.gasto(), self.gasto(dia)
        if g_total + maximo > self.teto_avaliacao + 1e-12:
            raise LimiteExcedido(f"teto da avaliação: {g_total:.4f}+{maximo:.4f} > {self.teto_avaliacao}")
        if g_dia + maximo > self.teto_dia_avaliacao + 1e-12:
            raise LimiteExcedido(f"parcela diária da avaliação: {g_dia:.4f}+{maximo:.4f} > {self.teto_dia_avaliacao}")
        if self.producao_hoje_usd + g_dia + maximo + self.margem_dia > self.teto_dia_total + 1e-12:
            raise LimiteExcedido(f"limite diário total: produção {self.producao_hoje_usd:.4f} + avaliação {g_dia:.4f} + reserva > {self.teto_dia_total}")
        if self.producao_mes_usd + g_total + maximo > self.teto_mes_total + 1e-12:
            raise LimiteExcedido(f"limite mensal total: {self.producao_mes_usd:.4f}+{g_total:.4f}+{maximo:.4f} > {self.teto_mes_total}")

    def registrar(self, reg: dict) -> None:
        with self.exclusivo():
            self.livro.parent.mkdir(parents=True, exist_ok=True)
            isolar_linha_incompleta(self.livro)
            linhas = self._linhas()
            reg = {**reg, "prev": linhas[-1]["hash"] if linhas else ""}
            reg["hash"] = hashlib.sha256((reg["prev"] + json.dumps({k: v for k, v in reg.items() if k != "hash"}, ensure_ascii=False, sort_keys=True)).encode()).hexdigest()
            with self.livro.open("a", encoding="utf-8") as f:
                f.write(json.dumps(reg, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
            self._linhas()                                       # incorpora a linha recém-gravada (e qualquer outra acrescentada por outro processo)


def isolar_linha_incompleta(livro: Path) -> bool:
    """Queda de energia no meio da gravação deixa a última linha pela metade (sem quebra de linha). Ela é guardada à parte e retirada,
    para que a execução possa retomar. Linhas completas nunca são tocadas; adulteração continua sendo recusada pela verificação."""
    livro = Path(livro)
    dados = livro.read_bytes() if livro.exists() else b""
    if not dados or dados.endswith(b"\n"):
        return False
    corte = dados.rfind(b"\n") + 1
    try:
        json.loads(dados[corte:])
        return False
    except ValueError:
        pass
    with livro.with_suffix(".incompleta").open("ab") as f:
        f.write(dados[corte:] + b"\n")
    with livro.open("r+b") as f:
        f.truncate(corte)
    return True


def verificar_livro(livro: Path, teto_total: float = 0.84, teto_dia=None) -> dict:
    """`teto_dia`: valor fixo ou função dia -> teto (para exceções autorizadas em dias específicos)."""
    """Integridade do livro de gastos: cadeia de hash, JSON íntegro, sem chamada duplicada, custo recalculado do `usage`, tetos respeitados, só Haiku."""
    problemas, vistos, por_dia, prev = [], {}, {}, ""
    linhas = Path(livro).read_text(encoding="utf-8").splitlines() if Path(livro).exists() else []
    for n, x in enumerate(linhas, 1):
        try:
            r = json.loads(x)
        except ValueError:
            problemas.append(f"linha {n}: JSON inválido"); continue
        esperado = hashlib.sha256((prev + json.dumps({k: v for k, v in r.items() if k != "hash"}, ensure_ascii=False, sort_keys=True)).encode()).hexdigest()
        if r.get("prev") != prev or r.get("hash") != esperado:
            problemas.append(f"linha {n}: cadeia de hash quebrada")
        prev = r.get("hash", "")
        chave = (r.get("agente"), r.get("chamada"))
        if chave in vistos and not (falhou(vistos[chave]) or cortada_no_teto_antigo(vistos[chave]) and r.get("teto", TETO_ANTIGO) > vistos[chave].get("teto", TETO_ANTIGO)):
            problemas.append(f"linha {n}: chamada duplicada {chave}")               # repetição legítima: refazer falha de rede ou resposta cortada
        vistos[chave] = r
        if r.get("modelo") != MODELO:
            problemas.append(f"linha {n}: modelo {r.get('modelo')}")
        if not str(r.get("status", "")).startswith("erro") and abs(r.get("custo_usd", 0) - custo_usd(r.get("entrada", 0), r.get("saida", 0))) > 1e-7:
            problemas.append(f"linha {n}: custo não bate com o usage")
        por_dia[r.get("dia")] = por_dia.get(r.get("dia"), 0) + r.get("custo_usd", 0)
    total = sum(por_dia.values())
    if total > teto_total + 1e-9:
        problemas.append(f"total {total:.4f} > {teto_total}")
    if teto_dia is not None:
        teto = teto_dia if callable(teto_dia) else (lambda _d: teto_dia)
        problemas += [f"dia {d}: {v:.4f} > {teto(d)}" for d, v in por_dia.items() if v > teto(d) + 1e-9]
    return {"linhas": len(linhas), "total_usd": round(total, 6), "por_dia_usd": {d: round(v, 6) for d, v in por_dia.items()}, "ok": not problemas, "problemas": problemas}


def transporte_anthropic(system: str, user: str, modelo: str = MODELO, chave: str | None = None) -> dict:
    chave = chave or os.environ.get("ANTHROPIC_API_KEY")
    if not chave:
        raise ChaveAusente("ANTHROPIC_API_KEY ausente no ambiente de quem executa")
    corpo = {"model": modelo, "max_tokens": MAX_TOKENS, "system": system, "output_config": {"effort": "low"}, "thinking": {"type": "disabled"},
             "messages": [{"role": "user", "content": user}]}
    req = urllib.request.Request(URL, data=json.dumps(corpo).encode(), headers={"x-api-key": chave, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read())
    return {"texto": "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text"), "entrada": d["usage"]["input_tokens"], "saida": d["usage"]["output_tokens"],
            "stop": d.get("stop_reason")}


def transporte_com_chave(chave: str):
    """Transporte que guarda a chave só em memória (fechamento): não toca em variável de ambiente, arquivo nem log."""
    return lambda system, user: transporte_anthropic(system, user, chave=chave)


def cortada_no_teto_antigo(r: dict) -> bool:
    """Resposta cortada por um teto menor que o atual: é refeita (a original permanece no livro)."""
    return r.get("status") == "max_tokens" and r.get("teto", TETO_ANTIGO) < MAX_TOKENS


def falhou(r: dict) -> bool:
    """Erro de rede/HTTP: não há resposta do modelo. A linha (e a reserva de custo) permanece no livro, mas a chamada é refeita."""
    return str(r.get("status", "")).startswith("erro")


def concluidas(linhas) -> set:
    return {(r["agente"], r["chamada"]) for r in linhas if r.get("status") != "pulado" and not cortada_no_teto_antigo(r) and not falhou(r)}


def ordem_de_coleta(itens, linhas):
    """1º os itens com resposta cortada a refazer; depois o restante INTERCALANDO as dimensões (item 0 de cada uma, item 1 de cada uma, ...),
    para que qualquer parada por orçamento deixe amostra de todas. Só muda a ordem: itens e critérios são os congelados."""
    feitas = concluidas(linhas)
    pendente_refazer = {r["item"] for r in linhas if cortada_no_teto_antigo(r) and (r["agente"], r["chamada"]) not in feitas}
    return sorted(itens, key=lambda i: (i.id not in pendente_refazer, int(i.id.rsplit("-", 1)[1])))


def executar(itens, guarda: Guarda, transporte, dia, agentes=AGENTES_IA, modelo: str = MODELO, relogio=time.monotonic, progresso=None, esperar=time.sleep) -> dict:
    """Ordem item-major (todos os agentes respondem ao mesmo item antes do próximo) ⇒ parada por orçamento deixa amostra balanceada."""
    if modelo != MODELO:
        raise ModeloProibido(f"somente {MODELO} é autorizado (pedido: {modelo})")
    precos(modelo)
    feitos = concluidas(guarda._linhas())
    itens = ordem_de_coleta(itens, guarda._linhas())
    n = 0
    falhas_seguidas = 0
    parou = None
    dia0 = dia() if callable(dia) else dia                       # `dia` pode ser uma função (relógio UTC): a virada de dia invalida o consumo informado da produção
    for it in itens:
        prompts = [("a", it.prompt)] + ([("b", it.prompt_b)] if it.prompt_b else [])
        for ag in agentes:
            sistema = prompt_do_papel(ag)
            for sufixo, user in prompts:
                chamada = f"{it.id}:{sufixo}"
                if (ag, chamada) in feitos:
                    continue
                agora_dia = dia() if callable(dia) else dia
                if agora_dia != dia0:
                    return {"chamadas_nesta_execucao": n, "parou_por": f"virada de dia UTC ({dia0} -> {agora_dia}): o consumo da produção informado deixou de valer; informe os novos valores e retome",
                            "gasto_total_usd": round(guarda.gasto(), 6), "gasto_dia_usd": round(guarda.gasto(dia0), 6)}
                maximo_reservado = estimar_maximo(sistema, user)
                try:
                    guarda.reservar(maximo_reservado, dia0, ag, chamada)
                except LimiteExcedido as e:
                    parou = str(e)
                    return {"chamadas_nesta_execucao": n, "parou_por": parou, "gasto_total_usd": round(guarda.gasto(), 6), "gasto_dia_usd": round(guarda.gasto(dia0), 6)}
                t0 = relogio()
                try:
                    r = transporte(sistema, user)
                    status = "ok" if r.get("stop") != "max_tokens" else "max_tokens"
                    reg = {"dia": dia0, "agente": ag, "chamada": chamada, "item": it.id, "modelo": modelo, "teto": MAX_TOKENS, "status": status, "texto": r["texto"], "entrada": r["entrada"], "saida": r["saida"],
                           "custo_usd": round(custo_usd(r["entrada"], r["saida"], modelo), 8), "latencia_s": round(relogio() - t0, 3), "stop": r.get("stop")}
                except ChaveAusente:
                    guarda.cancelar_reserva(ag, chamada, dia0)       # nada saiu para a rede: a reserva é devolvida
                    raise
                except Exception as e:  # noqa: BLE001 — falha de rede/HTTP: pode ter sido cobrada; reserva o máximo no livro por prudência
                    reg = {"dia": dia0, "agente": ag, "chamada": chamada, "item": it.id, "modelo": modelo, "teto": MAX_TOKENS, "status": f"erro:{type(e).__name__}", "texto": "", "entrada": 0, "saida": 0,
                           "custo_usd": round(estimar_maximo(sistema, user), 8), "latencia_s": round(relogio() - t0, 3), "stop": None}
                guarda.registrar(reg)
                n += 1
                if reg["custo_usd"] > maximo_reservado + 1e-12:     # o provedor cobrou mais que o máximo reservado: custo real fica no livro e a execução PARA
                    return {"chamadas_nesta_execucao": n, "parou_por": f"cobrança acima do máximo reservado ({reg['custo_usd']:.6f} > {maximo_reservado:.6f}) em {ag} {chamada}: execução interrompida",
                            "gasto_total_usd": round(guarda.gasto(), 6), "gasto_dia_usd": round(guarda.gasto(dia0), 6)}
                if progresso:
                    progresso(n, ag, chamada, reg)
                falhas_seguidas = falhas_seguidas + 1 if falhou(reg) else 0
                if falhas_seguidas >= MAX_FALHAS_SEGUIDAS:
                    return {"chamadas_nesta_execucao": n, "parou_por": f"{falhas_seguidas} falhas seguidas ({reg['status']}): verifique a internet e a chave e rode de novo",
                            "gasto_total_usd": round(guarda.gasto(), 6), "gasto_dia_usd": round(guarda.gasto(dia0), 6)}
                if falhas_seguidas:
                    esperar(PAUSAS_S[min(falhas_seguidas, len(PAUSAS_S)) - 1])
    return {"chamadas_nesta_execucao": n, "parou_por": parou, "gasto_total_usd": round(guarda.gasto(), 6), "gasto_dia_usd": round(guarda.gasto(dia0), 6)}
