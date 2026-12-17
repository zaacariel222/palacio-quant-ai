"""Conselho experimental Mega Brain (Fase 24-M). Só simulação: a conclusão NUNCA vai para o executor financeiro.

Usa os cálculos dos agentes existentes (TREND, VISION, VOLUME, EINSTEIN, LEVELS, NEURAL, MULTIVERSE, SENTINEL,
GUARDIAN) como EVIDÊNCIAS estruturadas, agrupadas por FAMÍLIA de informação. Agentes que olham para a mesma coisa
(ex.: duas médias móveis) contam como UMA voz: é o antídoto contra consenso artificial.

Regra de conclusão (PRÉ-REGISTRADA em docs/fase-24m/VALIDACAO.md antes de qualquer execução; não foi ajustada):
- hipótese só existe quando o TREND está em alta (origem); sem hipótese, o conselho não se reúne;
- veto de proteção (SENTINEL com problema nos dados ou GUARDIAN no limite de queda) => ABSTER;
- erro conhecido na memória (>= 10 casos resolvidos da mesma assinatura com acerto <= 40%) => argumento contrário;
- APOIAR somente com >= 3 famílias independentes a favor e NENHUMA contra; qualquer outra situação => ABSTER.
O conselho só pode apoiar ou se abster sobre uma entrada que a regra oficial já faria: ele não cria operações.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

from palacio.orchestrator import analysts as A
from palacio.quant.indicators import macd, rsi, sma
from palacio.quant.monte_carlo import market_scenarios
from palacio.quant.neural import MIN_CANDLES, logistic_baseline

VERSAO = "mega-brain-24m-v1"
REGRA = {"min_familias_a_favor": 3, "max_familias_contra": 0, "memoria_min_casos": 10, "memoria_acerto_max": 0.4,
         "rsi_sobrecompra": 70, "rsi_sobrevenda": 30, "t_critico": 1.96, "prob_neutra": [0.45, 0.55],
         "custo_ida_volta_pct": 0.30, "horizonte_h": 24}


@dataclass
class Evidencia:
    familia: str
    agente: str
    direcao: int                 # +1 a favor da alta, -1 contra, 0 neutra/inconclusiva
    valor: float | None
    descricao: str
    disponivel: bool = True


@dataclass
class Ata:
    ativo: str
    instante: str
    hipotese: str | None
    conclusao: str               # "APOIAR", "ABSTER" ou "SEM_HIPOTESE"
    a_favor: list[str] = field(default_factory=list)
    contra: list[str] = field(default_factory=list)
    contradicoes: list[str] = field(default_factory=list)
    ausentes: list[str] = field(default_factory=list)
    consenso_artificial: bool = False
    incerteza: float = 1.0
    vetos: list[str] = field(default_factory=list)
    evidencias: list[dict] = field(default_factory=list)
    assinatura: str = ""
    versao: str = VERSAO
    auditoria: str = ""


def _dir(x: float | None, pos: float, neg: float) -> int:
    if x is None:
        return 0
    return 1 if x >= pos else -1 if x <= neg else 0


def evidencias(ctx, pesadas: bool = True) -> list[Evidencia]:
    closes = [c.close for c in ctx.candles]
    ev: list[Evidencia] = []
    f, s, l = sma(closes, 10), sma(closes, 30), sma(closes, 100)
    ev.append(Evidencia("medias", "TREND", 0 if s is None else (1 if f > s else -1 if f < s else 0), None,
                        "SMA10 x SMA30", s is not None))
    ev.append(Evidencia("medias", "TREND", 0 if l is None else (1 if closes[-1] >= l else -1), None,
                        "preço x SMA100", l is not None))
    h, r = macd(closes), rsi(closes)
    ev.append(Evidencia("momento", "VISION", 0 if not h else (1 if h["histogram"] > 0 else -1),
                        h["histogram"] if h else None, "histograma MACD", bool(h)))
    ev.append(Evidencia("momento", "VISION", 0 if r is None else (-1 if r >= REGRA["rsi_sobrecompra"] else
                        1 if r <= REGRA["rsi_sobrevenda"] else 0), r, "RSI (extremos)", r is not None))
    media_vol = sma([c.volume for c in ctx.candles[:-1]], 20)
    razao = ctx.candles[-1].volume / media_vol if media_vol else None
    ev.append(Evidencia("volume", "VOLUME", 0 if razao is None else (1 if razao >= 1 else -1), razao,
                        "volume / média de 20", razao is not None))
    ret = [b / a - 1 for a, b in zip(closes, closes[1:])]
    t = None
    if len(ret) >= 30:
        m = sum(ret) / len(ret)
        dp = (sum((x - m) ** 2 for x in ret) / (len(ret) - 1)) ** 0.5
        t = m / (dp / len(ret) ** 0.5) if dp else None
    ev.append(Evidencia("estatistica", "EINSTEIN", _dir(t, REGRA["t_critico"], -REGRA["t_critico"]), t,
                        "t do retorno médio", t is not None))
    if len(ctx.candles) >= 21:
        janela = ctx.candles[-21:-1]
        alto, baixo = max(c.high for c in janela), min(c.low for c in janela)
        d = 1 if closes[-1] > alto else -1 if closes[-1] < baixo else 0
        ev.append(Evidencia("niveis", "LEVELS", d, None, "rompimento / perda de suporte / faixa", True))
    else:
        ev.append(Evidencia("niveis", "LEVELS", 0, None, "histórico curto", False))
    if pesadas:
        lo, hi = REGRA["prob_neutra"]
        if len(closes) >= MIN_CANDLES:
            n = logistic_baseline(closes)
            credencial = n["test_accuracy"] > n["majority_baseline_accuracy"]
            p = n["next_up_probability"]
            ev.append(Evidencia("aprendizado", "NEURAL", _dir(p, hi, lo) if credencial else 0, p,
                                "prob. de alta (só conta se supera a taxa base)", credencial))
        else:
            ev.append(Evidencia("aprendizado", "NEURAL", 0, None, "histórico curto", False))
        if len(closes) >= 50:
            sc = market_scenarios(closes)
            q = sc["probability_of_loss"]
            ev.append(Evidencia("cenarios", "MULTIVERSE", 0 if q is None else (1 if q < lo else -1 if q > hi else 0),
                                q, "prob. de queda em 24 candles", True))
        else:
            ev.append(Evidencia("cenarios", "MULTIVERSE", 0, None, "histórico curto", False))
    return ev


def _familias(ev: list[Evidencia]) -> tuple[dict[str, int], list[str]]:
    """Uma direção por família; discordância interna vira contradição e a família fica neutra."""
    out, contradicoes = {}, []
    for fam in dict.fromkeys(e.familia for e in ev):
        dirs = {e.direcao for e in ev if e.familia == fam and e.disponivel and e.direcao}
        if dirs == {1, -1}:
            contradicoes.append(f"{fam}: evidências internas opostas")
            out[fam] = 0
        else:
            out[fam] = dirs.pop() if dirs else 0
    return out, contradicoes


def _vetos(ctx, vigias) -> list[str]:
    """Objeções dos vigias independentes. Vigia que falha vira veto (falha fechada), nunca silêncio."""
    out: list[str] = []
    for v in vigias or (A.sentinel, A.guardian):
        try:
            out.extend(v(ctx).objections)
        except Exception as exc:  # noqa: BLE001
            out.append(f"{v.__name__.upper()} indisponível ({type(exc).__name__})")
    return out


def deliberar(ctx, memoria=None, pesadas: bool = True, vigias=None) -> Ata:
    instante = ctx.now.isoformat()
    trend = A.trend(ctx)
    if trend.status != "ok" or str(trend.signal) != "BUY":
        return Ata(ctx.symbol, instante, None, "SEM_HIPOTESE")
    hipotese = (f"{ctx.symbol} sobe mais que o custo de {REGRA['custo_ida_volta_pct']}% em "
                f"{REGRA['horizonte_h']} h (origem: TREND em alta)")
    ev = evidencias(ctx, pesadas)
    fam, contradicoes = _familias(ev)
    origem = fam.pop("medias", 0)
    if origem == 0:
        contradicoes.append("medias: SMA10>SMA30 mas preço abaixo da SMA100 (tendência curta contra a longa)")
    a_favor = [f for f, d in fam.items() if d > 0]
    contra = [f for f, d in fam.items() if d < 0]
    ausentes = [f"{e.familia}/{e.agente}: {e.descricao}" for e in ev if not e.disponivel]
    neutras = [f for f, d in fam.items() if d == 0]
    agentes_a_favor = [e for e in ev if e.direcao > 0 and e.disponivel and e.familia != "medias"]
    consenso_artificial = len(agentes_a_favor) >= 2 * max(1, len(a_favor))
    vetos = _vetos(ctx, vigias)
    assinatura = "|".join(f"{f}{'+' if d > 0 else '-' if d < 0 else '0'}" for f, d in sorted(fam.items()))
    if memoria is not None:
        try:
            erro = memoria.erros_conhecidos(ctx.now, assinatura, REGRA["memoria_min_casos"], REGRA["memoria_acerto_max"])
        except Exception as exc:  # noqa: BLE001  memória indisponível: falha fechada (abstém-se), nunca apoia às cegas
            erro = None
            contra.append(f"memoria: indisponível ({type(exc).__name__}); sem histórico de erros não se apoia")
        if erro:
            contra.append(f"memoria: erro conhecido ({erro['casos']} casos, acerto {erro['acerto']:.0%})")
    informativas = len(a_favor) + len(contra)
    incerteza = round(1 - abs(len(a_favor) - len(contra)) / max(1, informativas + len(neutras)), 3)
    apoia = (not vetos and len(a_favor) >= REGRA["min_familias_a_favor"]
             and len(contra) <= REGRA["max_familias_contra"])
    ata = Ata(ctx.symbol, instante, hipotese, "APOIAR" if apoia else "ABSTER", a_favor, contra, contradicoes,
              ausentes + [f"{f}: inconclusiva" for f in neutras], consenso_artificial, incerteza, vetos,
              [asdict(e) for e in ev], assinatura)
    ata.auditoria = hashlib.sha256(json.dumps(asdict(ata), sort_keys=True, default=str).encode()).hexdigest()
    return ata
