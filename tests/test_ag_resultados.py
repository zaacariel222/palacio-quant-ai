"""AG: coerência dos resultados reexecutados com a evidência anterior (leitura de JSON; sem recalcular)."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
OP = RAIZ / "research" / "homologacao" / "operacao"


def _j(p):
    return json.loads(p.read_text(encoding="utf-8"))


def test_ablacao_reduzida_confere_com_resultado_agentes_24x():
    novo = _j(OP / "ag_ablacao_reduzida.json")
    antigo = _j(RAIZ / "research" / "fase24" / "conclusao_24x" / "RESULTADO_AGENTES.json")["regras_24j"]
    assert novo["base"]["retorno_pct"] == antigo["base"]["retorno_pct"] and novo["base"]["compras"] == antigo["base"]["compras"]
    assert len(novo["sem"]) == 13
    for nome, r in novo["sem"].items():
        a = antigo["sem"][nome]
        for k in ("decisoes_diferentes", "compras", "retorno_pct"):
            assert r[k] == a[k], (nome, k)


def test_contrafactual_trend_base_reproduz_24j_e_nao_ha_vantagem_demonstrada():
    d = _j(OP / "ag_trend_contrafactual.json")
    j24 = _j(RAIZ / "research" / "fase24" / "comparacao_24j" / "COMPARACAO_24J.json")["lados"]["nucleo"]
    b, v = d["base"], d["sem_saida_trend"]
    assert b["operacoes_fechadas"] == j24["operacoes_fechadas"] == 429
    assert b["liquido_realizado_usdt"] == j24["resultado_realizado_usdt"]
    assert abs(b["bruto_antes_de_custos_usdt"] - b["taxas_usdt"] - b["derrapagem_usdt"] - b["liquido_realizado_usdt"]) < 0.02
    assert abs(v["bruto_antes_de_custos_usdt"] - v["taxas_usdt"] - v["derrapagem_usdt"] - v["liquido_realizado_usdt"]) < 0.02
    assert v["por_motivo_saida"].get("trend_virou_baixa") is None   # saída do TREND realmente suprimida
    lo, hi = d["ic_diferenca_sem_saida_menos_base"]["ic95_pontos_pct"]
    assert lo < 0 < hi   # exploratório: IC inclui zero
