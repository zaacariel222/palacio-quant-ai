"""Fase 10 — exportação dos sinais individuais dos 24 agentes, só para pesquisa (auditoria de contribuição).

Contrato: AGENT_SIGNALS_EXPORT.md (raiz do repositório). Garantias:
  - SOMENTE LEITURA: conexão PostgreSQL em modo read-only; nenhum registro original é alterado.
  - REPRODUTÍVEL: janela [inicio, fim) fixa, ordenação determinística, candles fechados da API pública e manifesto
    com SHA-256 de cada arquivo; a mesma janela gera os mesmos bytes.
  - SEM DADOS PESSOAIS: as reuniões são do sistema (não há conta de cliente nelas) e os textos passam por um filtro
    que remove e-mails, UUIDs, tokens, chaves e endereços IP. Nenhuma credencial é lida.
  - FORA DO GIT: a saída vai para uma pasta da VPS (padrão /var/lib/palacio-exportacoes), nunca para o repositório.
Uso (contêiner descartável na VPS):
  python -m research.fase10.exportar_sinais --inicio 2026-12-13T00:00 --fim 2026-12-15T00:00 --saida /exportacoes
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import statistics
import urllib.request
from datetime import datetime, timedelta, timezone

ESQUEMA = "1.0"
HORA_MS = 3_600_000
HORIZONTES = (1, 4, 24)
CUSTO_IDA_VOLTA_PCT = 0.30  # taxa 0,10% + derrapagem 0,05% em cada ponta (premissa do laboratório da Fase 06)
CAMPOS = ["schema_version", "meeting_id", "cycle_id", "agent_id", "agente", "modo", "modelo", "ativo", "intervalo",
          "ts_utc", "status", "sinal", "confianca", "regime_tendencia", "volatilidade_24h_pct", "justificativa",
          "incertezas", "vetos_do_agente", "decisao_conselho", "decisao_justificativa", "tipo_wait", "evento",
          "vetos_risco", "risco_aprovado", "ordem_executada", "versao_codigo", "versao_agente",
          "custo_ia_reuniao_usd", "custo_ida_volta_estimado_pct", "preco_referencia",
          *[f"retorno_{h}h_pct" for h in HORIZONTES], *[f"acerto_direcao_{h}h" for h in HORIZONTES],
          "retorno_liquido_24h_pct"]

_FILTROS = [
    (re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "[email removido]"),
    (re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"), "[id removido]"),
    (re.compile(r"eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+"), "[token removido]"),
    (re.compile(r"(?i)bearer\s+\S+"), "[token removido]"),
    (re.compile(r"\b(sk|pk|key|api)[-_][\w-]{16,}\b", re.I), "[chave removida]"),
    (re.compile(r"\b[0-9a-fA-F]{40,}\b"), "[chave removida]"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "[ip removido]"),
]


def sanitizar(texto, limite: int = 600):
    if texto is None:
        return None
    t = str(texto)
    for rx, troca in _FILTROS:
        t = rx.sub(troca, t)
    return t[:limite]


def _ms(iso: str) -> int:
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def contexto_mercado(fech: dict[int, float], hora_ms: int, agora_ms: int) -> dict:
    """Preço de referência = fechamento do candle encerrado na hora da reunião; resultados só de candles fechados."""
    ref_aberto = hora_ms - HORA_MS
    ref = fech.get(ref_aberto)
    out = {"preco_referencia": ref, "regime_tendencia": None, "volatilidade_24h_pct": None}
    out.update({f"retorno_{h}h_pct": None for h in HORIZONTES})
    if ref is None:
        return out
    hist = [fech[t] for t in range(ref_aberto - 99 * HORA_MS, ref_aberto + 1, HORA_MS) if t in fech]
    if len(hist) == 100:
        out["regime_tendencia"] = "alta" if ref > sum(hist) / 100 else "baixa"
    ult = [fech[t] for t in range(ref_aberto - 24 * HORA_MS, ref_aberto + 1, HORA_MS) if t in fech]
    if len(ult) == 25:
        out["volatilidade_24h_pct"] = round(statistics.pstdev([b / a - 1 for a, b in zip(ult, ult[1:])]) * 100, 4)
    for h in HORIZONTES:
        alvo = ref_aberto + h * HORA_MS
        if alvo in fech and alvo + HORA_MS <= agora_ms:   # só candle já fechado
            out[f"retorno_{h}h_pct"] = round((fech[alvo] / ref - 1) * 100, 4)
    return out


def _acerto(sinal, ret):
    if ret is None or sinal not in ("BUY", "SELL"):
        return None
    return ret > 0 if sinal == "BUY" else ret < 0


def linhas(reunioes: list[dict], candles: dict[str, dict[int, float]], numeros: dict[str, int], agora_ms: int) -> list[dict]:
    out = []
    for m in reunioes:
        hora_ms = _ms(m["at"]) // HORA_MS * HORA_MS
        mercado = contexto_mercado(candles.get(m["symbol"], {}), hora_ms, agora_ms)
        dec = m.get("decision") or {}
        vers = m.get("versoes") or {}
        for r in m["reports"]:
            nome = r["agent"]
            sinal = r.get("signal")
            linha = {
                "schema_version": ESQUEMA, "meeting_id": m["id"], "cycle_id": m.get("cycle_id"),
                "agent_id": f"{numeros[nome]:02d}_{nome.lower()}" if nome in numeros else nome.lower(),
                "agente": nome, "modo": r.get("mode"), "modelo": r.get("model"), "ativo": m["symbol"],
                "intervalo": m.get("interval"), "ts_utc": m["at"], "status": r.get("status"), "sinal": sinal,
                "confianca": r.get("confidence"),  # o sistema ainda não produz confiança: fica nulo
                "justificativa": sanitizar(r.get("summary")),
                "incertezas": [sanitizar(x, 300) for x in r.get("uncertainties") or []],
                "vetos_do_agente": [sanitizar(x, 300) for x in r.get("objections") or []],
                "decisao_conselho": dec.get("action"), "decisao_justificativa": sanitizar(dec.get("rationale")),
                "tipo_wait": m.get("tipo_wait"), "evento": sanitizar(m.get("evento"), 300),
                "vetos_risco": [sanitizar(x, 300) for x in m.get("risk_reasons") or []],
                "risco_aprovado": m.get("risk_approved"), "ordem_executada": m.get("fill") is not None,
                "versao_codigo": vers.get("codigo"), "versao_agente": (vers.get("agentes") or {}).get(nome),
                "custo_ia_reuniao_usd": m.get("ai_cost_usd"), "custo_ida_volta_estimado_pct": CUSTO_IDA_VOLTA_PCT,
                **mercado,
            }
            for h in HORIZONTES:
                linha[f"acerto_direcao_{h}h"] = _acerto(sinal, linha[f"retorno_{h}h_pct"])
            r24 = linha["retorno_24h_pct"]
            linha["retorno_liquido_24h_pct"] = (round((r24 if sinal == "BUY" else -r24) - CUSTO_IDA_VOLTA_PCT, 4)
                                                if r24 is not None and sinal in ("BUY", "SELL") else None)
            out.append({k: linha[k] for k in CAMPOS})
    out.sort(key=lambda x: (x["ts_utc"], x["ativo"], x["agent_id"]))
    return out


def para_csv(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CAMPOS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v for k, v in r.items()})
    return buf.getvalue().encode("utf-8")


def para_jsonl(rows: list[dict]) -> bytes:
    return "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode("utf-8")


def baixar_candles(simbolo: str, inicio_ms: int, fim_ms: int) -> dict[int, float]:
    out, t = {}, inicio_ms
    while t < fim_ms:
        url = (f"https://data-api.binance.vision/api/v3/klines?symbol={simbolo}&interval=1h"
               f"&startTime={t}&endTime={fim_ms}&limit=1000")
        with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "research-export/1.0"}),
                                    timeout=20) as resp:
            lote = json.loads(resp.read())
        if not lote:
            break
        out.update({int(k[0]): float(k[4]) for k in lote})
        t = int(lote[-1][0]) + HORA_MS
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fim", required=True)
    ap.add_argument("--saida", default="/var/lib/palacio-exportacoes")
    a = ap.parse_args()
    inicio = datetime.fromisoformat(a.inicio).replace(tzinfo=timezone.utc)
    fim = datetime.fromisoformat(a.fim).replace(tzinfo=timezone.utc)
    import psycopg
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.read_only = True  # preserva os registros originais
        cur = conn.execute("SELECT id, payload FROM audit WHERE event='meeting' AND created_at >= %s AND created_at < %s "
                           "ORDER BY id", (inicio.isoformat(), fim.isoformat()))
        brutos = cur.fetchall()
    reunioes = [json.loads(p) for _, p in brutos]
    from palacio.agents.registry import load_agents
    numeros = {n: c.number for n, c in load_agents(os.environ.get("PALACIO_CONFIG_DIR", "config")).items()}
    agora_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    # Resultados até 24 h depois do fim, limitados a agora; o manifesto registra o corte.
    corte_ms = min(int((fim + timedelta(hours=25)).timestamp() * 1000), agora_ms)
    candles = {s: baixar_candles(s, int(inicio.timestamp() * 1000) - 101 * HORA_MS, corte_ms)
               for s in sorted({m["symbol"] for m in reunioes})}
    rows = linhas(reunioes, candles, numeros, corte_ms // HORA_MS * HORA_MS)
    pasta = os.path.join(a.saida, f"sinais_{inicio:%Y%m%dT%H%M}_{fim:%Y%m%dT%H%M}")
    os.makedirs(pasta, exist_ok=True)
    arquivos = {"sinais.jsonl": para_jsonl(rows), "sinais.csv": para_csv(rows)}
    for nome, dados in arquivos.items():
        with open(os.path.join(pasta, nome), "wb") as f:
            f.write(dados)
    manifesto = {
        "schema_version": ESQUEMA, "janela_utc": [inicio.isoformat(), fim.isoformat()],
        "corte_resultados_utc": datetime.fromtimestamp(corte_ms / 1000, timezone.utc).isoformat(),
        "reunioes": len(reunioes), "linhas": len(rows), "agentes": sorted({r["agente"] for r in rows}),
        "origem": "tabela audit (event=meeting), leitura somente; candles 1h públicos de data-api.binance.vision",
        "audit_ids": [brutos[0][0], brutos[-1][0]] if brutos else None,
        "sha256_registros_origem": hashlib.sha256(b"".join(p.encode() for _, p in brutos)).hexdigest(),
        "sha256": {n: hashlib.sha256(d).hexdigest() for n, d in arquivos.items()},
        "aviso": "somente pesquisa; sinais registrados em simulação; não é recomendação nem prova de rentabilidade",
    }
    with open(os.path.join(pasta, "manifesto.json"), "w", encoding="utf-8") as f:
        json.dump(manifesto, f, ensure_ascii=False, indent=2, sort_keys=True)
    print(json.dumps({k: manifesto[k] for k in ("reunioes", "linhas", "sha256")}, ensure_ascii=False), pasta)


if __name__ == "__main__":
    main()
