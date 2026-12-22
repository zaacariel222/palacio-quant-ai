"""Coletor MANUAL de candles diários FECHADOS de BTCUSDT/ETHUSDT para a validação prospectiva (somente leitura, dados públicos).
Regras: executado só sob demanda pelo operador, com confirmação digitada (não roda agendado nem sem terminal), NUNCA na VPS;
host e rota fixos; <= 1 requisição por segundo; no máximo 10 requisições por execução; sem credenciais; nenhuma tentativa repetida.
Grava em arquivo local append-only com hash encadeado, FORA do repositório. Recusa dado anterior a 2026-12-16 00:00 UTC, candle não fechado,
lacuna e dado já gravado diferente (adulteração)."""
import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

DIA = 86_400_000
INICIO_MS = 1_797_379_200_000          # 2026-12-16 00:00 UTC
SIMBOLOS = ("BTCUSDT", "ETHUSDT")
HOST = "data-api.binance.vision"       # espelho público de dados de mercado (somente leitura)
ROTA = "/api/v3/klines"
MAX_REQUISICOES = 10
GENESE = "0" * 64
CAMPOS = ("open", "high", "low", "close", "volume")
AMBIENTES_PROIBIDOS = ("vps", "producao", "production", "prod")


class ErroColeta(Exception):
    pass


class ErroAnterior(ErroColeta):
    pass


class ErroAdulteracao(ErroColeta):
    pass


class ErroCadeia(ErroColeta):
    pass


class ErroLacuna(ErroColeta):
    pass


class ErroNaoFechado(ErroColeta):
    pass


