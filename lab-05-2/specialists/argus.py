"""ARGUS (27) — Integridade de dados. Quant Research Lab, Fase 05.2.

Missão (AGENT_AUDIT.md §6.3): auditar continuamente a integridade de
todos os dados que alimentam decisões: candles, quotes, livro, notícias,
social, on-chain, macro.

Verificações sobre candles: lacunas (open_time fora do passo esperado),
duplicados (mesmo open_time), outliers (variação ou volume extremos),
timestamps fora de ordem, preços não positivos, campos ausentes.
Verificações sobre quotes: idade (staleness), preço não positivo.

Vereditos por fonte: "integra" / "degradada" / "inutilizavel".
Guardrail: sem dados íntegros, recomenda WAIT/HALT — nunca interpola
silenciosamente; qualquer correção é registada como dado derivado.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field

VERDICTS = ("integra", "degradada", "inutilizavel")


@dataclass
class Issue:
    kind: str  # gap | duplicate | outlier | out_of_order | invalid | stale | missing_field
    severity: str  # info | warning | critical
    detail: str
    index: int | None = None


@dataclass
class IntegrityReport:
    source: str
    verdict: str
    issues: list[Issue] = field(default_factory=list)
    coverage_pct: float = 100.0
    n_checked: int = 0
    n_gaps: int = 0
    n_duplicates: int = 0
    n_outliers: int = 0
    recommendation: str = "WAIT"


def _verdict_from(issues: list[Issue], coverage_pct: float) -> str:
    critical = sum(1 for i in issues if i.severity == "critical")
    warnings = sum(1 for i in issues if i.severity == "warning")
    if critical > 0 or coverage_pct < 50.0:
        return "inutilizavel"
    if warnings > 0 or coverage_pct < 95.0:
        return "degradada"
    return "integra"


def audit_candles(candles: list[dict], step_ms: int,
                  source: str = "binance_spot",
                  outlier_z: float = 5.0) -> IntegrityReport:
    """Audita uma série de candles.

    Cada candle: dict com ``open_time`` (ms, int), ``open``, ``high``,
    ``low``, ``close`` (floats > 0) e ``volume`` (float >= 0).
    ``step_ms``: passo esperado entre candles (ex.: 3_600_000 para 1h).
    """
    if not isinstance(candles, list) or not candles:
        raise ValueError("candles deve ser uma lista não vazia")
    if not isinstance(step_ms, int) or step_ms <= 0:
        raise ValueError("step_ms deve ser um inteiro positivo")
    if outlier_z <= 0:
        raise ValueError("outlier_z deve ser > 0")

    issues: list[Issue] = []
    required = ("open_time", "open", "high", "low", "close", "volume")
    seen_times: dict[int, int] = {}
    n_gaps = n_dup = n_out = 0

    closes: list[float] = []
    for idx, c in enumerate(candles):
        if not isinstance(c, dict):
            raise ValueError(f"candle {idx} deve ser um dict")
        for f in required:
            if f not in c:
                issues.append(Issue("missing_field", "critical",
                                    f"candle {idx} sem campo {f!r}", idx))
        if any(f not in c for f in required):
            continue
        ot = c["open_time"]
        if not isinstance(ot, int):
            issues.append(Issue("invalid", "critical",
                                f"candle {idx}: open_time não é inteiro", idx))
            continue
        if ot in seen_times:
            n_dup += 1
            issues.append(Issue("duplicate", "critical",
                                f"open_time {ot} duplicado (índices "
                                f"{seen_times[ot]} e {idx})", idx))
        else:
            seen_times[ot] = idx
        for f in ("open", "high", "low", "close"):
            v = c[f]
            if not isinstance(v, (int, float)) or isinstance(v, bool) \
                    or v <= 0 or (isinstance(v, float) and not math.isfinite(v)):
                issues.append(Issue("invalid", "critical",
                                    f"candle {idx}: {f}={v!r} inválido", idx))
        if c["low"] > c["high"]:
            issues.append(Issue("invalid", "warning",
                                f"candle {idx}: low > high", idx))
        if isinstance(c.get("close"), (int, float)):
            closes.append(float(c["close"]))

    times = sorted(seen_times)
    for a, b in zip(times, times[1:]):
        if b < a + step_ms:
            issues.append(Issue("out_of_order", "critical",
                                f"open_time fora de ordem/intervalo: {a} -> {b}"))
        elif b > a + step_ms:
            missing = (b - a) // step_ms - 1
            n_gaps += missing
            issues.append(Issue("gap", "warning",
                                f"lacuna de {missing} candle(s) entre {a} e {b}"))

    # Outliers: retorno log fora de outlier_z desvios-padrão.
    if len(closes) >= 10:
        rets = [math.log(closes[i + 1] / closes[i])
                for i in range(len(closes) - 1) if closes[i] > 0]
        if len(rets) >= 5:
            sd = statistics.pstdev(rets)
            mean = statistics.fmean(rets)
            if sd > 0:
                for i, r in enumerate(rets):
                    if abs(r - mean) > outlier_z * sd:
                        n_out += 1
                        issues.append(Issue(
                            "outlier", "warning",
                            f"retorno {r:+.2%} no candle {i + 1} a "
                            f"{abs(r - mean) / sd:.1f} desvios da média", i + 1))

    n_checked = len(candles)
    expected = 0
    if times:
        expected = (times[-1] - times[0]) // step_ms + 1
    coverage = (len(times) / expected * 100.0) if expected else 0.0
    verdict = _verdict_from(issues, coverage)
    recommendation = {
        "integra": "OK — dados íntegros; decisão pode prosseguir.",
        "degradada": "WAIT — dados degradados; operar só com confirmação independente.",
        "inutilizavel": "HALT — dados inutilizáveis; não decidir sobre estes dados.",
    }[verdict]
    return IntegrityReport(
        source=source, verdict=verdict, issues=issues,
        coverage_pct=round(coverage, 2), n_checked=n_checked,
        n_gaps=n_gaps, n_duplicates=n_dup, n_outliers=n_out,
        recommendation=recommendation,
    )


def audit_quotes(quotes: list[dict], max_age_seconds: float = 60.0,
                 now_ts: float | None = None,
                 source: str = "binance_ticker") -> IntegrityReport:
    """Audita cotações: idade (staleness) e validade do preço.

    Cada quote: dict com ``price`` (float > 0) e ``observed_at``
    (timestamp em segundos). ``now_ts``: instante de referência; se
    omitido, usa a maior ``observed_at`` da lista (sem relógio externo).
    """
    if not isinstance(quotes, list) or not quotes:
        raise ValueError("quotes deve ser uma lista não vazia")
    if max_age_seconds <= 0:
        raise ValueError("max_age_seconds deve ser > 0")
    issues: list[Issue] = []
    if now_ts is None:
        observed = [q.get("observed_at") for q in quotes
                    if isinstance(q.get("observed_at"), (int, float))]
        now_ts = max(observed) if observed else 0.0
    for idx, q in enumerate(quotes):
        if not isinstance(q, dict):
            raise ValueError(f"quote {idx} deve ser um dict")
        if "price" not in q or "observed_at" not in q:
            issues.append(Issue("missing_field", "critical",
                                f"quote {idx} sem price/observed_at", idx))
            continue
        price, obs = q["price"], q["observed_at"]
        if not isinstance(price, (int, float)) or price <= 0:
            issues.append(Issue("invalid", "critical",
                                f"quote {idx}: price={price!r} inválido", idx))
        age = now_ts - obs
        if age < -5:
            issues.append(Issue("stale", "critical",
                                f"quote {idx} no futuro ({age:.0f}s)", idx))
        elif age > max_age_seconds:
            issues.append(Issue("stale", "critical",
                                f"quote {idx} desatualizada: idade {age:.0f}s "
                                f"> {max_age_seconds:.0f}s", idx))
    verdict = _verdict_from(issues, 100.0 if not issues else 0.0)
    recommendation = {
        "integra": "OK — cotações íntegras.",
        "degradada": "WAIT — cotações degradadas.",
        "inutilizavel": "HALT — cotações inutilizáveis; não decidir.",
    }[verdict]
    return IntegrityReport(source=source, verdict=verdict, issues=issues,
                           coverage_pct=100.0 if not issues else 0.0,
                           n_checked=len(quotes),
                           recommendation=recommendation)
