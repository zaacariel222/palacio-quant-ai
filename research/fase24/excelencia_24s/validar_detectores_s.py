"""24-S Missão 3: validação definitiva dos detectores. (a) a causa dos 10,3% de 'lacunas não detectadas'; (b) regimes de mercado, eventos extremos,
dados atrasados, inconsistências temporais. NENHUM detector foi alterado nesta missão e nada é ajustado com dados da reserva (leitor corta 16/12/2026).
Regras pré-registradas ANTES de rodar: um detector acerta se sinaliza exatamente as janelas que têm o defeito objetivo (verdade independente).
Uso: PALACIO_DADOS_REAIS=<pasta> validar_detectores_s.py [saida.json]"""
import collections
import json
import random
import sys
import warnings
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

warnings.simplefilter("ignore")
RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ), str(RAIZ / "research/fase24/excelencia_24r")]
from dados_reais import H, ler  # noqa: E402
from palacio.aprimoramento import agentes_q as Q  # noqa: E402
from palacio.aprimoramento import corruptor as K  # noqa: E402
from palacio.data.binance import Candle  # noqa: E402
from palacio.orchestrator import analysts as A  # noqa: E402
from palacio.resiliencia import contratos as CT  # noqa: E402
from validar_detectores_reais import ctx_de, verdade  # noqa: E402

ATIVOS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "ADAUSDT", "SOLUSDT", "XRPUSDT")
N = 150
DET = {"v1": A.sentinel, "v3": CT.sentinel_blindado, "v4": Q.sentinel_q}


def sinaliza(f, ctx):
    try:
        return bool(f(ctx).objections)
    except Exception:  # noqa: BLE001  exceção do vigia = bloqueio (fail-closed)
        return True


def lacuna_real(j):
    t = [c.open_time for c in j]
    return any(b - a != H for a, b in zip(t, t[1:]))


def taxa(x, n):
    return round(x / n, 4) if n else None


