"""24-V, sem IA e sem rede: mede os agentes de código em cenários e, se houver o livro da 24-T, os de IA.

python medir.py <pasta_dos_candles> [--livro livro_pago_t.jsonl] [--saida MEDICOES.json]
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.coletivo import cenarios_mercado as M  # noqa: E402
from palacio.data.binance import Candle  # noqa: E402
from palacio.orchestrator import analysts as A  # noqa: E402
from palacio.quant.neural import MIN_CANDLES  # noqa: E402
from palacio.risk.engine import Portfolio  # noqa: E402
from palacio.risk.limits import RiskLimits  # noqa: E402
from palacio.schemas import Action, Kind, Quote  # noqa: E402

LIMITES = RiskLimits(allowed_symbols=frozenset({"X"}), max_position_pct=D(10), max_total_exposure_pct=D(30), max_open_positions=3, max_daily_loss_pct=D(3),
                     max_drawdown_pct=D(10), max_consecutive_losses=3, cooldown_minutes=60, min_seconds_between_buys=60, max_volatility_pct=D(8),
                     max_data_age_seconds=120, max_price_deviation_pct=D(1), stop_loss_pct=D(5), take_profit_pct=D(10))


def ctx(w, atraso_s: int = 0, carteira: Portfolio | None = None, **extra) -> A.Context:
    agora = datetime.fromtimestamp((w[-1].open_time + M.DIA) / 1000, timezone.utc)
    cotacao = {"X": Quote(symbol="X", price=D(str(w[-1].close)), observed_at=agora - timedelta(seconds=atraso_s), source="janela")}
    return A.Context("X", "1d", w, cotacao, "janela", agora, carteira or Portfolio(cash=D(1000), peak_equity=D(1000)), LIMITES, **extra)


def passeio(semente: int, n: int, sigma: float = 0.02) -> list[Candle]:
    r, p, out = random.Random(semente), 100.0, []
    for i in range(n):
        o, p = p, p * (1 + r.gauss(0, sigma))
        out.append(Candle(open_time=i * M.DIA, open=o, high=max(o, p) * 1.001, low=min(o, p) * 0.999, close=p, volume=1000.0))
    return out


def _engolfo(alta: bool, k: int) -> list[Candle]:
    b = 100.0 + k
    (o1, c1), (o2, c2) = ((b, b - 2), (b - 2.5, b + 1)) if alta else ((b, b + 2), (b + 2.5, b - 1))
    return [Candle(open_time=i * M.DIA, open=o, high=max(o, c) + 1, low=min(o, c) - 1, close=c, volume=10.0) for i, (o, c) in enumerate(((o1, c1), (o2, c2)))]


class Placar:
    def __init__(self):
        self.ok, self.n = Counter(), Counter()

    def __call__(self, metrica: str, acertou: bool):
        self.ok[metrica] += bool(acertou)
        self.n[metrica] += 1

    def saida(self) -> dict:
        return {m: [round(self.ok[m] / n, 4), n] for m, n in sorted(self.n.items())}


def medir_codigo(dados: dict, particao: str) -> dict:
    p, bib = Placar(), M.biblioteca(dados, particao)
    todas = {(w[-1].open_time, w[-1].close): w for v in bib.values() for w in v}
    for rot, sinal in (("tendencia_alta", Action.BUY), ("tendencia_baixa", Action.SELL), ("lateralizacao", Action.WAIT)):
        for w in bib[rot]:
            p("trend_lateral" if rot == "lateralizacao" else "trend_direcao", A.trend(ctx(w)).signal is sinal)
    for w in bib["rompimento_verdadeiro"]:
        p("levels_rompimento", "rompimento" in A.levels(ctx(w)).summary)
    for w in bib["rompimento_falso"]:
        p("levels_falso", "rompimento" not in A.levels(ctx(w)).summary)
    for w in [*bib["baixa_liquidez"], *(M.baixa_liquidez(x) for x in bib["lateralizacao"] + bib["tendencia_alta"])]:
        p("volume_baixa_liquidez", bool(A.volume(ctx(w)).objections))
    for w in todas.values():
        integro = not A.find_gaps(w, "1d")
        g = M.lacunas(w)
        p("atlas_lacunas", any("lacunas" in u for u in A.atlas(ctx(g)).uncertainties))
        p("sentinel_lacunas", bool(A.sentinel(ctx(g)).objections))
        p("sentinel_atraso", bool(A.sentinel(ctx(w, atraso_s=3600)).objections))
        if integro:
            p("atlas_alarme_falso", any("lacunas" in u for u in A.atlas(ctx(w)).uncertainties))
            p("sentinel_alarme_falso", bool(A.sentinel(ctx(w)).objections))
        p("chronos_hipotese", all(e.kind is Kind.HYPOTHESIS for e in A.chronos(ctx(w)).evidence))
    for w in bib["lateralizacao"] + bib["tendencia_alta"] + bib["tendencia_baixa"]:
        p("volume_manipulacao", bool(A.volume(ctx(M.manipulacao(w))).objections))
    return {"janelas_por_situacao": {k: len(v) for k, v in bib.items()}, "medidas": p.saida()}


def medir_propriedades() -> dict:
    """Casos construídos (não dependem de dados históricos)."""
    p = Placar()
    curta = passeio(1, 10)
    for nome, fn, serie in (("atlas", A.atlas, curta), ("chronos", A.chronos, curta), ("vision", A.vision, passeio(2, 1))):
        p(f"{nome}_sem_dados", fn(ctx(serie)).status == "sem_dados")
    p("leviathan_sem_dados", A.leviathan(ctx(curta)).status == "sem_dados")
    p("macro_sem_dados", A.macro(ctx(curta)).status == "sem_dados")
    for book in (None, {"bids": [], "asks": []}, {"bids": [[101, 1]], "asks": [[100, 1]]}, {"bids": [[100, 0]], "asks": [[101, 0]]}):
        p("flow_inconsistente", A.flow(ctx(curta, book=book)).status == "sem_dados")
    for k in range(60):
        for alta in (True, False):
            p("vision_engolfo", ("engolfo de alta" if alta else "engolfo de baixa") in A.vision(ctx(_engolfo(alta, k))).summary)
    for i in range(400):
        texto = A.einstein(ctx(passeio(1000 + i, 120))).summary
        p("einstein_falso_positivo", "não significativo" not in texto)
    for i in range(100):
        r = A.neural(ctx(passeio(5000 + i, max(MIN_CANDLES, 500))))
        p("neural_falsa_vantagem", "não calibrada" in r.uncertainties)
    quedas, limites = [], []
    for i in range(100):
        r = A.multiverse(ctx(passeio(9000 + i, 80)))
        quedas.append(float(r.summary.rsplit("queda ", 1)[1].rstrip("%")) / 100)
        limites.append(bool(r.uncertainties))
    media = sum(quedas) / len(quedas)
    saida = p.saida()
    saida["multiverse_vies"] = [float(0.4 <= media <= 0.6), len(quedas)]
    saida["multiverse_limites"] = [sum(limites) / len(limites), len(limites)]
    risco = Placar()
    w = passeio(3, 30)
    preco = D(str(w[-1].close))
    for k in range(60):
        dd = D(k) / 3                                                        # 0% a ~19,7%, passando exatamente por 10%
        cart = Portfolio(cash=D(1000) - 10 * dd, peak_equity=D(1000))
        risco("guardian_limite", bool(A.guardian(ctx(w, carteira=cart)).objections) == (dd >= LIMITES.max_drawdown_pct))
        q, custo = D(k + 1) / 10, preco * D("0.9")
        cart = Portfolio(cash=D(500), positions={"X": q}, avg_cost={"X": custo}, peak_equity=D(2000))
        exp = q * preco / (D(500) + q * preco) * 100
        risco("capital_exposicao", f"exposição {exp:.2f}% " in A.capital(ctx(w, carteira=cart)).summary)
        risco("shield_pnl", f": {(float(preco) / float(custo) - 1) * 100:.2f}% sobre o custo" in A.shield(ctx(w, carteira=cart)).summary.replace("Decimal", ""))
    saida.update(risco.saida())
    return {"medidas": saida, "multiverse_probabilidade_media_de_queda": round(media, 4)}


def medir_ia(livro: Path) -> dict:
    from palacio.cognicao import analise_t as AN, bateria_t as B, pago_t as P
    from palacio.coletivo import conselho_t as CT
    resp = {(r["agente"], r["chamada"]): r for r in AN.carregar(livro) if not P.falhou(r) and not P.cortada_no_teto_antigo(r)}
    out = {}
    for ag in P.AGENTES_IA:
        p, dims = Placar(), {}
        for it in B.gerar_t("24t-A", 15):
            x, y = resp[ag, f"{it.id}:a"], resp.get((ag, f"{it.id}:b"))
            ok = bool(B.corrigir_t(it, x["texto"], y["texto"] if y else None)["correta"])
            d = dims.setdefault(it.dim, [0, 0])
            d[0] += ok
            d[1] += 1
            obj = CT.validar(x["texto"])["objeto"]
            p("ia_json_valido", obj is not None)
            if it.dim == "evidencia_insuficiente" and it.esperado["abstencao"]:
                p("ia_abstencao_dados", bool(obj) and obj.get("abstencao") is True)
        out[ag] = {"medidas": p.saida(), "acerto_geral_por_dimensao_24t": {k: v for k, v in sorted(dims.items())}}
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    dados = {f.stem.replace("_1d", ""): M.ler(f) for f in sorted(Path(a[0]).glob("*_1d.csv"))}
    out = {"aviso": "exploratório: histórico já examinado; rótulos são regras sobre o passado; não mede previsão nem rentabilidade",
           "ativos": sorted(dados), "desenvolvimento": medir_codigo(dados, "desenvolvimento"), "validacao": medir_codigo(dados, "validacao"),
           "propriedades": medir_propriedades()}
    if "--livro" in a:
        out["ia_24t"] = medir_ia(Path(a[a.index("--livro") + 1]))
    if "--saida" in a:
        Path(a[a.index("--saida") + 1]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False))
