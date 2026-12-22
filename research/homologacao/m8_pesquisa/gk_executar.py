"""Executa as Missões 2 e 4 da M8 conforme PRE_REGISTRO_M8.md (uma vez). Uso:
  PALACIO_DADOS_1D=<pasta dos CSV diários> PALACIO_CACHE_SINAIS=<pasta cache_camp> python gk_executar.py
Saídas (agregados; sem candles): docs/homologacao/dados/m8_filtro05.json, m8_mega_brain.json, m8_dados.json."""
import hashlib
import importlib.util as _iu
import json
import os
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "baixa_frequencia"))
import gk_filtro as F  # noqa: E402
import gk_mega as G  # noqa: E402

_spec = _iu.spec_from_file_location("bf_dados", AQUI.parent / "baixa_frequencia" / "dados.py")
DD = _iu.module_from_spec(_spec)
sys.modules["bf_dados"] = DD
_spec.loader.exec_module(DD)

RAIZ = AQUI.parents[2]
SAIDA = RAIZ / "docs/homologacao/dados"
HASH_DADOS = {"BTCUSDT": "81152ff80d531f01c5ca301fe039601428cea173b96699a569828d82c21ec6fc", "ETHUSDT": "ec41a1ae06bed8f460675c8919bd10e5459093d8d1e69a8da19fb354625ff726"}


def sha_texto(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def verificar_pre_registro():
    esperado = (SAIDA / "m8_pre_registro.sha256").read_text("utf-8").split()[0]
    real = sha_texto(RAIZ / "docs/homologacao/PRE_REGISTRO_M8.md")
    assert esperado == real, "PRE_REGISTRO_M8.md foi alterado depois do congelamento"
    return real


def limpo(x):
    if isinstance(x, dict):
        return {str(k): limpo(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [limpo(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else round(float(x), 6)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def gravar(nome, obj):
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / nome).write_text(json.dumps(limpo(obj), ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8")


def main():
    h_pre = verificar_pre_registro()
    dados = DD.carregar()
    meta = DD.meta(dados)
    for a in DD.ATIVOS:
        assert meta[a]["sha256_linhas_ate_o_corte"] == HASH_DADOS[a], f"hash divergente em {a}"
        assert meta[a]["lacunas"] == 0 and meta[a]["ultima_data"] == "2026-12-14"
    cache = os.environ.get("PALACIO_CACHE_SINAIS")
    assert cache and Path(cache).is_dir(), "defina PALACIO_CACHE_SINAIS"
    # ---------------- Missão 2
    m81 = F.computar(dados, i0=30)
    pub = json.loads((SAIDA / "baixa_frequencia.json").read_text("utf-8"))
    lf1_pub = pub["tabela"]["oficial"]["lf1"]
    lf1_novo = m81["tabela"]["oficial"]["lf1"]
    assert abs(lf1_pub["retorno_liquido_pct"] - lf1_novo["retorno_liquido_pct"]) < 0.05 and lf1_pub["operacoes"] == lf1_novo["operacoes"], "H-LF1 não reproduziu o publicado"
    m81["conferencia_lf1_reproduz_publicado"] = {"publicado_pct": lf1_pub["retorno_liquido_pct"], "reexecutado_pct": lf1_novo["retorno_liquido_pct"], "ops": lf1_novo["operacoes"]}
    m81["pre_registro_sha256"] = h_pre
    m81["classificacao"] = "PARCIALMENTE TESTADA (H-LF1 com limiar 0; aqui só limiar 0,5%)"
    m81["n_testes_sharpe_deflacionado"] = list(F.N_TESTES)
    m81["sistema_original_citado"] = {"resultado_liquido_usd": -743.51, "fonte": "docs/homologacao/RENTABILIDADE_M5.md §6; research/fase24/auditoria_24k/OPERACOES_24K.json", "reexecutado": False}
    gravar("m8_filtro05.json", m81)
    # ---------------- Missão 4
    t_all = dados["BTCUSDT"]["t"]
    i2 = G.indice_w2(t_all)
    w1 = G.janela(dados, 30)
    w2 = G.janela(dados, i2, pasta_cache=cache)
    pubag = json.loads((SAIDA / "baixa_frequencia_agentes.json").read_text("utf-8"))
    comp_pub = pubag["conselho_4_vozes_pedidas"]["conselhos"]["completo"]
    assert abs(comp_pub["retorno_pct"] - w2["tabela"]["C"]["retorno_liquido_pct"]) < 0.05, "conselho reconstruído diverge do publicado"
    inf = G.inferencia(w1, w2)
    ops = json.loads((RAIZ / "research/fase24/auditoria_24k/OPERACOES_24K.json").read_text("utf-8"))
    saida = {"pre_registro_sha256": h_pre, "modulos_B": list(G.MODULOS_B), "janelas": {"W1": {"n_dias": w1["n"]}, "W2": {"n_dias": w2["n"]}},
             "W1": {"tabela_oficial": w1["tabela"], "bruto_pct": w1["bruto_pct"]}, "W2": {"tabela_oficial": w2["tabela"], "bruto_pct": w2["bruto_pct"]},
             "inferencia": inf, "regras_de_decisao": G.regras(inf),
             "A_sistema_original_real": {"resultado_liquido_usd": ops["totais"]["resultado_liquido"], "operacoes": len(ops["operacoes"]), "capital_nao_registrado_no_arquivo": True,
                                         "pct_se_capital_10000": round(100 * ops["totais"]["resultado_liquido"] / 10_000, 2), "comparacao_pareada": "NÃO VERIFICADO (série diária de patrimônio não existe)"},
             "C_conferencia": {"publicado_retorno_pct": comp_pub["retorno_pct"], "reexecutado_retorno_pct": w2["tabela"]["C"]["retorno_liquido_pct"]},
             "n_testes_sharpe_deflacionado": list(G.N_TESTES), "bootstrap": {"tipo": "estacionario", "bloco_medio": 20, "reamostragens": 5000, "semente": G.SEMENTE}}
    gravar("m8_mega_brain.json", saida)
    gravar("m8_dados.json", {"dados_diarios": meta})
    print(json.dumps(limpo({"m81": m81["veredito"], "filtro": {k: m81["filtro_pareado_m81_menos_lf1"][k] for k in ("filtro_reduz_custos", "filtro_vale_a_pena")}, "regras": saida["regras_de_decisao"]}), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
