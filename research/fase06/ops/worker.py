"""Fase 06 — trabalhador de teste prospectivo em SIMULAÇÃO (24 h/dia na VPS).

O que faz, a cada hora:
1. enfileira a tarefa da hora (fila em SQLite; tarefa idempotente pela hora do candle);
2. baixa da API pública os candles de 1 h fechados que faltam (sem chave, sem custo);
3. calcula, para cada configuração congelada em configs.json, a posição alvo e atualiza uma carteira
   de papel (custos do cenário normal), gravando cada passo;
4. grava checkpoint atômico (arquivo temporário + os.replace) e o batimento (heartbeat.json).

Recuperação: ao reiniciar (systemd Restart=always) relê o checkpoint e processa as horas que faltaram.
Segurança: não importa nenhum módulo de ordens, não lê credencial, não altera limite de risco nem
estratégia de produção. As configurações vêm de configs.json, escrito por pessoa; nada é promovido aqui.

Fase 06.3: instância única (trava de arquivo), limite diário de consumo, falhas.jsonl, alertas, log rotativo,
`--saude` para Docker/systemd e registro prospectivo completo (research/fase063/operacao).

Uso: python research/fase06/ops/worker.py [--uma-vez | --saude | --status | --pronto]
"""
from __future__ import annotations

import hashlib
import json
import os
import signal
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent / "fase061"))
sys.path.insert(0, str(HERE.parent.parent / "fase063" / "operacao"))
import lab  # noqa: E402
import registro_prospectivo as rp  # noqa: E402
import supervisao as sv  # noqa: E402
from forward import Forward  # noqa: E402

VERSION = "?"
RUNTIME = Path(os.environ.get("PALACIO_PESQUISA_DIR", HERE.parent / "runtime"))
CONFIGS = Path(os.environ.get("PALACIO_PESQUISA_CONFIGS", HERE / "configs.json"))
API = "https://data-api.binance.vision/api/v3/klines"
HOUR = 3_600_000
HISTORY = 400 * 24  # candles de 1 h mantidos por ativo (suficiente para média de 300 dias no diário)
STOP = False
CONSUMO: sv.Consumo | None = None


def _stop(*_):
    global STOP
    STOP = True


def db() -> sqlite3.Connection:
    RUNTIME.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(RUNTIME / "prospectivo.sqlite"))
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript("""
    CREATE TABLE IF NOT EXISTS candles (simbolo TEXT, t INTEGER, o REAL, h REAL, l REAL, c REAL, v REAL, qv REAL,
                                        PRIMARY KEY (simbolo, t));
    CREATE TABLE IF NOT EXISTS fila (hora INTEGER PRIMARY KEY, estado TEXT NOT NULL CHECK (estado IN ('pendente','feito','erro')),
                                     tentativas INTEGER NOT NULL DEFAULT 0, erro TEXT);
    CREATE TABLE IF NOT EXISTS passos (config TEXT, hora INTEGER, posicao REAL, retorno_liquido REAL, patrimonio REAL,
                                       PRIMARY KEY (config, hora));
    """)
    return con


def fetch_missing(con: sqlite3.Connection, symbol: str, now_ms: int) -> int:
    last = con.execute("SELECT MAX(t) FROM candles WHERE simbolo = ?", (symbol,)).fetchone()[0]
    start = (last + HOUR) if last else now_ms - HISTORY * HOUR
    added = 0
    while start <= now_ms - HOUR:  # candle que começa em start fecha em start + 1 h
        url = f"{API}?symbol={symbol}&interval=1h&startTime={start}&limit=1000"
        if CONSUMO is not None:
            page = json.loads(CONSUMO.baixar(url))
        else:
            with urllib.request.urlopen(url, timeout=30) as r:
                page = json.loads(r.read())
        page = [k for k in page if k[6] < now_ms]  # só candles fechados
        if not page:
            break
        con.executemany("INSERT OR IGNORE INTO candles VALUES (?,?,?,?,?,?,?,?)",
                        [(symbol, k[0], *(float(x) for x in k[1:6]), float(k[7])) for k in page])
        added += len(page)
        start = page[-1][0] + HOUR
    con.execute("DELETE FROM candles WHERE simbolo = ? AND t < ?", (symbol, now_ms - (HISTORY + 48) * HOUR))
    con.commit()
    return added


