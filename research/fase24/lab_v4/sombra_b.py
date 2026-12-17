"""Fase 24-I — OBSERVAÇÃO DESCRITIVA em sombra da hipótese B do V4 (tendência com peso inverso à volatilidade, M = 50,
camada de risco com os limites do pré-registro). A hipótese B continua OFICIALMENTE REPROVADA; isto não é promoção.

    python sombra_b.py DADOS REGISTRO OBSERVACAO_B.json

- Só dados públicos (data-api.binance.vision), sem chave, sem credenciais, sem carteira oficial, sem Testnet.
- Carteira simulada própria, iniciada com patrimônio 1,0 em 2027-01-11 (decisão no fechamento, execução na abertura seguinte).
- Cada dia fechado vira UMA linha do registro, encadeada por hash: sinais, alvo, execuções, custos, patrimônio, exposição,
  posições, motivos para ficar em caixa e comparação com caixa, BTC e BTC ajustado ao mesmo risco.
- Os parâmetros congelados ficam em OBSERVACAO_B.json; se o código divergir deles, a execução para sem gravar nada.
- Dias já registrados nunca são reescritos: se o recálculo mudar o passado, grava-se uma linha de DIVERGÊNCIA.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lab_v3"))
import motor_v4 as V  # noqa: E402
import risco_v4 as RV  # noqa: E402
import sombra_v3 as S3  # noqa: E402   (só _get e candles_fechados: rede pública, sem credenciais)
from motor_v4 import M  # noqa: E402

DIA = 86_400_000
INICIO = int(datetime(2027, 1, 11, tzinfo=timezone.utc).timestamp() * 1000)
M_B = 50
AVISO = "observação descritiva — a hipótese B continua REPROVADA (RESULTADO_V4.md); não é aprovação nem promoção"


def configuracao_atual() -> dict:
    return {"hipotese": "B", "M": M_B, "inicio_utc": "2027-01-11", "limites_risco": dict(RV.LIMITES),
            "custos": {"taxa": V.TAXA, "deslizamento": V.DESLIZ, "impacto": V.IMPACTO, "banda": V.BANDA,
                       "participacao": V.PARTICIPACAO, "capital_ref_usd": V.CAPITAL_REF, "n_top": V.N_TOP},
            "exclusao_atrelados": {"lista": sorted(S3.ESTAVEIS_FIAT), "janela": M.ATRELADO_JANELA,
                                   "limiar": M.ATRELADO_LIMIAR, "fracao": M.ATRELADO_FRACAO}}


def conferir_congelamento(arq: Path):
    congelado = json.loads(Path(arq).read_text(encoding="utf-8"))["configuracao"]
    if congelado != configuracao_atual():
        raise SystemExit("configuração do código diverge de OBSERVACAO_B.json: nada foi gravado")


def elegivel(base: str, cotacao: str) -> bool:
    return (cotacao == "USDT" and base not in S3.ESTAVEIS_FIAT and not base.endswith(("UP", "DOWN", "BULL", "BEAR")))


def atualizar(dados: Path, agora_ms: int, get=S3._get, pausa=0.1) -> dict:
    info = get("exchangeInfo")
    pares = {s["symbol"] for s in info["symbols"] if elegivel(s["baseAsset"], s["quoteAsset"])}
    pasta = dados / "d1"; pasta.mkdir(parents=True, exist_ok=True)
    conhecidos = {a.name[:-len("_1d.csv")] for a in pasta.glob("*_1d.csv")}
    conhecidos = {s for s in conhecidos if not (s.endswith("USDT") and not elegivel(s[:-4], "USDT"))}
    r = {"pares_exchangeinfo": len(pares), "novos": 0, "linhas": 0}
    for s in sorted(conhecidos | pares):
        arq = pasta / f"{s}_1d.csv"; t = S3.DESDE
        if arq.exists() and arq.stat().st_size:
            t = int(arq.read_text().strip().splitlines()[-1].split(",")[0]) + DIA
        else:
            r["novos"] += 1
        with open(arq, "a", newline="") as f:
            w = csv.writer(f)
            while t < agora_ms:
                q = urllib.parse.urlencode({"symbol": s, "interval": "1d", "startTime": t, "limit": 1000})
                try:
                    d = S3.candles_fechados(get(f"klines?{q}"), agora_ms)
                except RuntimeError:
                    break
                if not d:
                    break
                for k in d:
                    w.writerow([k[0], k[1], k[2], k[3], k[4], k[5], k[7]]); r["linhas"] += 1
                t = int(d[-1][0]) + DIA
                time.sleep(pausa)
    return r


def motivos(dia: dict, btc_acima: bool, amplitude: float, segunda: bool) -> list[str]:
    m = []
    teto = dia["teto_regime"]
    if teto == 0:
        m.append(f"regime adverso: BTC {'acima' if btc_acima else 'abaixo'} da SMA200 e amplitude {amplitude:.0%} (< 50%) → teto 0%")
    elif teto == 0.5:
        m.append(f"regime neutro: BTC {'acima' if btc_acima else 'abaixo'} da SMA200, amplitude {amplitude:.0%} → teto 50%")
    r = dia["risco"]
    if r["disjuntor_desde"] is not None:
        m.append("circuit breaker ativo (queda ≥ 18% desde o pico)")
    elif r["meia_ate"] is not None or (r["pico"] and dia["patrimonio"] / r["pico"] - 1 <= -RV.LIMITES["dd_meia"]):
        m.append("limite de perda: exposição reduzida à metade")
    if not dia["alvo_sinal"]:
        m.append("nenhum dos 20 líquidos em tendência (fechamento > SMA50 e SMA50 subindo) na última segunda-feira")
    soma_s, soma_f = sum(dia["alvo_sinal"].values()), sum(dia["alvo_final"].values())
    if soma_s > 0 and teto > 0 and soma_f < min(soma_s, teto) - 1e-9 and r["disjuntor_desde"] is None:
        m.append(f"camada de risco reduziu o alvo de {soma_s:.1%} para {soma_f:.1%} (concentração, correlação ou volatilidade)")
    if not segunda:
        m.append("sinal semanal: novas entradas só no fechamento de segunda-feira")
    return m


def _hash(x) -> str:
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def ler_registro(arq: Path) -> list[dict]:
    return [json.loads(x) for x in arq.read_text(encoding="utf-8").splitlines()] if arq.exists() else []


def verificar_cadeia(arq: Path) -> bool:
    prev = "0" * 64
    for c in ler_registro(arq):
        if c["prev"] != prev or c["hash"] != _hash({k: v for k, v in c.items() if k != "hash"}):
            return False
        prev = c["hash"]
    return True


def gravar(arq: Path, linhas: list[dict], corpo: dict) -> dict:
    corpo = {**corpo, "prev": linhas[-1]["hash"] if linhas else "0" * 64}
    corpo["hash"] = _hash(corpo)
    with open(arq, "a", encoding="utf-8") as f:
        f.write(json.dumps(corpo, ensure_ascii=False) + "\n")
    linhas.append(corpo)
    return corpo


def observar(dados: Path) -> list[dict]:
    """Recalcula deterministicamente toda a observação desde 2027-01-11 e devolve um registro por dia fechado."""
    p = M.Painel.ler(dados / "d1", "_1d.csv"); cx = V.Contexto(p)
    ini = int(np.searchsorted(p.t, INICIO))
    if ini >= len(p.t):
        return []
    S = V.sinal_B(cx, M_B); diario = []
    V.simular(cx, S, ini, diario=diario)
    jb = cx.jb
    W = np.zeros(p.c.shape); W[:, jb] = 1.0
    btc = V.simular(cx, W, ini, usar_risco=False, banda=1e12, teto_fixo=1.0)["patrimonio"]
    amp = M.amplitude(p, cx.ok, 50)
    m200 = M.media(p.c[:, jb][:, None], 200)[:, 0]
    pl = np.array([d["patrimonio"] for d in diario]); pb = btc[ini:ini + len(pl)]
    rB = np.diff(np.concatenate([[1.0], pl])) / np.concatenate([[1.0], pl[:-1]])
    rb = np.diff(np.concatenate([[1.0], pb])) / np.concatenate([[1.0], pb[:-1]])
    out, acum = [], 0.0
    for k, d in enumerate(diario):
        i = d["i"]; acum += d["custos"]
        n = k + 1
        esc = min(1.0, float(np.std(rB[:n], ddof=1) / np.std(rb[:n], ddof=1))) if n >= 10 and np.std(rb[:n]) > 0 else None
        ajustado = float(np.prod(1 + esc * rb[:n])) if esc is not None else None
        btc_acima = bool(np.isfinite(m200[i]) and p.c[i, jb] > m200[i])
        out.append({
            "tipo": "dia", "dia": str(np.datetime64(int(p.t[i]), "ms"))[:10], "aviso": AVISO,
            "patrimonio": round(d["patrimonio"], 8), "retorno_acumulado_pct": round((d["patrimonio"] - 1) * 100, 4),
            "caixa": round(d["caixa"], 8), "exposicao": round(d["exposicao"], 6),
            "posicoes": {a: round(v, 6) for a, v in d["posicoes"].items()},
            "sinal_B": {a: round(v, 6) for a, v in d["alvo_sinal"].items()},
            "alvo_apos_risco": {a: round(v, 6) for a, v in d["alvo_final"].items()},
            "execucoes": [{**e, "valor": round(e["valor"], 8), "custo": round(e["custo"], 8)} for e in d["execucoes"]],
            "custos_dia": round(d["custos"], 8), "custos_acumulados": round(acum, 8),
            "teto_regime": d["teto_regime"], "btc_acima_sma200": btc_acima,
            "amplitude": round(float(amp[i]), 4) if np.isfinite(amp[i]) else None,
            "estado_risco": {k2: (round(v, 8) if isinstance(v, float) else v) for k2, v in d["risco"].items()},
            "motivos_exposicao_reduzida_ou_caixa": motivos(d, btc_acima, float(amp[i]) if np.isfinite(amp[i]) else float("nan"), bool(cx.seg[i])),
            "comparacao": {"caixa": 1.0, "btc_comprar_e_manter": round(float(pb[k]), 8),
                           "btc_ajustado_ao_mesmo_risco": round(ajustado, 8) if ajustado is not None else None,
                           "escala_btc_ajustado": round(esc, 4) if esc is not None else None},
        })
    return out


def main(dados, registro, observacao):
    dados, registro = Path(dados), Path(registro); registro.mkdir(parents=True, exist_ok=True)
    arq = registro / "registro_b.jsonl"
    conferir_congelamento(Path(observacao))
    if arq.exists() and not verificar_cadeia(arq):
        raise SystemExit("cadeia de hash do registro inválida: nada foi gravado")
    agora = datetime.now(timezone.utc)
    coleta = atualizar(dados, int(agora.timestamp() * 1000))
    linhas = ler_registro(arq)
    dias = observar(dados) if agora.timestamp() * 1000 >= INICIO + DIA else []
    gravados = {x["dia"]: x for x in linhas if x.get("tipo") == "dia"}
    novos = 0
    for d in dias:
        antigo = gravados.get(d["dia"])
        if antigo is None:
            gravar(arq, linhas, d); novos += 1
        elif abs(antigo["patrimonio"] - d["patrimonio"]) > 1e-7 or antigo["exposicao"] != d["exposicao"]:
            gravar(arq, linhas, {"tipo": "divergencia", "dia": d["dia"], "registrado": antigo["patrimonio"],
                                 "recalculado": d["patrimonio"], "executado_em": agora.isoformat()})
    if not dias:
        gravar(arq, linhas, {"tipo": "execucao", "executado_em": agora.isoformat(),
                             "situacao": "aguardando 2027-01-11 (só atualização de dados)", "aviso": AVISO})
    print(json.dumps({"coleta": coleta, "dias_novos": novos, "ultimo": dias[-1]["dia"] if dias else None,
                      "linhas": len(linhas)}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:4])
