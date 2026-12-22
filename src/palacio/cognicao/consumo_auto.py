"""M6 (experimental): consumo de IA lido AUTOMATICAMENTE, sem digitação manual dos gastos da produção.

Fontes injetáveis, somente leitura. `GuardaAuto` relê a fonte DENTRO da trava exclusiva de cada reserva e soma produção + avaliação contra os tetos
duros US$ 0,50/dia e US$ 5,00/mês (UTC). Se o consumo não puder ser determinado com segurança, levanta `ConsumoIndeterminado` (subclasse de
`LimiteExcedido`): a chamada paga NÃO acontece (falha fechada), com motivo explícito. Nenhuma rede, nenhuma chamada paga, nenhum dado escrito na fonte."""
import json
import math
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Protocol

from palacio.cognicao.pago_t import Guarda, LimiteExcedido

TETO_DURO_DIA_USD = 0.50
TETO_DURO_MES_USD = 5.0
TOLERANCIA_RELOGIO_S = 60.0          # diferença aceita entre o relógio e o `at` mais recente da fonte
MAX_IDADE_LEITURA_S = 300.0          # leitura mais velha que isto não vale (fonte em cache/instantâneo)
COLUNAS_OBRIGATORIAS = ("id", "at", "day", "cost_usd", "status")
_RE_DIA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ConsumoIndeterminado(LimiteExcedido):
    """O consumo não pôde ser determinado com segurança: novas chamadas pagas ficam bloqueadas."""


@dataclass(frozen=True)
class Linha:
    id: int
    at: datetime          # UTC com fuso
    dia: str              # YYYY-MM-DD (UTC)
    custo_usd: float
    status: str


@dataclass(frozen=True)
class Leitura:
    linhas: tuple[Linha, ...]
    lida_em: datetime     # quando a FONTE obteve os dados (UTC com fuso)


class FonteConsumo(Protocol):
    def ler(self) -> Leitura: ...


def agora_utc() -> datetime:
    return datetime.now(timezone.utc)


def _parse_at(v) -> datetime:
    if not isinstance(v, str):
        raise ConsumoIndeterminado(f"campo 'at' inválido: {type(v).__name__}")
    try:
        d = datetime.fromisoformat(v)
    except ValueError:
        raise ConsumoIndeterminado("campo 'at' ilegível") from None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)      # ai_calls grava sem fuso (é UTC)


def _linha_valida(id_, at, dia, custo, status) -> Linha:
    """Qualquer linha corrompida invalida a leitura inteira: ignorar uma linha poderia subestimar o consumo."""
    if isinstance(id_, bool) or not isinstance(id_, int):
        raise ConsumoIndeterminado("linha corrompida: id não inteiro")
    d = _parse_at(at).astimezone(timezone.utc)
    if not isinstance(dia, str) or not _RE_DIA.match(dia):
        raise ConsumoIndeterminado(f"linha {id_} corrompida: dia inválido")
    if isinstance(custo, bool) or not isinstance(custo, (int, float)) or not math.isfinite(custo) or custo < 0:
        raise ConsumoIndeterminado(f"linha {id_} corrompida: custo inválido")
    if dia != d.date().isoformat():
        raise ConsumoIndeterminado(f"linha {id_} inconsistente: day diverge de at (UTC)")
    if not isinstance(status, str):
        raise ConsumoIndeterminado(f"linha {id_} corrompida: status inválido")
    return Linha(id_, d, dia, float(custo), status)