def bars(con: sqlite3.Connection, symbol: str) -> lab.Bars:
    rows = np.array(con.execute("SELECT t,o,h,l,c,v,qv FROM candles WHERE simbolo = ? ORDER BY t", (symbol,)).fetchall(), dtype=float)
    return lab.Bars(symbol, "1h", rows[:, 0].astype(np.int64), *(rows[:, i] for i in range(1, 7)))


def load_checkpoint() -> dict:
    p = RUNTIME / "checkpoint.json"
    return json.loads(p.read_text("utf-8")) if p.exists() else {"carteiras": {}}


def save_checkpoint(state: dict) -> None:
    tmp = RUNTIME / "checkpoint.json.tmp"
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), "utf-8")
    os.replace(tmp, RUNTIME / "checkpoint.json")  # atômico: nunca fica meio escrito


def heartbeat(status: str, extra: dict | None = None) -> None:
    tmp = RUNTIME / "heartbeat.json.tmp"
    tmp.write_text(json.dumps({"ts": time.time(), "estado": status, **(extra or {})}, ensure_ascii=False), "utf-8")
    os.replace(tmp, RUNTIME / "heartbeat.json")


def audit_log(event: str, **data) -> None:
    """Registro auditável encadeado: cada linha guarda o hash da anterior; adulterar uma linha quebra a cadeia.
    Também sai no stdout (journald)."""
    path = RUNTIME / "auditoria.jsonl"
    prev = "0" * 64
    if path.exists():
        with path.open("rb") as f:
            f.seek(max(0, path.stat().st_size - 4096))
            last = f.read().splitlines()[-1:] or [b""]
        if last[0]:
            prev = json.loads(last[0])["hash"]
    rec = {"ts": time.time(), "evento": event, **data, "anterior": prev}
    rec["hash"] = hashlib.sha256(json.dumps(rec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps({"evento": event, **data}, ensure_ascii=False), flush=True)


def verify_audit_log(path: Path) -> bool:
    prev = "0" * 64
    for line in path.read_text("utf-8").splitlines():
        rec = json.loads(line)
        h = rec.pop("hash")
        if rec["anterior"] != prev or hashlib.sha256(json.dumps(rec, sort_keys=True, ensure_ascii=False).encode()).hexdigest() != h:
            return False
        prev = h
    return True


def version() -> str:
    v = os.environ.get("PALACIO_VERSAO")
    if v:
        return v
    import subprocess
    out = subprocess.run(["git", "-C", str(HERE), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return out.stdout.strip() or "desconhecida"


def forward_step(fw: Forward, cfg: dict, key: str, b: lab.Bars, target: np.ndarray, now_ms: int) -> None:
    """Registra a previsão ANTES do resultado e liquida as previsões cujo período já terminou.
    A previsão vale para o primeiro candle que ainda não começou (latência de 1 candle, conservador):
    decidida no fechamento de t, aplicada de abertura(t+2) a abertura(t+3)."""
    step_ms = lab.TF_HOURS[b.tf] * HOUR
    start = int(b.t[-1]) + 2 * step_ms
    if now_ms < start:
        pid = fw.predict(now_ms=now_ms, config=key, version=VERSION, hypothesis=cfg.get("hipotese", "observacao_prospectiva"),
                         target_start_ms=start, target_end_ms=start + step_ms, position=float(target[-1]), probability=None,
                         evidence={"decidido_no_fechamento_de": int(b.t[-1]), "familia": cfg["familia"], "parametro": cfg["parametro"]})
        if pid is not None:
            closes = np.ascontiguousarray(b.c, dtype=np.float64).tobytes()
            rp.detalhar(fw.db, pid, dados={
                "fonte": "Binance data-api (público)", "candles_considerados": int(len(b)), "timeframe": b.tf,
                "primeiro_candle_utc": rp._utc(int(b.t[0])), "ultimo_candle_fechado_utc": rp._utc(int(b.t[-1])),
                "sha256_fechamentos": hashlib.sha256(closes).hexdigest(),
                "regra": {k: cfg[k] for k in ("nome", "versao", "inicio_observacao_utc") if k in cfg}},
                motivo=f"regra congelada {cfg['familia']} {cfg['parametro']} em {b.tf}: posição {float(target[-1]):.0f} "
                       f"no fechamento de {rp._utc(int(b.t[-1]))}",
                agentes=cfg.get("agentes", []))
    idx = {int(t): i for i, t in enumerate(b.t)}
    cpu = lab.cost_per_unit(b, "normal")
    prev_pos = 0.0
    for pid, config, a0, a1, pos in fw.db.execute(
            "SELECT p.id, p.config, p.alvo_inicio_ms, p.alvo_fim_ms, p.posicao FROM previsoes p WHERE p.config = ? ORDER BY p.alvo_inicio_ms", (key,)).fetchall():
        i, j = idx.get(a0), idx.get(a1)
        if i is not None and j is not None and a1 <= now_ms:
            fw.settle(now_ms=now_ms, prediction_id=pid, gross_return=float(b.o[j] / b.o[i] - 1), cost=float(abs(pos - prev_pos) * cpu[i]))
        prev_pos = pos


def step(con: sqlite3.Connection, hour_ms: int, configs: list[dict], state: dict, fw: Forward | None = None) -> None:
    by_symbol: dict[str, lab.Bars] = {}
    for cfg in configs:
        sym = cfg["ativo"]
        if sym not in by_symbol:
            fetch_missing(con, sym, hour_ms + HOUR)
            by_symbol[sym] = bars(con, sym)
        b = lab.resample(by_symbol[sym], cfg["tf"])
        param = tuple(cfg["parametro"]) if isinstance(cfg["parametro"], list) else cfg["parametro"]
        target = lab.signal(cfg["familia"], b, param)
        res = lab.simulate(b, target, "normal")
        key = f'{cfg["familia"]}/{cfg["tf"]}/{sym}/{json.dumps(cfg["parametro"])}'
        wallet = state["carteiras"].setdefault(key, {"patrimonio": 10_000.0, "ultimo_t": int(b.t[-2]) if len(b) > 1 else 0})
        new = np.flatnonzero(b.t > wallet["ultimo_t"])
        new = new[new < len(b) - 1]  # o retorno do último candle só existe quando o próximo abrir
        for i in new:
            wallet["patrimonio"] *= 1 + float(res.net[i])
            con.execute("INSERT OR IGNORE INTO passos VALUES (?,?,?,?,?)", (key, int(b.t[i]), float(res.pos[i]), float(res.net[i]), wallet["patrimonio"]))
            wallet["ultimo_t"] = int(b.t[i])
        if fw is not None:
            forward_step(fw, cfg, key, b, target, int(time.time() * 1000))
    con.commit()


def main() -> None:
    if "--saude" in sys.argv:  # vivacidade: o processo está de pé (Docker reinicia se falhar)
        ok, info = sv.saude(RUNTIME)
        print(json.dumps({"saudavel": ok, **info}, ensure_ascii=False))
        sys.exit(0 if ok else 1)
    if "--status" in sys.argv or "--pronto" in sys.argv:  # prontidão: já analisa com dados frescos (somente leitura)
        st = sv.status(RUNTIME)
        print(json.dumps(st, ensure_ascii=False, indent=1 if "--status" in sys.argv else None))
        sys.exit(0 if st["pronto_para_analisar"] or "--status" in sys.argv else 1)
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    try:
        with sv.InstanciaUnica(RUNTIME):
            _run()
    except sv.InstanciaJaAtiva as exc:
        print(json.dumps({"evento": "instancia_ja_ativa", "detalhe": str(exc)}, ensure_ascii=False), flush=True)
        sys.exit(3)


def _run() -> None:
    global VERSION, CONSUMO
    VERSION = version()
    CONSUMO = sv.Consumo(RUNTIME)
    log = sv.log_rotativo(RUNTIME)
    con = db()
    configs = json.loads(CONFIGS.read_text("utf-8"))["configuracoes"] if CONFIGS.exists() else []
    state = load_checkpoint()
    fw = Forward(RUNTIME / "prospectivo_previsoes.sqlite")
    fw.start(int(time.time() * 1000))
    derivadas = rp.completar_antigas(fw.db)
    if derivadas:
        audit_log("detalhe_derivado", previsoes=derivadas)
    log.info("inicio versao=%s configuracoes=%d", VERSION, len(configs))
    heartbeat("iniciado", {"configuracoes": len(configs)})
    audit_log("inicio", configuracoes=len(configs), checkpoint_carteiras=len(state["carteiras"]))
    while not STOP:
        now = int(time.time() * 1000)
        hour = now - now % HOUR - HOUR  # último candle de 1 h fechado
        con.execute("INSERT OR IGNORE INTO fila (hora, estado) VALUES (?, 'pendente')", (hour,))
        con.commit()
        for (h,) in con.execute("SELECT hora FROM fila WHERE estado != 'feito' AND tentativas < 5 ORDER BY hora").fetchall():
            try:
                step(con, h, configs, state, fw)
                save_checkpoint(state)
                con.execute("UPDATE fila SET estado = 'feito' WHERE hora = ?", (h,))
                audit_log("hora_processada", hora=h, carteiras={k: round(w["patrimonio"], 2) for k, w in state["carteiras"].items()})
            except Exception as exc:  # erro registrado e tentado de novo na próxima volta
                con.execute("UPDATE fila SET estado = 'erro', tentativas = tentativas + 1, erro = ? WHERE hora = ?", (repr(exc)[:500], h))
                audit_log("erro", hora=h, erro=repr(exc)[:500])
                sv.registrar_falha(RUNTIME, "hora", repr(exc), hora=h)
                log.error("hora %s falhou: %r", h, exc)
                tent = con.execute("SELECT tentativas FROM fila WHERE hora = ?", (h,)).fetchone()[0]
                if isinstance(exc, sv.LimiteDeConsumo) or tent >= 5:
                    sv.alertar(RUNTIME, f"hora {rp._utc(h)} falhou {tent}x: {repr(exc)[:200]}")
            con.commit()
        agora = int(time.time() * 1000)
        _gravar_json("relatorios_prospectivos.json", rp.relatorios(fw.db, agora))
        _gravar_json("historico_previsoes.json", rp.linhas(fw.db))
        heartbeat("ok", {"ultima_hora": hour, "configuracoes": len(configs), "versao": VERSION,
                         "consumo": CONSUMO.estado(), "fila_pendente": con.execute(
                             "SELECT COUNT(*) FROM fila WHERE estado != 'feito'").fetchone()[0]})
        try:  # Fase 06.4: estado detalhado para o painel (prontidão, último ciclo, próxima execução, erros, idade)
            _gravar_json("status.json", sv.status(RUNTIME))
        except Exception as exc:  # noqa: BLE001 — o painel fica sem detalhe, o ciclo não para
            log.warning("status.json não gravado: %r", exc)
        log.info("ciclo ok hora=%s", hour)
        if "--uma-vez" in sys.argv:
            break
        _esperar_ate(proximo_ciclo_ms(int(time.time() * 1000)))
    heartbeat("parado")
    audit_log("parada")


def proximo_ciclo_ms(agora_ms: int) -> int:
    """2 min depois do fechamento do próximo candle de 1 h."""
    return agora_ms - agora_ms % HOUR + HOUR + 120_000


def _esperar_ate(alvo_ms: int, agora=time.time, dormir=time.sleep) -> None:
    """Espera pelo RELÓGIO DE PAREDE (Fase 06.4). Antes contava iterações de sleep(1): com o PC em espera
    (suspensão) o tempo suspenso não contava e o ciclo das 04:02 de 14/12 não rodou. Agora, ao acordar,
    o trabalhador vê que o horário passou e roda na hora."""
    while not STOP and agora() * 1000 < alvo_ms:
        dormir(min(1.0, max(0.0, alvo_ms / 1000 - agora())))


def _gravar_json(nome: str, dados) -> None:
    tmp = RUNTIME / (nome + ".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=1), "utf-8")
    os.replace(tmp, RUNTIME / nome)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