def _hash(prev: str, rec: dict) -> str:
    corpo = {k: rec[k] for k in ("symbol", "open_time") + CAMPOS}
    return hashlib.sha256((prev + json.dumps(corpo, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()


def _ler(caminho):
    caminho = Path(caminho)
    if not caminho.exists():
        return []
    out = []
    for i, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), 1):
        if not linha.strip():
            raise ErroCadeia(f"linha vazia ({i})")
        try:
            out.append(json.loads(linha))
        except ValueError:
            raise ErroCadeia(f"linha {i} ilegível") from None
    return out


def _estado(recs):
    """Valida a cadeia e a continuidade por símbolo; devolve (último hash, último open_time por símbolo, índice)."""
    prev, ultimo, idx = GENESE, {}, {}
    for i, r in enumerate(recs, 1):
        try:
            ok = r["prev_hash"] == prev and r["hash"] == _hash(prev, r)
        except (KeyError, TypeError):
            ok = False
        if not ok:
            raise ErroCadeia(f"cadeia quebrada na linha {i} (adulteração, remoção ou reordenação)")
        s, t = r["symbol"], r["open_time"]
        esperado = ultimo[s] + DIA if s in ultimo else INICIO_MS
        if s not in SIMBOLOS or t != esperado:
            raise ErroCadeia(f"sequência inválida na linha {i}")
        ultimo[s] = t
        idx[(s, t)] = r
        prev = r["hash"]
    return prev, ultimo, idx


def verificar_cadeia(caminho) -> int:
    return len(_estado(_ler(caminho))[2])


def _valida(c):
    try:
        s, t = c["symbol"], int(c["open_time"])
        vals = {k: float(c[k]) for k in CAMPOS}
    except (KeyError, TypeError, ValueError):
        raise ErroColeta("candle malformado") from None
    if s not in SIMBOLOS:
        raise ErroColeta(f"símbolo fora da lista: {s}")
    if not all(math.isfinite(v) for v in vals.values()) or vals["high"] < vals["low"] or min(vals["open"], vals["high"], vals["low"], vals["close"]) <= 0 or vals["volume"] < 0:
        raise ErroColeta("valores inválidos")
    return s, t, vals


def anexar(caminho, candles, agora_ms) -> dict:
    """Tudo ou nada: valida o lote inteiro antes de gravar uma linha."""
    caminho = Path(caminho)
    prev, ultimo, idx = _estado(_ler(caminho))
    novos, repetidos, escrever = 0, 0, []
    try:
        lote = sorted(({"symbol": c["symbol"], "open_time": int(c["open_time"]), **{k: c[k] for k in CAMPOS}} for c in candles), key=lambda c: (c["symbol"], c["open_time"]))
    except (KeyError, TypeError, ValueError):
        raise ErroColeta("candle malformado") from None
    visto = {}
    for c in lote:
        s, t, vals = _valida(c)
        if t < INICIO_MS:
            raise ErroAnterior(f"candle {s} {t} anterior ao início prospectivo (2026-12-16 00:00 UTC)")
        if t % DIA != 0:
            raise ErroColeta("open_time não alinhado ao dia UTC")
        if t + DIA > agora_ms:
            raise ErroNaoFechado(f"candle {s} {t} ainda não fechado")
        chave = (s, t)
        if chave in idx or chave in visto:
            antigo = idx.get(chave) or visto[chave]
            if any(float(antigo[k]) != vals[k] for k in CAMPOS):
                raise ErroAdulteracao(f"candle {s} {t} já gravado com valores diferentes")
            repetidos += 1
            continue
        esperado = ultimo[s] + DIA if s in ultimo else INICIO_MS
        if t != esperado:
            raise ErroLacuna(f"lacuna: esperado {esperado} para {s}, recebido {t}")
        rec = {"symbol": s, "open_time": t, **vals, "prev_hash": prev}
        rec["hash"] = _hash(prev, rec)
        prev = rec["hash"]
        ultimo[s] = t
        visto[chave] = rec
        escrever.append(rec)
        novos += 1
    if escrever:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with caminho.open("a", encoding="utf-8", newline="\n") as f:                 # append-only
            for r in escrever:
                f.write(json.dumps(r, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())
    return {"novos": novos, "repetidos": repetidos}


def url(symbol, start_ms) -> str:
    return f"https://{HOST}{ROTA}?symbol={symbol}&interval=1d&startTime={int(start_ms)}&limit=1000"


def validar_url(u: str) -> str:
    p = urlsplit(u)
    q = parse_qs(p.query)
    if p.scheme != "https" or p.netloc != HOST or p.path != ROTA:
        raise ErroColeta(f"host/rota fora da lista fixa: {p.scheme}://{p.netloc}{p.path}")
    if q.get("symbol", [""])[0] not in SIMBOLOS:
        raise ErroColeta("símbolo fora da lista")
    if "startTime" in q and int(q["startTime"][0]) < INICIO_MS:
        raise ErroColeta("startTime anterior ao início prospectivo")
    return u


def _fetch_real(u: str):
    import urllib.request
    req = urllib.request.Request(validar_url(u), headers={"User-Agent": "pesquisa-somente-leitura"}, method="GET")
    with urllib.request.urlopen(req, timeout=15) as f:                               # noqa: S310 (host fixo validado)
        return json.loads(f.read().decode("utf-8"))


def parse_klines(rows, symbol):
    return [{"symbol": symbol, "open_time": int(r[0]), "open": r[1], "high": r[2], "low": r[3], "close": r[4], "volume": r[5]} for r in rows]


def coletar(caminho, fetch=_fetch_real, agora_ms=None, dormir=time.sleep) -> dict:
    import pr_spec
    pr_spec.verificar_congelamento()     # recusa se o protocolo ou o código congelado mudou
    agora = int(time.time() * 1000) if agora_ms is None else int(agora_ms)
    _, ultimo, _ = _estado(_ler(caminho))
    todos, n = [], 0
    for s in SIMBOLOS:
        ini = ultimo[s] + DIA if s in ultimo else INICIO_MS
        while ini + DIA <= agora:                                                    # só há o que pedir se existir candle fechado
            if n >= MAX_REQUISICOES:
                raise ErroColeta("limite de requisições por execução atingido")
            if n > 0:
                dormir(1.0)                                                          # <= 1 requisição por segundo
            try:
                rows = fetch(validar_url(url(s, ini)))
            except Exception as e:                                                   # noqa: BLE001
                raise ErroColeta(f"falha de rede/HTTP ({type(e).__name__}); nada foi gravado; sem nova tentativa") from None
            n += 1
            if not isinstance(rows, list):
                raise ErroColeta("resposta inesperada")
            fechados = [c for c in parse_klines(rows, s) if c["open_time"] + DIA <= agora]
            todos.extend(fechados)
            if len(rows) < 1000 or not fechados:
                break
            ini = fechados[-1]["open_time"] + DIA
    r = anexar(caminho, todos, agora)
    r["requisicoes"] = n
    return r


def main(argv=None, entrada=input) -> int:
    ap = argparse.ArgumentParser(description="Coletor manual de candles diários fechados (somente leitura). Nunca agendar; nunca na VPS.")
    ap.add_argument("--arquivo", required=True, help="arquivo local append-only (.jsonl), FORA do repositório")
    a = ap.parse_args(argv)
    if os.environ.get("PALACIO_AMBIENTE", "").lower() in AMBIENTES_PROIBIDOS:
        print("recusado: o coletor prospectivo não roda na VPS/produção", file=sys.stderr)
        return 3
    raiz = Path(__file__).resolve().parents[3]
    destino = Path(a.arquivo).resolve()
    if raiz in destino.parents:
        print("recusado: o arquivo de dados reais não pode ficar dentro do repositório", file=sys.stderr)
        return 4
    try:
        resp = entrada("Coleta MANUAL somente leitura (dados públicos). Digite CONFIRMO para executar: ")
    except EOFError:
        print("recusado: execução não interativa (o coletor nunca roda agendado)", file=sys.stderr)
        return 2
    if str(resp).strip() != "CONFIRMO":
        print("cancelado pelo operador", file=sys.stderr)
        return 2
    try:
        print(json.dumps(coletar(destino), sort_keys=True))
    except ErroColeta as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