def main(saida=None):
    series = {s: ler(s) for s in ATIVOS}
    res = {}
    # ---------- (a) os 10,3%
    rnd = random.Random("24s-lacuna")
    base = [(s, v[i - N:i]) for s, v in series.items() for i in range(N + 5000, len(v), 509)]
    base = [(s, j) for s, j in base if not verdade(j)]
    rnd.shuffle(base)
    base = base[:600]
    cont = collections.Counter()
    for s, j in base:
        ruim = K.corromper("lacuna", j, rnd)
        real = lacuna_real(ruim)
        flag = {k: sinaliza(f, ctx_de(s, ruim)) for k, f in DET.items()}
        cont["total"] += 1
        cont["corruptor_criou_lacuna_real"] += real
        cont["corruptor_so_encurtou_a_janela"] += (not real)
        for k, v in flag.items():
            cont[f"{k}_flag_com_lacuna_real"] += v and real
            cont[f"{k}_flag_sem_lacuna_real"] += v and not real
            cont[f"{k}_nao_flag_com_lacuna_real"] += (not v) and real
    res["a_causa_dos_10_3_pct"] = {**cont, "taxa_corruptor_nao_criou_lacuna": taxa(cont["corruptor_so_encurtou_a_janela"], cont["total"]),
                                   **{f"recall_{k}_sobre_lacunas_reais": taxa(cont[f"{k}_flag_com_lacuna_real"], cont["corruptor_criou_lacuna_real"]) for k in DET},
                                   "janelas_sem_lacuna_que_o_v4_sinalizou": cont["v4_flag_sem_lacuna_real"]}
    # ---------- (b1) regimes de mercado (por janela: retorno e volatilidade; tercis calculados na própria amostra)
    amostra = []
    for s, v in series.items():
        for i in range(N + 4000, len(v), 211):
            j = v[i - N:i]
            if verdade(j):
                continue
            ret = j[-1].close / j[0].close - 1
            vol = (sum(abs(b.close / a.close - 1) for a, b in zip(j, j[1:])) / (N - 1))
            amostra.append((s, j, ret, vol))
    vols = sorted(a[3] for a in amostra)
    q1, q2 = vols[len(vols) // 3], vols[2 * len(vols) // 3]
    reg = collections.defaultdict(lambda: collections.Counter())
    for s, j, ret, vol in amostra:
        r = "alta" if ret > 0.05 else "queda" if ret < -0.05 else "lateral"
        v_ = "vol_baixa" if vol <= q1 else "vol_media" if vol <= q2 else "vol_alta"
        for nome in (r, v_):
            reg[nome]["janelas"] += 1
            ctx = ctx_de(s, j)
            for k, f in DET.items():
                reg[nome][f"{k}_falso_positivo"] += sinaliza(f, ctx)
    res["b1_regimes_janelas_limpas"] = {n: {**c, **{f"taxa_fp_{k}": taxa(c[f'{k}_falso_positivo'], c['janelas']) for k in DET}} for n, c in reg.items()}
    # ---------- (b2) eventos extremos: as 25 maiores variações de 1 h por ativo, janela terminando no candle do evento (defasagem 0) e 2 candles depois
    ext = collections.Counter()
    exemplos = []
    for s, v in series.items():
        mov = sorted(((abs(v[i].close / v[i - 1].close - 1), i) for i in range(1, len(v))), reverse=True)[:25]
        for r, i in mov:
            for d in (0, 2):
                fim = i + 1 + d
                if fim < N or fim > len(v):
                    continue
                j = v[fim - N:fim]
                if verdade(j):
                    continue
                ext["janelas"] += 1
                ctx = ctx_de(s, j)
                for k, f in DET.items():
                    bloq = sinaliza(f, ctx)
                    ext[f"{k}_bloqueou_evento_real"] += bloq
                    if k == "v4" and bloq and len(exemplos) < 5:
                        exemplos.append({"ativo": s, "mov_pct": round(r * 100, 1), "quando": datetime.fromtimestamp(v[i].open_time / 1000, tz=timezone.utc).isoformat(), "defasagem": d})
    res["b2_eventos_extremos_reais"] = {**ext, "exemplos_bloqueados_v4": exemplos}
    # ---------- (b3) dados atrasados: o último candle fechado há k horas (relógio avançado); verdade: age > 2 h = atrasado
    atras = collections.defaultdict(collections.Counter)
    limpas = base[:300]
    for s, j in limpas:
        for k in (0, 1, 2, 3, 6, 24):
            fim = datetime.fromtimestamp(j[-1].open_time / 1000 + 3600, tz=timezone.utc) + timedelta(hours=k, minutes=1)
            ctx = replace(ctx_de(s, j), now=fim, quotes={s: ctx_de(s, j).quotes[s].model_copy(update={"observed_at": fim})})
            atras[k]["janelas"] += 1
            for kk, f in DET.items():
                atras[k][kk] += sinaliza(f, ctx)
    res["b3_dados_atrasados_horas_de_atraso"] = {str(k): {kk: taxa(c[kk], c["janelas"]) for kk in DET} for k, c in atras.items()}
    # ---------- (b4) inconsistências temporais injetadas
    def deslocar(j, ms):
        return [Candle(open_time=c.open_time + ms, open=c.open, high=c.high, low=c.low, close=c.close, volume=c.volume) for c in j]

    def segundos(j):
        return [Candle(open_time=c.open_time // 1000, open=c.open, high=c.high, low=c.low, close=c.close, volume=c.volume) for c in j]

    def inverter_trecho(j):
        v = list(j)
        v[60:70] = list(reversed(v[60:70]))
        return v

    def repetir_ultimo(j):
        return list(j) + [j[-1]]

    def meio_atrasado(j):
        v = list(j)
        v[100:] = deslocar(v[100:], -3 * H)               # a segunda parte "volta no tempo" 3 h
        return v
    temporais = {"desalinhado_30min": lambda j: deslocar(j, 1_800_000), "unidade_em_segundos": segundos, "trecho_invertido": inverter_trecho,
                 "ultimo_repetido": repetir_ultimo, "trecho_volta_3h": meio_atrasado, "janela_do_futuro_+5d": lambda j: deslocar(j, 5 * 24 * H)}
    tem = {}
    for nome, f in temporais.items():
        c = collections.Counter()
        for s, j in limpas:
            ruim = f(j)
            ctx = ctx_de(s, j)
            ctx = replace(ctx, candles=ruim)
            c["janelas"] += 1
            for kk, d in DET.items():
                c[kk] += sinaliza(d, ctx)
        tem[nome] = {kk: taxa(c[kk], c["janelas"]) for kk in DET}
    res["b4_inconsistencias_temporais_taxa_de_deteccao"] = tem
    # ---------- (b5) duplicatas e lacunas em dado REAL (já existentes) — contagem na história inteira
    res["b5_historico_real"] = {s: {"candles": len(v), "lacunas_reais": sum(1 for a, b in zip(v, v[1:]) if b.open_time - a.open_time != H), "duplicados": len(v) - len({c.open_time for c in v})} for s, v in series.items()}
    if saida:
        Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1)[:9000])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
