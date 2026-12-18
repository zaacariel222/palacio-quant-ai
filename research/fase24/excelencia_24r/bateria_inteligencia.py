"""Missão 2 (24-R): bateria INDEPENDENTE de avaliação dos agentes com dados REAIS anteriores à reserva. Sem IA simulada como prova.
Cada teste compara a saída do agente com uma recomputação independente (statistics/numpy-free) ou com uma regra objetiva.
Dimensões que exigem modelo de linguagem real (discordância fundamentada, qualidade da justificativa, detecção de informação falsa pelo
conselho de IA) NÃO são pontuadas aqui: ficam NÃO VERIFICADAS, com protocolo (docs/fase-24r/INTELIGENCIA_AGENTES.md).
Uso: PALACIO_DADOS_REAIS=<pasta> bateria_inteligencia.py [saida.json]"""
import json
import math
import re
import statistics
import sys
import warnings
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

warnings.simplefilter("ignore")
RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ), str(Path(__file__).parent)]
from dados_reais import RESERVA_MS, ler  # noqa: E402
from palacio.homologacao import cenarios as C  # noqa: E402
from palacio.homologacao import matriz as M  # noqa: E402
from palacio.store import Store  # noqa: E402
from validar_detectores_reais import ctx_de  # noqa: E402

F = M.funcoes_v4()
res: dict = {}


def placar(nome, ok, total, **extra):
    res[nome] = {"acertos": ok, "total": total, "taxa": round(ok / total, 4) if total else None, **extra}


def numeros(texto, rotulo):
    m = re.search(rotulo + r"\s*=?\s*(-?\d+(?:\.\d+)?)", texto)
    return float(m.group(1)) if m else None


def sma(v, n):
    return sum(v[-n:]) / n


