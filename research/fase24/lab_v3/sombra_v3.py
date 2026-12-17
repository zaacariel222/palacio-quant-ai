"""Fase 24-H — executor em SOMBRA da confirmação prospectiva do Lab V3 (PRE_REGISTRO_V3.md §2).

    python sombra_v3.py DADOS REGISTRO ESCOLHAS_V3.json

- Só dados públicos (data-api.binance.vision), sem chave, sem credenciais, sem acesso à carteira oficial ou ao Testnet.
- A cada execução: (1) atualiza candles FECHADOS de 1 d e 4 h de todos os pares elegíveis (lista da exchangeInfo pública,
  mesmas regras da Fase 22); (2) refaz a simulação de H1–H6 e do comprar-e-manter desde 2027-01-04 com os parâmetros
  congelados; (3) confere que os dias já registrados não mudaram (se mudarem, registra DIVERGÊNCIA, nunca reescreve);
  (4) acrescenta uma linha ao registro encadeado por hash.
- Antes de 180 dias e 30 operações o estado é "em observação": nenhum teste estatístico é calculado aqui (evita espiar).
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

import motor_v3 as M

API = "https://data-api.binance.vision/api/v3"
INICIO = int(datetime(2027, 1, 4, tzinfo=timezone.utc).timestamp() * 1000)
DESDE = int(datetime(2018, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
PASSO = {"1d": 86_400_000, "4h": 14_400_000}
JA_EXAMINADOS = {"BTC", "ETH", "SOL", "BNB", "XRP", "ADA"}
ESTAVEIS_FIAT = {
    "USDC", "BUSD", "TUSD", "USDP", "PAX", "DAI", "FDUSD", "UST", "USTC", "USDS", "USDSB", "SUSD", "AEUR", "EUR",
    "EURI", "GBP", "AUD", "TRY", "BRL", "RUB", "UAH", "NGN", "ZAR", "PLN", "RON", "ARS", "JPY", "MXN", "COP", "CZK",
    "IDRT", "BIDR", "BKRW", "XUSD", "USD1", "BFUSD", "RLUSD", "PYUSD", "PAXG", "WBTC", "WBETH", "BETH",   # = Fase 22
    "U", "USDE", "RWUSD", "KGST", "USDSOLD"}                         # Emenda 2 do V3 (17/12/2026)
DIAS_MIN, OPS_MIN = 180, 30


def base_elegivel(base: str, cotacao: str) -> bool:
    return (cotacao == "USDT" and base not in JA_EXAMINADOS and base not in ESTAVEIS_FIAT
            and not base.endswith(("UP", "DOWN", "BULL", "BEAR")))


def _get(caminho, abrir=urllib.request.urlopen):
    for tent in range(5):
        try:
            with abrir(f"{API}/{caminho}", timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 400:          # par inexistente/deslistado: sem dados, sem nova tentativa
                return []
            time.sleep(3 * (tent + 1))
        except Exception:
            time.sleep(3 * (tent + 1))
    raise RuntimeError(f"falha de coleta: {caminho.split('?')[0]}")


def candles_fechados(linhas: list, agora_ms: int) -> list:
    """Só candles cujo fechamento (k[6]) já passou."""
    return [k for k in linhas if int(k[6]) < agora_ms]


def atualizar(dados: Path, agora_ms: int, get=_get, pausa=0.1) -> dict:
    info = get("exchangeInfo")
    elegiveis = {s["symbol"] for s in info["symbols"] if base_elegivel(s["baseAsset"], s["quoteAsset"])}
    resumo = {"pares_exchangeinfo": len(elegiveis), "novos": 0, "linhas": 0}
    for iv in ("1d", "4h"):
        pasta = dados / iv; pasta.mkdir(parents=True, exist_ok=True)
        conhecidos = {a.name[:-len(f"_{iv}.csv")] for a in pasta.glob(f"*_{iv}.csv")}
        conhecidos = {s for s in conhecidos if not (s.endswith("USDT") and s[:-4] in ESTAVEIS_FIAT)}   # Emenda 2
        for s in sorted(conhecidos | elegiveis):
            arq = pasta / f"{s}_{iv}.csv"
            t = DESDE
            if arq.exists() and arq.stat().st_size:
                t = int(arq.read_text().strip().splitlines()[-1].split(",")[0]) + PASSO[iv]
            elif iv == "1d":
                resumo["novos"] += 1
            with open(arq, "a", newline="") as f:
                w = csv.writer(f)
                while t < agora_ms:
                    q = urllib.parse.urlencode({"symbol": s, "interval": iv, "startTime": t, "limit": 1000})
                    try:
                        d = candles_fechados(get(f"klines?{q}"), agora_ms)
                    except RuntimeError:
                        break
                    if not d:
                        break
                    for k in d:
                        w.writerow([k[0], k[1], k[2], k[3], k[4], k[5], k[7]]); resumo["linhas"] += 1
                    t = int(d[-1][0]) + PASSO[iv]
                    time.sleep(pausa)
    return resumo


def simular_tudo(dados: Path, esc: dict) -> dict:
    p = M.Painel.ler(dados / "1d", "_1d.csv")
    ini = int(np.searchsorted(p.t, INICIO))
    if ini >= len(p.t):
        return {}
    ok, liq = M.elegiveis(p)
    e1, e2, e3, e6 = esc["H1"], esc["H2"], esc["H3"], esc["H6"]
    W1 = M.h1(p, ok, liq, e1["N"], e1["A"]); W2 = M.h2(p, ok, liq, e2["K"], e2["L"]); W3 = M.h3(p, ok, liq, e3["M"])
    p4 = M.Painel.ler(dados / "4h", "_4h.csv")
    W4 = M.h3(p, ok, liq, e3["M"], M.filtro_4h(p, p4))
    W5 = M.h5(W1, W2, W3)
    out = {}
    for nome, W in (("H1", W1), ("H2", W2), ("H3", W3), ("H4", W4), ("H5", W5)):
        out[nome] = M.simular(p, W, ini)
    base = np.full(len(p.t), np.nan); base[ini:] = M.retornos(out["H5"]["patrimonio"], ini)
    out["H6"] = M.simular(p, W5, ini, escala=M.escala_h6(e6["V"], base))
    bh = np.zeros(p.c.shape); sel = M.top_liquidos(ok[ini], liq[ini], 20)
    bh[ini:, sel] = 1.0 / 20
    out["comprar_e_manter_top20"] = M.simular(p, bh, ini, banda=1e12)
    return {"t": p.t[ini:], "res": {k: (v["patrimonio"][ini:], v["saidas"], v["entradas"]) for k, v in out.items()}}


def _hash(x) -> str:
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def registrar(registro: Path, sim: dict, agora_iso: str) -> dict:
    registro.mkdir(parents=True, exist_ok=True)
    arq = registro / "registro.jsonl"
    linhas = [json.loads(x) for x in arq.read_text(encoding="utf-8").splitlines()] if arq.exists() else []
    prev = linhas[-1]["hash"] if linhas else "0" * 64
    divergencias = []
    if sim:
        atual = {nome: dict(zip((int(x) for x in sim["t"]), v[0].tolist())) for nome, v in sim["res"].items()}
        for x in linhas:                                   # cada linha antiga registrou o patrimônio do seu último dia
            d = x.get("ultimo_dia_fechado")
            for nome, e in (x.get("estrategias") or {}).items():
                v = atual.get(nome, {}).get(d)
                if v is not None and abs(v - e["patrimonio"]) > 1e-7:
                    divergencias.append({"estrategia": nome, "dia": d, "registrado": e["patrimonio"], "recalculado": round(v, 8)})
    corpo = {"executado_em": agora_iso, "inicio_confirmacao": INICIO, "divergencias": divergencias[:50]}
    if sim:
        n_dias = len(sim["t"])
        corpo["ultimo_dia_fechado"] = int(sim["t"][-1]); corpo["dias"] = n_dias
        corpo["estrategias"] = {}
        for nome, (pl, saidas, entradas) in sim["res"].items():
            dd = float((pl / np.maximum.accumulate(pl) - 1).min())
            corpo["estrategias"][nome] = {
                "patrimonio": round(float(pl[-1]), 8), "retorno_pct": round(float(pl[-1] - 1) * 100, 4),
                "queda_maxima_pct": round(dd * 100, 4), "operacoes_completas": saidas, "entradas": entradas,
                "situacao": ("em observação" if n_dias < DIAS_MIN or saidas < OPS_MIN else "pronta para avaliação (Fase V3)")}
    else:
        corpo["situacao"] = "aguardando 2027-01-04 (só atualização de dados)"
    corpo["prev"] = prev
    corpo["hash"] = _hash({k: v for k, v in corpo.items() if k != "hash"})
    with open(arq, "a", encoding="utf-8") as f:
        f.write(json.dumps(corpo, ensure_ascii=False) + "\n")
    return corpo


def verificar_cadeia(arq: Path) -> bool:
    prev = "0" * 64
    for x in arq.read_text(encoding="utf-8").splitlines():
        c = json.loads(x)
        if c["prev"] != prev or c["hash"] != _hash({k: v for k, v in c.items() if k != "hash"}):
            return False
        prev = c["hash"]
    return True


def main(dados, registro, escolhas):
    dados, registro = Path(dados), Path(registro)
    agora = datetime.now(timezone.utc)
    esc = json.loads(Path(escolhas).read_text(encoding="utf-8"))["escolhas"] if Path(escolhas).exists() else None
    if esc is None and agora.timestamp() * 1000 >= INICIO:
        raise SystemExit("ESCOLHAS_V3.json ausente: a confirmação não pode começar sem parâmetros congelados")
    if (registro / "registro.jsonl").exists() and not verificar_cadeia(registro / "registro.jsonl"):
        raise SystemExit("cadeia de hash do registro inválida: nada foi gravado")
    r = atualizar(dados, int(agora.timestamp() * 1000))
    sim = simular_tudo(dados, esc) if agora.timestamp() * 1000 >= INICIO + 86_400_000 else {}
    corpo = registrar(registro, sim, agora.isoformat())
    print(json.dumps({"coleta": r, **corpo}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:4])