class FonteSqlite:
    """Leitor SOMENTE LEITURA da tabela `ai_calls` do banco da produção (SQLite). Abre com `mode=ro`: não cria, não escreve, não migra.
    Esquema inesperado, arquivo ausente/ilegível ou linha corrompida => ConsumoIndeterminado. (PostgreSQL real: NÃO verificado nesta missão.)"""

    def __init__(self, caminho, relogio: Callable[[], datetime] = agora_utc):
        self.caminho, self.relogio = Path(caminho), relogio

    def ler(self) -> Leitura:
        if not self.caminho.is_file():
            raise ConsumoIndeterminado("fonte de consumo ausente")
        try:
            con = sqlite3.connect(f"file:{self.caminho.as_posix()}?mode=ro", uri=True, timeout=5)
        except sqlite3.Error:
            raise ConsumoIndeterminado("fonte de consumo ilegível") from None
        try:
            con.execute("PRAGMA query_only=ON")
            cols = {r[1] for r in con.execute("PRAGMA table_info(ai_calls)")}
            faltam = [c for c in COLUNAS_OBRIGATORIAS if c not in cols]
            if not cols or faltam:
                raise ConsumoIndeterminado(f"esquema inesperado em ai_calls (faltam: {', '.join(faltam) or 'tabela'})")
            rows = con.execute("SELECT id, at, day, cost_usd, status FROM ai_calls ORDER BY id").fetchall()
        except sqlite3.Error as e:
            raise ConsumoIndeterminado(f"fonte de consumo ilegível ({type(e).__name__})") from None
        finally:
            con.close()
        return Leitura(tuple(_linha_valida(*r) for r in rows), self.relogio())


class FonteLivroJsonl:
    """Leitor somente leitura de um livro .jsonl (cadeia de hash do `pago_t`): linha parcial, JSON ilegível ou cadeia quebrada => indeterminado.
    Não isola nem trunca nada (somente leitura); a recuperação é de quem escreve."""

    def __init__(self, caminho, relogio: Callable[[], datetime] = agora_utc):
        self.caminho, self.relogio = Path(caminho), relogio

    def ler(self) -> Leitura:
        import hashlib
        if not self.caminho.is_file():
            raise ConsumoIndeterminado("livro de consumo ausente")
        dados = self.caminho.read_bytes()
        if dados and not dados.endswith(b"\n"):
            raise ConsumoIndeterminado("livro com linha parcial (gravação interrompida): consumo indeterminado")
        out, prev = [], ""
        for n, x in enumerate(dados.decode("utf-8", "replace").splitlines(), 1):
            try:
                r = json.loads(x)
                esperado = hashlib.sha256((prev + json.dumps({k: v for k, v in r.items() if k != "hash"}, ensure_ascii=False, sort_keys=True)).encode()).hexdigest()
                if r.get("prev") != prev or r.get("hash") != esperado:
                    raise ConsumoIndeterminado(f"livro: cadeia quebrada na linha {n}")
                prev = r["hash"]
                at = r.get("at") or f"{r['dia']}T00:00:00+00:00"
                out.append(_linha_valida(n, at, r["dia"], r["custo_usd"], str(r.get("status", ""))))
            except ConsumoIndeterminado:
                raise
            except (ValueError, KeyError, TypeError, AttributeError):
                raise ConsumoIndeterminado(f"livro: linha {n} corrompida") from None
        return Leitura(tuple(out), self.relogio())


def totais(leitura: Leitura, agora: datetime) -> tuple[float, float]:
    """(consumo do dia UTC, consumo do mês UTC). Linhas 'reservada' contam pelo custo reservado (máximo): nunca se esquece dinheiro possível."""
    dia, mes = agora.date().isoformat(), agora.date().isoformat()[:7]
    hoje = sum(r.custo_usd for r in leitura.linhas if r.dia == dia)
    no_mes = sum(r.custo_usd for r in leitura.linhas if r.dia[:7] == mes)
    return hoje, no_mes


