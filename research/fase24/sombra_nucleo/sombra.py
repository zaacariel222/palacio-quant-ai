"""Fase 24-K, item 2: núcleo de 6 módulos em SOMBRA ao lado da produção, durante 30 dias.

Isolamento:
- roda num contêiner sem rede (--network none), sem variáveis de ambiente da produção e sem credenciais;
- não toca a carteira oficial: cada lado tem a sua carteira simulada própria (US$ 10.000) num SQLite em ESTADO;
- as velas vêm de um CSV exportado, somente leitura, da tabela `candles` da produção. São as mesmas velas que a
  produção usou, ou seja, as mesmas condições de mercado;
- não usa IA, para não fazer chamadas pagas nem consumir o orçamento de US$ 0,50 por dia da produção. Por isso as
  divergências causadas pela IA aparecem só do lado da produção (ver comparar_producao.py).

Lados (mesmo motor de risco e mesmos limites de config/risk_limits.yaml):
- "pipeline24j": arquitetura de 24 agentes com as correções 24-J, no modo de regras (sem IA);
- "nucleo": núcleo de 6 módulos.
Os dois aplicam as mesmas regras; qualquer diferença entre eles é defeito de implementação.

Congelamento: CONGELAMENTO.json guarda o sha256 de cada arquivo de src/ e config/. Se algo mudar, o ciclo não roda e
grava uma falha.

Uso: python sombra.py CODIGO ESTADO VELAS.csv [--agora ISO]
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import time
import traceback
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

H = 3_600_000
ATIVOS = ("BTCUSDT", "ETHUSDT")
JANELA = 200
CAPITAL = Decimal("10000")


def impressao(codigo: Path) -> dict[str, str]:
    out = {}
    for base in ("src", "config", "sombra"):
        for p in sorted((codigo / base).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                out[p.relative_to(codigo).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def congelar(codigo: Path) -> dict:
    m = {"congelado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "arquivos": impressao(codigo)}
    m["impressao_total"] = hashlib.sha256(json.dumps(m["arquivos"], sort_keys=True).encode()).hexdigest()
    (codigo / "CONGELAMENTO.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    return m


def diferencas(codigo: Path) -> list[str]:
    base = json.loads((codigo / "CONGELAMENTO.json").read_text(encoding="utf-8"))["arquivos"]
    atual = impressao(codigo)
    return sorted({k for k in base.keys() | atual.keys() if base.get(k) != atual.get(k)})


def _anexar(registro: Path, linha: dict) -> None:
    """Registro encadeado: cada linha leva o hash da anterior."""
    anterior = "0" * 64
    if registro.exists() and registro.stat().st_size:
        with registro.open("rb") as f:
            f.seek(max(0, registro.stat().st_size - 1_048_576))
            anterior = json.loads(f.read().decode("utf-8", errors="replace").strip().splitlines()[-1])["hash"]
    linha = {**linha, "anterior": anterior}
    linha["hash"] = hashlib.sha256(json.dumps(linha, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    with registro.open("a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")


def verificar_cadeia(registro: Path) -> tuple[bool, int]:
    anterior, n = "0" * 64, 0
    for txt in registro.read_text(encoding="utf-8").splitlines():
        d = json.loads(txt)
        h = d.pop("hash")
        if d["anterior"] != anterior or hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest() != h:
            return False, n
        anterior, n = h, n + 1
    return True, n


def ler_velas(arq: Path):
    from palacio.data.binance import Candle
    out: dict[str, dict[int, Candle]] = {s: {} for s in ATIVOS}
    for r in csv.DictReader(arq.open(encoding="utf-8")):
        if r["interval"] == "1h" and r["symbol"] in out:
            t = int(r["open_time"])
            out[r["symbol"]][t] = Candle(open_time=t, open=float(r["open"]), high=float(r["high"]), low=float(r["low"]),
                                          close=float(r["close"]), volume=float(r["volume"]))
    return {s: [v[t] for t in sorted(v)] for s, v in out.items()}


def _cotacao(s, janela, agora):
    from palacio.quant.indicators import atr
    from palacio.schemas import Quote
    closes = [c.close for c in janela]
    tr = atr([c.high for c in janela], [c.low for c in janela], closes)
    vol = Decimal(str(round(tr / closes[-1] * 100, 4))) if tr is not None else None
    return Quote(symbol=s, price=Decimal(str(round(closes[-1], 2))), volatility_pct=vol, observed_at=agora,
                 source="producao_candles")


def _lados(codigo: Path, estado: Path):
    from palacio.agents.registry import load_agents
    from palacio.ai.gateway import Gateway
    from palacio.ai.providers import PROVIDERS, Provider
    from palacio.nucleo import Nucleo
    from palacio.orchestrator.pipeline import Pipeline
    from palacio.risk.engine import RiskEngine
    from palacio.risk.limits import load_limits
    from palacio.simulation.broker import SimulatedBroker
    from palacio.store import Store
    cfg = codigo / "config"
    lados = {}
    for nome in ("pipeline24j", "nucleo"):
        st = Store(str(estado / f"{nome}.db"))
        br = SimulatedBroker(RiskEngine(load_limits(cfg / "risk_limits.yaml")), CAPITAL, store=st)   # recarrega e reconcilia
        br.sync_halt()
        if nome == "pipeline24j":
            sem_ia = {n: Provider(n, {}, lambda *a: (_ for _ in ()).throw(RuntimeError("sombra sem rede e sem IA")))
                      for n in PROVIDERS}
            gw = Gateway(cfg / "models.yaml", st, sem_ia, max_daily_usd=0.0)
            sistema = Pipeline(load_agents(cfg), gw, br, st, rules_fallback=True)
        else:
            sistema = Nucleo(br, st)
        lados[nome] = (sistema, br, st)
    return lados


def ciclo(codigo: Path, estado: Path, velas_csv: Path, agora_real: datetime | None = None) -> int:
    agora_real = agora_real or datetime.now(timezone.utc)
    estado.mkdir(parents=True, exist_ok=True)
    registro = estado / "registro.jsonl"
    base = {"tipo": "ciclo", "executado_em": agora_real.isoformat(timespec="seconds")}
    dif = diferencas(codigo)
    if dif:
        _anexar(registro, {**base, "tipo": "falha", "motivo": "código congelado alterado", "arquivos": dif[:20]})
        return 2
    try:
        velas = ler_velas(velas_csv)
    except Exception as exc:  # noqa: BLE001
        _anexar(registro, {**base, "tipo": "falha", "motivo": f"velas ilegíveis: {type(exc).__name__}"})
        return 3
    limite = int(agora_real.timestamp() * 1000) - H        # só velas fechadas
    fechadas = {s: [c for c in v if c.open_time <= limite] for s, v in velas.items()}
    if any(len(v) < 60 for v in fechadas.values()):
        _anexar(registro, {**base, "tipo": "falha", "motivo": "velas insuficientes",
                           "n": {s: len(v) for s, v in fechadas.items()}})
        return 3
    t = min(v[-1].open_time for v in fechadas.values())
    ultimo_arq = estado / "ultimo.json"
    ultimo = json.loads(ultimo_arq.read_text())["t"] if ultimo_arq.exists() else None
    if ultimo is not None and t <= ultimo:
        return 0                                             # nada novo: reexecução não cria ciclo
    atraso_min = round((agora_real.timestamp() * 1000 - (t + H)) / 60000, 1)
    lacunas = 0 if ultimo is None else (t - ultimo) // H - 1
    agora = datetime.fromtimestamp((t + H) / 1000, timezone.utc) + timedelta(seconds=9)   # como a produção (~:00:09)
    janelas = {s: [c for c in fechadas[s] if c.open_time <= t][-JANELA:] for s in ATIVOS}
    contiguas = {s: all(b.open_time - a.open_time == H for a, b in zip(janelas[s], janelas[s][1:])) for s in ATIVOS}
    quotes = {s: _cotacao(s, janelas[s], agora) for s in ATIVOS}
    from palacio.orchestrator.analysts import Context
    saida = {}
    for nome, (sistema, br, st) in _lados(codigo, estado).items():
        lado = {"ativos": {}}
        try:
            saidas_auto = len(br.fills)
            br.protect(quotes, agora)
            lado["saidas_automaticas"] = [f.model_dump(mode="json") for f in br.fills[saidas_auto:]]
        except Exception as exc:  # noqa: BLE001
            lado["erro_protecao"] = type(exc).__name__
        for s in ATIVOS:
            ctx = Context(symbol=s, interval="1h", candles=janelas[s], quotes=quotes, source="producao_candles",
                          now=agora, portfolio=br.portfolio, limits=br._engine.limits)
            a = time.perf_counter()
            try:
                m = sistema.run(ctx)
                d = m["decision"]
                lado["ativos"][s] = {"acao": d["action"], "motivo": d.get("rationale", "")[:240],
                                     "risco_aprovou": m.get("risk_approved"), "risco_motivos": list(m.get("risk_reasons") or []),
                                     "ordem": (m.get("fill") or None) and {k: m["fill"][k] for k in ("side", "quantity", "price", "fee")},
                                     "ms": round((time.perf_counter() - a) * 1000, 2)}
            except Exception as exc:  # noqa: BLE001
                lado["ativos"][s] = {"acao": None, "erro": f"{type(exc).__name__}: {str(exc)[:160]}",
                                     "pilha": traceback.format_exc()[-600:], "ms": round((time.perf_counter() - a) * 1000, 2)}
        eq = br.mark(quotes, agora)
        expo = sum(br.portfolio.positions[s] * quotes[s].price for s in br.portfolio.positions if s in quotes)
        lado.update({"patrimonio": float(eq), "exposicao_pct": round(float(expo / eq * 100), 3) if eq else None,
                     "posicoes": {s: float(q) for s, q in br.portfolio.positions.items()},
                     "taxas_acumuladas": round(sum(float(f.fee) for f in br.fills), 4),
                     "deslize_acumulado": round(sum(float(f.slippage) for f in br.fills), 4),
                     "ordens_acumuladas": len(br.fills), "parado": br.halted,
                     "reconciliacao": br.reconcile(), "trilha_integra": st.verify_audit()})
        saida[nome] = lado
    _anexar(registro, {**base, "t": t, "vela": datetime.fromtimestamp(t / 1000, timezone.utc).isoformat()[:16],
                       "atraso_min": atraso_min, "lacunas": lacunas, "velas_contiguas": contiguas,
                       "precos": {s: float(q.price) for s, q in quotes.items()}, "lados": saida})
    ultimo_arq.write_text(json.dumps({"t": t}))
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "congelar":
        print(json.dumps({k: v for k, v in congelar(Path(sys.argv[2])).items() if k != "arquivos"}))
        sys.exit(0)
    if sys.argv[1] == "cadeia":
        print(verificar_cadeia(Path(sys.argv[2])))
        sys.exit(0)
    ag = None
    if "--agora" in sys.argv:
        ag = datetime.fromisoformat(sys.argv[sys.argv.index("--agora") + 1])
    sys.exit(ciclo(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), ag))
