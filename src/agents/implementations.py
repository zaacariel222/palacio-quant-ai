"""Implementações dos 24 agentes.

Princípio: agentes de cálculo usam código determinístico; agentes de
interpretação organizam evidências verificáveis. Nenhum agente inventa
dados — ausência de dado vira `missing_data` explícito no relatório.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from core.agent_base import AgentBase, AgentContext
from core.schemas import ConfidenceLevel, InformationType
from quantitative import (
    correlation,
    ema_crossover_backtest,
    monte_carlo_paths,
    regime_by_volatility,
    returns_stats,
    significance_of_mean_return,
)
from quantitative.indicators import ema, fibonacci_retracement, macd, rsi, support_resistance, volume_profile


def _frame(ctx: AgentContext) -> pd.DataFrame | None:
    return ctx.data.get("frame")


def _ind(ctx: AgentContext) -> dict:
    return ctx.data.get("indicators", {})


# ---------------------------------------------------------------- Departamento 01
class AtlasAgent(AgentBase):
    def analyze(self, context: AgentContext):
        watchlist: dict = context.data.get("watchlist", {})
        tickers: dict = context.data.get("tickers", {})
        if not watchlist:
            return self.report(context, "Sem watchlist no ciclo; nenhum ativo para ranquear.",
                               missing_data=["watchlist de ativos"], confidence=ConfidenceLevel.LOW)
        ranked = []
        for symbol, ind in watchlist.items():
            vol = ind.get("volatility_pct") or 0.0
            rsi_v = ind.get("rsi_14") or 50.0
            change = abs(tickers.get(symbol, {}).get("price_change_pct_24h", 0.0))
            score = min(vol / 5.0, 1.0) * 0.4 + abs(rsi_v - 50) / 50 * 0.3 + min(change / 10.0, 1.0) * 0.3
            ranked.append({"symbol": symbol, "attention_score": round(score, 3),
                           "volatility_pct": vol, "rsi_14": rsi_v,
                           "price_change_pct_24h": tickers.get(symbol, {}).get("price_change_pct_24h"),
                           "quote_volume_24h": tickers.get(symbol, {}).get("quote_volume_24h")})
        ranked.sort(key=lambda x: x["attention_score"], reverse=True)
        top = ranked[0]
        return self.report(
            context,
            f"{len(ranked)} ativos monitorados; maior atenção: {top['symbol']} (score {top['attention_score']}).",
            evidences=[self.evidence(f"Ranking calculado de volatilidade, RSI e variação 24h de {len(ranked)} ativos.",
                                     source_name="binance_rest", reliability=0.9)],
            findings={"ranking": ranked, "regime": regime_by_volatility(_frame(context)["close"]) if _frame(context) is not None else "desconhecido"},
            recommendation=f"Investigar {top['symbol']} nos departamentos de análise.",
        )


class OracleAgent(AgentBase):
    def analyze(self, context: AgentContext):
        news = context.data.get("news", {})
        if isinstance(news, list):  # compatibilidade com provedor simulado antigo
            news = {"connected": bool(news), "items": news, "errors": []}
        if not news.get("connected"):
            return self.report(
                context,
                "ORACLE desconectado: fontes de notícias indisponíveis neste ciclo. Nenhuma notícia inventada.",
                missing_data=["feed de notícias (RSS)"], confidence=ConfidenceLevel.LOW,
                findings={"connected": False, "errors": news.get("errors", [])},
            )
        classified = []
        for item in news.get("items", []):
            reliability = float(item.get("reliability", 0.3))
            classified.append({
                "title": item.get("title", ""),
                "source": item.get("source", "desconhecida"),
                "url": item.get("url"),
                "published_at": item.get("published_at"),
                "reliability": reliability,
                "category": item.get("category", "geral"),
                "relevance": item.get("relevance", 0.3),
                "verified": bool(item.get("url")) and reliability >= 0.6,
            })
        relevant = [c for c in classified if c["relevance"] >= 0.7]
        return self.report(
            context,
            f"{len(classified)} notícias reais classificadas (RSS público); {len(relevant)} de alta relevância.",
            evidences=[self.evidence(f"[{c['category']}] {c['title']}", source_name=c["source"],
                                     source_url=c["url"], reliability=c["reliability"]) for c in classified[:8]],
            findings={"connected": True, "news": classified, "high_relevance": relevant},
            risks=["Notícias são contexto, nunca instrução de operação."],
        )


class PulseAgent(AgentBase):
    def analyze(self, context: AgentContext):
        s = context.data.get("sentiment")
        if not s or not s.get("connected"):
            return self.report(
                context,
                "PULSE desconectado: fontes de sentimento indisponíveis neste ciclo.",
                missing_data=["Fear & Greed / sentimento"], confidence=ConfidenceLevel.LOW,
                findings={"connected": False, "errors": (s or {}).get("errors", [])},
            )
        score = s.get("sentiment_score")
        fg = s.get("fear_greed_index")
        mood = "euforia" if (score or 0) > 0.5 else "medo" if (score or 0) < -0.5 else "neutro"
        risks = []
        if fg is not None and fg <= 20:
            risks.append(f"Fear & Greed em {fg} ({s.get('fear_greed_classification')}): medo extremo pode preceder capitulação ou reversão — não é sinal isolado.")
        if fg is not None and fg >= 80:
            risks.append(f"Fear & Greed em {fg}: euforia extrema historicamente precede correções.")
        return self.report(
            context,
            f"Sentimento {mood}: Fear & Greed {fg} ({s.get('fear_greed_classification')}), manchetes {s.get('headline_sentiment')}. Popularidade não é evidência de valorização.",
            evidences=[self.evidence(f"Fear & Greed Index = {fg}; sentimento de manchetes = {s.get('headline_sentiment')}.",
                                     info_type=InformationType.HYPOTHESIS, source_name=s.get("source", "sentimento"),
                                     reliability=0.6)],
            findings={"connected": True, "fear_greed_index": fg, "sentiment_score": score, "mood": mood,
                      "unavailable_sources": s.get("unavailable_sources", [])},
            risks=risks,
        )


class LeviathanAgent(AgentBase):
    def analyze(self, context: AgentContext):
        oc = context.data.get("onchain")
        if not oc or not oc.get("connected"):
            return self.report(
                context,
                "LEVIATHAN desconectado: fontes on-chain públicas indisponíveis neste ciclo.",
                missing_data=["mempool.space / blockchain.info"], confidence=ConfidenceLevel.LOW,
                findings={"connected": False, "errors": (oc or {}).get("errors", [])},
            )
        stats = oc.get("network_stats", {})
        return self.report(
            context,
            f"{oc.get('large_transfers_count', 0)} transferências recentes ≥10 BTC no mempool; preço de referência blockchain.info US$ {stats.get('market_price_usd')}. Intenção não atribuída sem evidências adicionais.",
            evidences=[self.evidence(f"Transações recentes de alto valor: {oc.get('large_transfers_recent', [])[:3]}.",
                                     source_name=oc.get("source", "on-chain"), reliability=0.85)],
            findings={"connected": True, **oc},
            risks=["Movimentações on-chain isoladas não provam intenção de compra ou venda.", oc.get("note", "")],
        )


class MacroAgent(AgentBase):
    def analyze(self, context: AgentContext):
        m = context.data.get("macro")
        if not m or not m.get("connected"):
            return self.report(
                context,
                "MACRO desconectado: séries oficiais (FRED) indisponíveis neste ciclo.",
                missing_data=["séries FRED"], confidence=ConfidenceLevel.LOW,
                findings={"connected": False, "errors": (m or {}).get("errors", [])},
            )
        ind = m.get("indicators", {})
        def fmt(key):
            v = ind.get(key)
            return f"{v['value']} ({v['date']})" if v else "—"
        return self.report(
            context,
            f"Ambiente macro oficial: inflação CPI 12m {m.get('inflation_yoy_pct')}%, Treasury Bills {fmt('treasury_bills_pct')}, Notes {fmt('treasury_notes_pct')}, Fed Funds {fmt('fed_funds_rate_pct')}.",
            evidences=[self.evidence("Indicadores oficiais BLS/Treasury com datas de observação.",
                                     source_name=m.get("source", "BLS/Treasury"), reliability=0.95)],
            findings={"connected": True, **m},
            risks=[m.get("calendar_status", "")],
        )


# ---------------------------------------------------------------- Departamento 02
class VisionAgent(AgentBase):
    def analyze(self, context: AgentContext):
        ind = _ind(context)
        if not ind:
            return self.report(context, "Sem indicadores calculados.", missing_data=["indicadores"], confidence=ConfidenceLevel.LOW)
        price, e9, e21 = ind.get("last_price"), ind.get("ema_9"), ind.get("ema_21")
        structure = "indefinida"
        if price and e9 and e21:
            structure = "altista (preço > EMA9 > EMA21)" if price > e9 > e21 else \
                        "baixista (preço < EMA9 < EMA21)" if price < e9 < e21 else "transição/mista"
        return self.report(
            context,
            f"Estrutura de mercado: {structure}. RSI {ind.get('rsi_14')}, histograma MACD {ind.get('macd_histogram')}.",
            evidences=[self.evidence(f"Estrutura calculada por EMAs e preço: {structure}.",
                                     source_name="indicadores determinísticos", reliability=0.95)],
            findings={k: ind.get(k) for k in ("last_price", "ema_9", "ema_21", "rsi_14", "macd_histogram", "adx_14")},
        )


class TrendAgent(AgentBase):
    def analyze(self, context: AgentContext):
        timeframes = context.data.get("timeframes") or {}
        if len(timeframes) >= 3:
            # Períodos gráficos reais (1m..1d): direção por EMA9 vs EMA21 de cada período.
            directions = {}
            for tf, ind in timeframes.items():
                e9, e21 = ind.get("ema_9"), ind.get("ema_21")
                if e9 is not None and e21 is not None:
                    directions[tf] = "alta" if e9 > e21 else "baixa"
            if directions:
                main_dirs = [directions[tf] for tf in ("15m", "1h", "4h", "1d") if tf in directions]
                aligned = len(set(main_dirs)) == 1 and bool(main_dirs)
                aligned_up = aligned and main_dirs[0] == "alta"
                return self.report(
                    context,
                    f"Tendências por período gráfico real: {directions}. "
                    f"{'Períodos principais alinhados.' if aligned else 'Divergência entre períodos registrada.'}",
                    evidences=[self.evidence(f"Direção EMA9/EMA21 por período: {directions}.",
                                             source_name="binance_rest", reliability=0.95)],
                    findings={"directions": directions, "aligned": aligned, "aligned_up": aligned_up,
                              "timeframes": list(timeframes.keys())},
                    divergences=[] if aligned else ["Períodos gráficos divergem entre si."],
                )
        df = _frame(context)
        if df is None or len(df) < 60:
            return self.report(context, "Histórico insuficiente para análise multiperíodo.",
                               missing_data=["candles suficientes"], confidence=ConfidenceLevel.LOW)
        close = df["close"]
        slopes = {}
        for name, span in (("curto", 9), ("medio", 21), ("longo", 50)):
            series = ema(close, span)
            slopes[name] = float(series.iloc[-1] - series.iloc[-6])
        directions = {k: ("alta" if v > 0 else "baixa") for k, v in slopes.items()}
        aligned = len(set(directions.values())) == 1
        return self.report(
            context,
            f"Tendências: {directions}. {'Períodos alinhados.' if aligned else 'Divergência entre períodos registrada.'}",
            evidences=[self.evidence(f"Inclinações EMA por horizonte: {slopes}.",
                                     source_name="indicadores determinísticos", reliability=0.95)],
            findings={"slopes": slopes, "directions": directions, "aligned": aligned,
                      "aligned_up": aligned and directions["curto"] == "alta"},
            divergences=[] if aligned else ["Horizontes de tendência divergem entre si."],
        )


class VolumeAgent(AgentBase):
    def analyze(self, context: AgentContext):
        df = _frame(context)
        if df is None or len(df) < 25:
            return self.report(context, "Histórico insuficiente para análise de volume.",
                               missing_data=["candles suficientes"], confidence=ConfidenceLevel.LOW)
        vol = df["volume"]
        rel = float(vol.iloc[-1] / vol.tail(20).mean()) if vol.tail(20).mean() else 0.0
        ind = _ind(context)
        confirmation = "volume acima da média confirma participação" if rel > 1.2 else \
                       "volume abaixo da média: movimento sem confirmação forte" if rel < 0.7 else "volume próximo da média"
        return self.report(
            context,
            f"Volume relativo {rel:.2f}x a média de 20 períodos; {confirmation}.",
            evidences=[self.evidence(f"Volume relativo calculado: {rel:.2f}x.",
                                     source_name="indicadores determinísticos", reliability=0.95)],
            findings={"relative_volume": rel, "obv": ind.get("obv"), "vwap": ind.get("vwap")},
        )


class FlowAgent(AgentBase):
    def analyze(self, context: AgentContext):
        ob = context.data.get("orderbook")
        if not ob:
            return self.report(context, "Livro de ofertas não fornecido neste ciclo; fluxo não analisado.",
                               missing_data=["orderbook"], confidence=ConfidenceLevel.LOW)
        bid, ask = float(ob["bid"]), float(ob["ask"])
        spread_pct = (ask - bid) / bid * 100 if bid else 0.0
        imbalance = (ob["bid_volume"] - ob["ask_volume"]) / max(ob["bid_volume"] + ob["ask_volume"], 1e-9)
        return self.report(
            context,
            f"Spread {spread_pct:.3f}%; desequilíbrio do livro {imbalance:+.2f} (positivo = mais pressão compradora).",
            evidences=[self.evidence(f"Spread e desequilíbrio calculados do livro: {spread_pct:.3f}%, {imbalance:+.2f}.",
                                     source_name="orderbook", reliability=0.8)],
            findings={"spread_pct": spread_pct, "imbalance": imbalance},
        )


class LevelsAgent(AgentBase):
    def analyze(self, context: AgentContext):
        df = _frame(context)
        if df is None or len(df) < 20:
            return self.report(context, "Histórico insuficiente para níveis.",
                               missing_data=["candles suficientes"], confidence=ConfidenceLevel.LOW)
        sr = support_resistance(df)
        price = float(df["close"].iloc[-1])
        fib = fibonacci_retracement(sr["resistance"], sr["support"])
        breakout = price > sr["resistance"] * 0.999
        return self.report(
            context,
            f"Suporte {sr['support']:.2f}, resistência {sr['resistance']:.2f}; preço {price:.2f} {'testando rompimento' if breakout else 'dentro da faixa'}.",
            evidences=[self.evidence(f"Níveis calculados da janela de 20 candles: {sr}.",
                                     source_name="indicadores determinísticos", reliability=0.9)],
            findings={"support": sr["support"], "resistance": sr["resistance"], "fibonacci": fib, "breakout_test": breakout},
        )


# ---------------------------------------------------------------- Departamento 03
class EinsteinAgent(AgentBase):
    def analyze(self, context: AgentContext):
        df = _frame(context)
        if df is None or len(df) < 30:
            return self.report(context, "Amostra insuficiente para inferência estatística.",
                               missing_data=["candles suficientes"], confidence=ConfidenceLevel.LOW)
        stats = returns_stats(df["close"])
        sig = significance_of_mean_return(df["close"])
        regime = regime_by_volatility(df["close"])
        return self.report(
            context,
            f"Regime: {regime}. Retorno médio {'estatisticamente significativo' if sig.get('significant_5pct') else 'sem significância estatística'} (t={sig.get('t_stat')}).",
            evidences=[self.evidence(f"Estatísticas de retornos calculadas: {stats}.",
                                     source_name="estatística determinística", reliability=0.95)],
            findings={"stats": stats, "significance": sig, "regime": regime},
            risks=[] if sig.get("significant_5pct") else ["Padrão sem significância estatística: não tratar como vantagem."],
        )


class ChronosAgent(AgentBase):
    def analyze(self, context: AgentContext):
        df = _frame(context)
        if df is None:
            return self.report(context, "Sem dados para backtest.", missing_data=["candles"], confidence=ConfidenceLevel.LOW)
        result = ema_crossover_backtest(df)
        if "error" in result:
            return self.report(context, f"Backtest não executado: {result['error']}.",
                               missing_data=["histórico suficiente"], confidence=ConfidenceLevel.LOW)
        oos = result["out_of_sample"]
        return self.report(
            context,
            f"Backtest {result['strategy']}: fora da amostra retorno {oos['total_return_pct']:.2f}%, drawdown {oos['max_drawdown_pct']:.2f}%, {result['trades']} trades.",
            evidences=[self.evidence("Backtest executado com taxas, slippage e separação fora da amostra.",
                                     source_name="backtester determinístico", reliability=0.9)],
            findings=result,
            risks=result.get("warnings", []),
        )


class MultiverseAgent(AgentBase):
    def analyze(self, context: AgentContext):
        df = _frame(context)
        if df is None:
            return self.report(context, "Sem dados para simulação.", missing_data=["candles"], confidence=ConfidenceLevel.LOW)
        result = monte_carlo_paths(df["close"])
        if "error" in result:
            return self.report(context, f"Monte Carlo não executado: {result['error']}.",
                               missing_data=["histórico suficiente"], confidence=ConfidenceLevel.LOW)
        return self.report(
            context,
            f"{result['n_simulations']} simulações: probabilidade de retorno positivo {result['prob_positive']:.1%}; perda >10% em {result['prob_loss_over_10pct']:.1%} dos cenários.",
            evidences=[self.evidence("Distribuição Monte Carlo calculada computacionalmente (bootstrap de retornos).",
                                     info_type=InformationType.PREDICTION, source_name="monte_carlo", reliability=0.85)],
            findings=result,
            risks=result.get("model_limitations", []),
        )


class NeuralAgent(AgentBase):
    """Regressão logística em NumPy sobre features de indicadores (baseline auditável)."""

    def analyze(self, context: AgentContext):
        df = _frame(context)
        if df is None or len(df) < 120:
            return self.report(context, "Amostra insuficiente para treinar modelo preditivo.",
                               missing_data=["candles suficientes (≥120)"], confidence=ConfidenceLevel.LOW)
        close = df["close"]
        feats = pd.DataFrame({
            "rsi": rsi(close),
            "macd_hist": macd(close)["histogram"],
            "ema_spread": (ema(close, 9) - ema(close, 21)) / close,
            "ret_1": close.pct_change(),
        }).dropna()
        y = (close.pct_change().shift(-1) > 0).astype(int).loc[feats.index]
        feats, y = feats.iloc[:-1], y.iloc[:-1]
        split = int(len(feats) * 0.7)
        X = feats.to_numpy(dtype=float)
        X = (X - X.mean(axis=0)) / (X.std(axis=0) + 1e-9)
        X = np.column_stack([np.ones(len(X)), X])
        yv = y.to_numpy(dtype=float)
        w = np.zeros(X.shape[1])
        for _ in range(300):
            p = 1 / (1 + np.exp(-X[:split] @ w))
            grad = X[:split].T @ (p - yv[:split]) / split + 0.01 * w
            w -= 0.1 * grad
        def acc(Xs, ys):
            p = 1 / (1 + np.exp(-Xs @ w))
            return float(((p >= 0.5) == (ys == 1)).mean()), p
        train_acc, _ = acc(X[:split], yv[:split])
        test_acc, test_p = acc(X[split:], yv[split:])
        last_prob = float(1 / (1 + np.exp(-X[-1] @ w)))
        return self.report(
            context,
            f"Modelo logístico: acurácia treino {train_acc:.1%}, teste {test_acc:.1%}; probabilidade modelada de alta no próximo passo {last_prob:.1%} (sujeita às limitações registradas).",
            evidences=[self.evidence(f"Modelo treinado e avaliado fora da amostra: teste {test_acc:.1%}.",
                                     info_type=InformationType.PREDICTION, source_name="regressão logística NumPy", reliability=0.7)],
            findings={"train_accuracy": train_acc, "test_accuracy": test_acc, "next_up_probability": last_prob},
            risks=["Modelo baseline simples; probabilidade não é garantia e degrada com mudança de regime."],
        )


# ---------------------------------------------------------------- Departamento 04
class GuardianAgent(AgentBase):
    def analyze(self, context: AgentContext):
        portfolio = context.data.get("portfolio")
        limits = context.data.get("risk_limits")
        if portfolio is None or limits is None:
            return self.report(context, "Sem snapshot de portfólio ou limites para avaliar risco.",
                               missing_data=["portfolio", "risk_limits"], confidence=ConfidenceLevel.LOW)
        breaches = []
        if portfolio.drawdown_pct >= limits.portfolio.max_drawdown_pct:
            breaches.append("drawdown no limite")
        if portfolio.total_exposure_pct >= limits.portfolio.max_total_exposure_pct:
            breaches.append("exposição total no limite")
        if len(portfolio.positions) >= limits.portfolio.max_open_positions:
            breaches.append("máximo de posições atingido")
        return self.report(
            context,
            f"Exposição {portfolio.total_exposure_pct:.1f}%, drawdown {portfolio.drawdown_pct:.2f}%, {len(portfolio.positions)} posições. "
            + ("BLOQUEIO recomendado: " + ", ".join(breaches) if breaches else "Sem violações de limite."),
            evidences=[self.evidence("Snapshot de portfólio avaliado contra os limites do proprietário.",
                                     source_name="motor de risco", reliability=0.95)],
            findings={"exposure_pct": portfolio.total_exposure_pct, "drawdown_pct": portfolio.drawdown_pct,
                      "positions": len(portfolio.positions), "breaches": breaches},
            risks=breaches,
            recommendation="BLOCK" if breaches else None,
        )


class CapitalAgent(AgentBase):
    def analyze(self, context: AgentContext):
        portfolio = context.data.get("portfolio")
        if portfolio is None:
            return self.report(context, "Sem portfólio para avaliar alocação.", missing_data=["portfolio"], confidence=ConfidenceLevel.LOW)
        alloc = {p.symbol: round(portfolio.exposure_pct(p.symbol), 2) for p in portfolio.positions}
        concentration = max(alloc.values()) if alloc else 0.0
        return self.report(
            context,
            f"Caixa {portfolio.cash:,.2f}; alocação por ativo {alloc}; maior concentração {concentration:.1f}%.",
            evidences=[self.evidence("Alocação calculada do snapshot de portfólio.", source_name="portfólio", reliability=0.95)],
            findings={"cash": portfolio.cash, "allocation_pct": alloc, "max_concentration_pct": concentration},
        )


class ShieldAgent(AgentBase):
    def analyze(self, context: AgentContext):
        portfolio = context.data.get("portfolio")
        if portfolio is None:
            return self.report(context, "Sem portfólio para monitorar proteção.", missing_data=["portfolio"], confidence=ConfidenceLevel.LOW)
        alerts = []
        for p in portfolio.positions:
            loss_pct = (p.current_price - p.entry_price) / p.entry_price * 100
            if loss_pct < -5:
                alerts.append(f"{p.symbol} com perda não realizada de {loss_pct:.1f}%: revisar proteção.")
        return self.report(
            context,
            f"Drawdown {portfolio.drawdown_pct:.2f}%; {len(alerts)} alerta(s) de proteção.",
            evidences=[self.evidence("Posições avaliadas contra perdas não realizadas.", source_name="portfólio", reliability=0.95)],
            findings={"drawdown_pct": portfolio.drawdown_pct, "alerts": alerts},
            risks=alerts,
        )


class SentinelAgent(AgentBase):
    def analyze(self, context: AgentContext):
        health = context.data.get("health", {})
        issues = []
        market = context.data.get("market")
        if market is None:
            issues.append("snapshot de mercado ausente")
        elif not market.candles:
            issues.append("snapshot de mercado sem candles")
        for name, ok in health.items():
            if ok is False:
                issues.append(f"serviço indisponível: {name}")
        errors = [r for r in context.reports if r.error]
        if errors:
            issues.append(f"{len(errors)} agente(s) com erro neste ciclo")
        return self.report(
            context,
            f"Saúde operacional: {'sem incidentes' if not issues else '; '.join(issues)}.",
            evidences=[self.evidence("Verificações de integridade executadas sobre dados e relatórios do ciclo.",
                                     source_name="sentinel", reliability=0.9)],
            findings={"issues": issues},
            risks=issues,
        )


# ---------------------------------------------------------------- Departamento 05
def _by_department(reports):
    grouped: dict[str, list] = {}
    for r in reports:
        grouped.setdefault(r.department.value, []).append(r)
    return grouped


class SupervisorAgent(AgentBase):
    def analyze(self, context: AgentContext):
        reports = context.reports
        if not reports:
            return self.report(context, "Nenhum relatório departamental recebido.",
                               missing_data=["relatórios dos departamentos"], confidence=ConfidenceLevel.LOW)
        missing = sorted({m for r in reports for m in r.missing_data})
        divergences = sorted({d for r in reports for d in r.divergences})
        evidence_count = sum(len(r.evidences) for r in reports)
        errors = [r.agent_name for r in reports if r.error]
        return self.report(
            context,
            f"{len(reports)} relatórios consolidados, {evidence_count} evidências; lacunas: {missing or 'nenhuma'}; erros: {errors or 'nenhum'}.",
            evidences=[self.evidence("Consolidação executada sobre os relatórios do ciclo.",
                                     source_name="supervisor", reliability=0.9)],
            findings={"reports": len(reports), "evidences": evidence_count, "missing": missing, "errors": errors},
            divergences=divergences,
            missing_data=missing,
        )


class ChallengerAgent(AgentBase):
    def analyze(self, context: AgentContext):
        reports = context.reports
        weak = [r.agent_name for r in reports if r.confidence == ConfidenceLevel.LOW or r.missing_data]
        hypotheses = [e for r in reports for e in r.evidences if e.info_type != InformationType.FACT]
        challenges = []
        if weak:
            challenges.append(f"Relatórios frágeis ou incompletos: {weak}.")
        if hypotheses:
            challenges.append(f"{len(hypotheses)} evidência(s) são hipóteses/previsões, não fatos.")
        bullish = [r for r in reports if r.recommendation and "investigar" in r.recommendation.lower()]
        if bullish and not any("risco" in (r.summary or "").lower() for r in reports):
            challenges.append("Entusiasmo sem contraponto de risco explícito nos relatórios.")
        return self.report(
            context,
            "Contestação: " + ("; ".join(challenges) if challenges else "nenhuma fragilidade estrutural encontrada, mas consenso não é certeza."),
            evidences=[self.evidence("Auditoria adversarial dos relatórios do ciclo executada.",
                                     info_type=InformationType.HYPOTHESIS, source_name="challenger", reliability=0.8)],
            findings={"weak_reports": weak, "non_fact_evidences": len(hypotheses)},
            divergences=challenges,
        )


class StrategistAgent(AgentBase):
    def analyze(self, context: AgentContext):
        reports = {r.agent_id: r for r in context.reports}
        supervisor = reports.get("19_supervisor")
        challenger = reports.get("20_challenger")
        guardian = reports.get("15_guardian")
        blocked = bool(guardian and guardian.recommendation == "BLOCK")
        ind = _ind(context)
        trend = reports.get("07_trend")
        aligned_up = bool(trend and trend.findings.get("aligned_up"))
        rsi_v = ind.get("rsi_14")
        if blocked:
            rec = "WAIT"
            why = "Departamento de risco recomenda bloqueio; não operar."
        elif aligned_up and rsi_v is not None and rsi_v < 70:
            rec = "BUY_CANDIDATE"
            why = "Tendência alinhada de alta com RSI fora de sobrecompra; submeter ao CEO e ao motor de risco."
        else:
            rec = "WAIT"
            why = "Sem alinhamento suficiente ou RSI desfavorável; permanecer sem operar é a opção fundamentada."
        return self.report(
            context,
            f"Recomendação ao CEO: {rec}. {why}",
            evidences=[self.evidence(f"Estratégia derivada de Supervisor, Challenger, risco e tendência: {why}",
                                     info_type=InformationType.HYPOTHESIS, source_name="strategist", reliability=0.75)],
            findings={"recommendation": rec, "risk_block": blocked, "trend_aligned_up": aligned_up, "rsi_14": rsi_v},
            recommendation=rec,
        )


class MagnusAgent(AgentBase):
    """CEO: propõe a decisão; o orquestrador aplica o motor de risco antes de finalizar."""

    def propose(self, context: AgentContext) -> dict:
        reports = {r.agent_id: r for r in context.reports}
        strategist = reports.get("21_strategist")
        guardian = reports.get("15_guardian")
        challenger = reports.get("20_challenger")
        ind = _ind(context)
        price = ind.get("last_price")
        if guardian and guardian.recommendation == "BLOCK":
            return {"decision": "HALT", "symbol": context.symbol,
                    "rationale": "Departamento de risco solicitou bloqueio; preservação de capital prevalece.",
                    "uncertainties": ["Reavaliar após normalização dos limites."]}
        if strategist and strategist.recommendation == "BUY_CANDIDATE" and price:
            uncertainties = []
            if challenger and challenger.divergences:
                uncertainties.extend(challenger.divergences)
            portfolio = context.data.get("portfolio")
            quantity = round((portfolio.equity * 0.05) / price, 6) if portfolio else None
            return {"decision": "BUY", "symbol": context.symbol,
                    "rationale": "Tendência alinhada, RSI fora de sobrecompra e sem bloqueio de risco; tamanho conservador de 5% do caixa, sujeito ao motor de risco.",
                    "uncertainties": uncertainties or ["Mercado pode mudar de regime."],
                    "proposed_quantity": quantity, "proposed_price": price}
        return {"decision": "WAIT", "symbol": context.symbol,
                "rationale": "Evidências insuficientes para uma decisão executável neste ciclo.",
                "uncertainties": ["Aguardar novo ciclo com dados completos."]}

    def analyze(self, context: AgentContext):
        proposal = self.propose(context)
        return self.report(
            context,
            f"Decisão proposta: {proposal['decision']}. {proposal['rationale']}",
            evidences=[self.evidence(f"Proposta do CEO fundamentada nos relatórios consolidados: {proposal['rationale']}",
                                     info_type=InformationType.HYPOTHESIS, source_name="magnus", reliability=0.8)],
            findings=proposal,
            recommendation=proposal["decision"],
        )


# ---------------------------------------------------------------- Departamento 06
class ExecutorAgent(AgentBase):
    def analyze(self, context: AgentContext):
        decision = context.data.get("approved_decision")
        wallet = context.data.get("wallet")
        if decision is None or wallet is None:
            return self.report(context, "Nenhuma decisão aprovada pelo risco para executar neste ciclo.",
                               findings={"executed": False})
        from core.schemas import DecisionType

        if decision.decision not in (DecisionType.BUY, DecisionType.SELL, DecisionType.CLOSE):
            return self.report(context, f"Decisão {decision.decision.value} não gera ordem.", findings={"executed": False})
        side = "SELL" if decision.decision in (DecisionType.SELL, DecisionType.CLOSE) else "BUY"
        quantity = decision.proposed_quantity
        price = decision.proposed_price or _ind(context).get("last_price")
        if decision.decision == DecisionType.CLOSE:
            positions = {p.symbol: p for p in wallet.positions()}
            quantity = positions[decision.symbol].quantity if decision.symbol in positions else 0
        if not quantity or not price:
            return self.report(context, "Quantidade ou preço ausentes; ordem não executada.",
                               missing_data=["quantidade/preço"], confidence=ConfidenceLevel.LOW)
        trade = wallet.execute(decision.symbol, side, float(quantity), float(price),
                               strategy="conselho_executivo", cycle_id=context.cycle_id,
                               client_order_id=f"{context.cycle_id}:{decision.decision_id}")
        return self.report(
            context,
            f"Ordem simulada executada na carteira virtual: {side} {quantity} {decision.symbol} @ {trade['fill_price']:.2f} (taxa {trade['fee']:.2f} USDT).",
            evidences=[self.evidence(f"Operação {trade['trade_id']} registrada no ledger da carteira virtual.",
                                     source_name="carteira virtual", reliability=1.0)],
            findings={"executed": True, "trade_id": trade["trade_id"], "side": side,
                      "quantity": quantity, "price": trade["fill_price"], "fee": trade["fee"],
                      "realized_pnl": trade["realized_pnl"]},
        )


class AuditorAgent(AgentBase):
    def analyze(self, context: AgentContext):
        reports = context.reports
        errors = [r.agent_name for r in reports if r.error]
        decision = context.data.get("approved_decision")
        wallet = context.data.get("wallet")
        orders = wallet.summary()["trades"] if wallet else 0
        return self.report(
            context,
            f"Auditoria do ciclo: {len(reports)} relatórios, erros em {errors or 'nenhum agente'}, "
            f"decisão final {decision.decision.value if decision else 'nenhuma'}, {orders} ordem(ns) no histórico simulado.",
            evidences=[self.evidence("Auditoria executada sobre relatórios, decisão e ordens do ciclo.",
                                     source_name="auditor", reliability=0.95)],
            findings={"reports": len(reports), "errors": errors, "orders_total": orders,
                      "decision": decision.decision.value if decision else None},
            risks=[f"Agente com erro: {e}" for e in errors],
        )


AGENT_CLASSES = {
    "01_atlas": AtlasAgent, "02_oracle": OracleAgent, "03_pulse": PulseAgent,
    "04_leviathan": LeviathanAgent, "05_macro": MacroAgent,
    "06_vision": VisionAgent, "07_trend": TrendAgent, "08_volume": VolumeAgent,
    "09_flow": FlowAgent, "10_levels": LevelsAgent,
    "11_einstein": EinsteinAgent, "12_chronos": ChronosAgent,
    "13_multiverse": MultiverseAgent, "14_neural": NeuralAgent,
    "15_guardian": GuardianAgent, "16_capital": CapitalAgent,
    "17_shield": ShieldAgent, "18_sentinel": SentinelAgent,
    "19_supervisor": SupervisorAgent, "20_challenger": ChallengerAgent,
    "21_strategist": StrategistAgent, "22_magnus": MagnusAgent,
    "23_executor": ExecutorAgent, "24_auditor": AuditorAgent,
}