@dataclass
class GuardaAuto(Guarda):
    """`Guarda` cujo consumo da produção vem da fonte (nunca digitado). Os tetos duros não podem ser elevados."""
    producao_hoje_usd: float = 0.0           # sobrescritos a cada reserva a partir da fonte
    producao_mes_usd: float = 0.0
    fonte: object = None
    relogio: Callable[[], datetime] = agora_utc
    max_idade_leitura_s: float = MAX_IDADE_LEITURA_S
    tolerancia_relogio_s: float = TOLERANCIA_RELOGIO_S

    def __post_init__(self):
        if self.fonte is None:
            raise ConsumoIndeterminado("sem fonte de consumo: chamadas pagas bloqueadas")
        if self.teto_dia_total > TETO_DURO_DIA_USD + 1e-12 or self.teto_mes_total > TETO_DURO_MES_USD + 1e-12:
            raise ValueError("os tetos duros (US$ 0,50/dia e US$ 5,00/mês) não podem ser aumentados")

    def _caminho_marca(self) -> Path:
        return self.livro.with_suffix(".consumo_marca")

    def _marca(self, agora: datetime, max_id: int) -> None:
        """Marca persistida (sob a trava, vale entre processos): relógio que volta e tabela truncada (id máximo regride) são detectados."""
        arq = self._caminho_marca()
        antes = {}
        if arq.exists():
            try:
                antes = json.loads(arq.read_text(encoding="utf-8"))
                t0, id0 = float(antes["ts"]), int(antes["max_id"])
            except (ValueError, KeyError, TypeError):
                raise ConsumoIndeterminado("marca de consumo corrompida") from None
            if agora.timestamp() < t0 - self.tolerancia_relogio_s:
                raise ConsumoIndeterminado("relógio inconsistente: voltou em relação à última leitura registrada")
            if max_id < id0:
                raise ConsumoIndeterminado("fonte regrediu (id máximo menor que o já observado): linhas removidas?")
            agora_ts, max_id = max(agora.timestamp(), t0), max(max_id, id0)
        else:
            agora_ts = agora.timestamp()
        tmp = arq.with_suffix(".consumo_marca.tmp")
        tmp.write_text(json.dumps({"ts": agora_ts, "max_id": max_id}), encoding="utf-8")
        tmp.replace(arq)

    def _verificar_tetos(self, maximo: float, dia: str) -> None:
        try:
            agora = self.relogio().astimezone(timezone.utc)
            if dia != agora.date().isoformat():
                raise ConsumoIndeterminado(f"dia informado ({dia}) diverge do dia UTC do relógio ({agora.date().isoformat()})")
            leitura = self.fonte.ler()
            if not isinstance(leitura, Leitura):
                raise ConsumoIndeterminado("fonte devolveu leitura inválida")
            if abs((agora - leitura.lida_em).total_seconds()) > self.max_idade_leitura_s:
                raise ConsumoIndeterminado("leitura obsoleta ou com relógio da fonte inconsistente")
            if leitura.linhas and max(r.at for r in leitura.linhas) > agora + timedelta(seconds=self.tolerancia_relogio_s):
                raise ConsumoIndeterminado("relógio inconsistente: há consumo registrado no futuro")
            self._marca(agora, max((r.id for r in leitura.linhas), default=0))
            self.producao_hoje_usd, self.producao_mes_usd = totais(leitura, agora)
        except ConsumoIndeterminado:
            raise
        except Exception as e:  # noqa: BLE001 — qualquer falha inesperada = indeterminado = bloqueio
            raise ConsumoIndeterminado(f"consumo indeterminado ({type(e).__name__})") from None
        if not (math.isfinite(self.producao_hoje_usd) and math.isfinite(self.producao_mes_usd)):
            raise ConsumoIndeterminado("consumo não finito")
        super()._verificar_tetos(maximo, dia)


def consumo_atual(fonte: FonteConsumo, relogio: Callable[[], datetime] = agora_utc) -> dict:
    """Consulta (sem reservar nada) para painéis/relatórios: devolve o consumo ou o motivo de bloqueio."""
    agora = relogio().astimezone(timezone.utc)
    try:
        leitura = fonte.ler()
        if abs((agora - leitura.lida_em).total_seconds()) > MAX_IDADE_LEITURA_S:
            raise ConsumoIndeterminado("leitura obsoleta")
        h, m = totais(leitura, agora)
        return {"determinado": True, "dia": agora.date().isoformat(), "dia_usd": round(h, 8), "mes_usd": round(m, 8),
                "folga_dia_usd": round(TETO_DURO_DIA_USD - h, 8), "folga_mes_usd": round(TETO_DURO_MES_USD - m, 8)}
    except ConsumoIndeterminado as e:
        return {"determinado": False, "bloqueado": True, "motivo": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"determinado": False, "bloqueado": True, "motivo": f"consumo indeterminado ({type(e).__name__})"}