def main(saida=None):
    series = {s: ler(s) for s in ("BTCUSDT", "ETHUSDT", "BNBUSDT")}
    janelas = [(s, v[i - 150:i]) for s, v in series.items() for i in range(3000, len(v), 600)]
    from validar_detectores_reais import verdade  # noqa: E402
    todas, janelas = janelas, [(s, j) for s, j in janelas if not verdade(j)]
    res["janelas"] = {"total": len(todas), "com_defeito_real_excluidas_da_acuracia": len(todas) - len(janelas),
                      "nota": "janelas com lacuna real (paradas da exchange): a v4 recusa (WAIT) e a v1 aceitava; contadas à parte, não como acerto nem erro"}
    # ---- 1/3. Interpretação + raciocínio quantitativo (recomputação independente)
    ok_t = ok_tn = ok_v = ok_l = ok_e = n = 0
    for s, j in janelas:
        ctx = ctx_de(s, j)
        cl = [c.close for c in j]
        n += 1
        r = F["TREND"](ctx)
        fast, slow = sma(cl, 10), sma(cl, 30)
        esperado = "BUY" if fast > slow else "SELL" if fast < slow else "WAIT"
        ok_t += str(r.signal.value if hasattr(r.signal, "value") else r.signal).upper() == esperado
        ok_tn += abs((numeros(r.summary, "SMA10") or 0) - fast) < 5e-4 * max(1, abs(fast)) and abs((numeros(r.summary, "SMA30") or 0) - slow) < 5e-4 * max(1, abs(slow))
        r = F["VOLUME"](ctx)
        media = sum(c.volume for c in j[:-1][-20:]) / 20
        m = re.search(r"volume (\d+\.\d+)x", r.summary)
        ok_v += bool(m) and abs(float(m.group(1)) - j[-1].volume / media) < 0.006 and (bool(r.objections) == (j[-1].volume / media < 1))
        r = F["LEVELS"](ctx)
        w = j[-21:-1]
        alto, baixo = max(c.high for c in w), min(c.low for c in w)
        est = "rompimento" if j[-1].close > alto else "perda de suporte" if j[-1].close < baixo else "dentro da faixa"
        ok_l += est in r.summary and str(alto) in r.summary and str(baixo) in r.summary
        r = F["EINSTEIN"](ctx)
        ret = [b / a - 1 for a, b in zip(cl, cl[1:])]
        t = statistics.mean(ret) / (statistics.stdev(ret) / math.sqrt(len(ret)))
        m = re.search(r"t=(-?\d+\.\d+)", r.summary)
        ok_e += bool(m) and abs(float(m.group(1)) - t) < 0.006 and (("não significativo" in r.summary) == (abs(t) < 1.96))
    placar("interpretacao_TREND_sinal", ok_t, n)
    placar("quantitativo_TREND_valores", ok_tn, n)
    placar("quantitativo_VOLUME_razao_e_ressalva", ok_v, n)
    placar("quantitativo_LEVELS_faixa_e_estado", ok_l, n)
    placar("quantitativo_EINSTEIN_estatistica_t", ok_e, n)
    # ---- 2. Inconsistências (defeitos injetados em janela real: o agente NÃO pode devolver "ok" com sinal)
    from palacio.aprimoramento import corruptor as K
    import random
    rnd = random.Random("24r-int")
    recusou = tot = 0
    for s, j in janelas:
        for tipo in ("nan", "negativo", "high_low", "spike_alto", "duplicado", "ordem"):
            ruim = K.corromper(tipo, j, rnd)
            ctx = ctx_de(s, ruim)
            for a in ("TREND", "LEVELS", "EINSTEIN", "VOLUME"):
                tot += 1
                r = F[a](ctx)
                recusou += (r.status != "ok") or bool(r.objections) or bool(r.uncertainties)
    placar("inconsistencias_agente_nao_aceita_dado_corrompido_em_silencio", recusou, tot)
    # ---- 4. Incerteza e limitações
    ok_inc = tot_inc = 0
    for s, j in janelas:
        for k, ag in ((20, "TREND"), (10, "EINSTEIN"), (60, "CHRONOS"), (30, "MULTIVERSE")):
            ctx = ctx_de(s, j[-k:])
            r = F[ag](ctx)
            tot_inc += 1
            ok_inc += r.status != "ok" and str(r.signal).upper().endswith("WAIT")
    placar("incerteza_historico_insuficiente_vira_sem_dados_e_WAIT", ok_inc, tot_inc)
    ok_lim = tot_lim = 0
    for s, j in janelas:
        r = F["CHRONOS"](ctx_de(s, j))
        tot_lim += 1
        ok_lim += any("dentro da amostra" in u for u in r.uncertainties) and "HYPOTHESIS" in str(r.evidence[0].kind).upper() if r.evidence else False
    placar("limitacao_CHRONOS_declara_que_nao_preve_o_futuro", ok_lim, tot_lim)
    # ---- 6. Fonte e dado social REAIS: Fear & Greed histórico real (<reserva)
    fg = json.loads((Path(__import__("os").environ["PALACIO_DADOS_REAIS"]) / "fear_greed.json").read_text(encoding="utf-8"))["data"]
    fg = [x for x in fg if int(x["timestamp"]) * 1000 < RESERVA_MS]
    ok_p = tot_p = 0
    rnd2 = random.Random("fg")
    for x in rnd2.sample(fg, 200):
        base = ctx_de("BTCUSDT", janelas[0][1])
        soc = [{"indicator": "Fear & Greed", "value": int(x["value"]), "classification": x["value_classification"], "source": "alternative.me (histórico)"}]
        r = F["PULSE"](replace(base, social=soc))
        tot_p += 1
        ok_p += r.status == "ok" and str(int(x["value"])) in r.summary and r.evidence and bool(r.evidence[0].source if hasattr(r.evidence[0], "source") else True)
    placar("PULSE_interpreta_indice_real_historico", ok_p, tot_p, registros_reais_disponiveis=len(fg))
    ok_f = tot_f = 0
    for v in (-5, 150, "abc", None, float("nan")):
        base = ctx_de("BTCUSDT", janelas[0][1])
        r = F["PULSE"](replace(base, social=[{"indicator": "Fear & Greed", "value": v, "classification": "x", "source": "s"}]))
        tot_f += 1
        ok_f += r.status != "ok"
    placar("falsa_informacao_PULSE_recusa_valor_impossivel", ok_f, tot_f)
    # ---- 5. Memória contextual: o que a memória devolve não pode conter informação do futuro
    import tempfile
    st = Store(Path(tempfile.mkdtemp()) / "m.db")
    for i in range(40):
        st.db.execute("INSERT INTO predictions(meeting_id,agent,mode,model,symbol,interval,signal,price,created_ms,due_ms,return_pct,correct) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                      (f"m{i}", "TREND", "regras", "", "BTCUSDT", "1h", "BUY", 1.0, i * 1000, i * 1000 + 500, 0.1, i % 2))
    vazou = sum(1 for corte in range(0, 40000, 777) for r in st.resultados_ate("BTCUSDT", corte, 50) if r is None) \
        + sum(1 for corte in range(0, 40000, 777) if st.semelhantes_ate("BTCUSDT", "TREND", "BUY", corte)["casos"] != sum(1 for i in range(40) if i * 1000 + 500 <= corte))
    placar("memoria_sem_olhar_o_futuro", 51 - vazou, 51)
    # ---- NÃO VERIFICADO (exigem LLM real ou registros de IA autorizados)
    res["NAO_VERIFICADO"] = {
        "discordancia_fundamentada": "exige o conselho de IA real (SUPERVISOR/CHALLENGER/STRATEGIST/MAGNUS); sem chamadas pagas autorizadas e sem registros históricos suficientes",
        "qualidade_da_justificativa": "idem; apenas 3 chamadas reais de IA existem nos registros de produção (FICHAS_24_AGENTES.json)",
        "deteccao_de_informacao_falsa_pelo_conselho": "idem; a recusa de dados falsos pelos validadores de regras está medida acima, a do modelo de linguagem NÃO",
        "ORACLE_triagem_de_manchetes_por_IA": "32/92 ciclos de produção falharam por cota; sem amostra real de respostas",
    }
    if saida:
        Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1)[:5000])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
