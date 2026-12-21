"""Reproduz TUDO (semente fixa; bit a bit). Uso:
  PALACIO_DADOS_1D=<pasta dos CSV diários> [PALACIO_CACHE_SINAIS=<pasta dos .npz de sinais>] python research/homologacao/baixa_frequencia/executar.py
Saídas: docs/homologacao/dados/baixa_frequencia.json, baixa_frequencia_agentes.json, baixa_frequencia_viabilidade.json,
baixa_frequencia_dados.json (hash/cobertura; sem candles)."""
import json
import os
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import bf_agentes as AG  # noqa: E402
import bf_analise as AN  # noqa: E402
import bf_estrategias as E  # noqa: E402
import bf_motor as M  # noqa: E402
import bf_viabilidade as VB  # noqa: E402
import importlib.util as _iu  # noqa: E402
_spec = _iu.spec_from_file_location("bf_dados", AQUI / "dados.py")
DD = _iu.module_from_spec(_spec)
sys.modules["bf_dados"] = DD
_spec.loader.exec_module(DD)

RAIZ = AQUI.parents[2]
SAIDA = RAIZ / "docs/homologacao/dados"
OPERACOES = RAIZ / "research/fase24/auditoria_24k/OPERACOES_24K.json"


def limpo(x):
    if isinstance(x, dict):
        return {str(k): limpo(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [limpo(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else round(float(x), 6)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return x


def gravar(nome, obj):
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / nome).write_text(json.dumps(limpo(obj), ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8")


def agentes(dados):
    cache = os.environ.get("PALACIO_CACHE_SINAIS")
    if not cache or not Path(cache).is_dir():
        return {"rotulo": "NÃO EXECUTADO: defina PALACIO_CACHE_SINAIS (cache local de sinais horários reais)"}
    t = dados["BTCUSDT"]["t"]
    i0 = int(np.nonzero(t == AG.T0_SINAIS_MS)[0][0])
    n = len(t) - i0
    ohlc = {a: (dados[a]["o"][i0:], dados[a]["c"][i0:]) for a in DD.ATIVOS}
    todos = AG.VOZES_COM_SINAL + AG.VOZES_EXTRAS_COM_SINAL
    votos = AG.carregar_sinais_reais(todos, cache, n_dias=n)
    for a in votos:
        for v in votos[a].values():
            v[-1] = 0                                                       # último dia: sem abertura seguinte (decisão inexecutável)
    out = {"periodo": ["2025-03-01", "2026-12-14"], "n_dias": int(n), "capital_usd": AN.CAPITAL,
           "pergunta": "melhoria líquida real ou só redução do nº de operações? (controle aleatório de mesmo giro; bruto = custo zero)",
           "sem_sinal_historico_nao_inventado": {a: "depende de IA paga; sem sinal histórico; só contrato de exportação" for a in AG.SEM_SINAL_HISTORICO},
           "sem_evidencia_historica_disponivel": list(AG.SEM_EVIDENCIA), "contrato_exportacao_oraculo_magnus": AG.contrato_exportacao(),
           "limite": "NEURAL reavaliado 1x/dia (campeonato/sinais.py); sinais horários reais reduzidos ao fechamento diário"}
    for nome, vz in (("conselho_4_vozes_pedidas", AG.VOZES_COM_SINAL), ("conselho_6_vozes_com_LEVELS_VISION", todos)):
        sub = {a: {v: votos[a][v] for v in vz} for a in votos}
        out[nome] = AG.ablacao(sub, ohlc, AN.CAPITAL, M.CENARIOS["oficial"], sintetico=False, n_controle=1000, vozes=vz)
    # referências na mesma janela
    n_ = len(ohlc["BTCUSDT"][0])
    O = np.stack([ohlc[a][0] for a in DD.ATIVOS], 1); C = np.stack([ohlc[a][1] for a in DD.ATIVOS], 1)
    bh = E.bh(O, C, AN.CAPITAL, M.CENARIOS["oficial"])
    out["referencias_mesma_janela"] = {"comprar_manter_50_50_retorno_pct": 100 * (bh["equity"][-1] / AN.CAPITAL - 1), "caixa_retorno_pct": 0.0}
    return out


def main():
    dados = DD.carregar()
    meta = DD.meta(dados)
    assert all(meta[a]["lacunas"] == 0 and meta[a]["ultima_data"] == "2026-12-14" for a in DD.ATIVOS), meta   # linhas pós-corte do arquivo são descartadas sem conversão (contadas em meta)
    gravar("baixa_frequencia_dados.json", meta)
    res, ctx = AN.analisar(dados)
    ops_json = json.loads(OPERACOES.read_text("utf-8"))
    res["estrategia_original_janela_comum"] = AN.janela_original(
        ops_json, ctx["t"], {k: ctx["res"]["oficial"][k] for k in ("lf1", "lf2", "lf3", "sma", "bh_50_50", "caixa")})
    gravar("baixa_frequencia.json", res)
    rm = {h: res["tabela"]["oficial"][h]["retorno_medio_mensal_pct"] for h in AN.HIPOTESES}
    gravar("baixa_frequencia_viabilidade.json", VB.tabela(rm))
    gravar("baixa_frequencia_agentes.json", agentes(dados))
    print(json.dumps(limpo({h: res["veredito"][h] for h in AN.HIPOTESES}), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
