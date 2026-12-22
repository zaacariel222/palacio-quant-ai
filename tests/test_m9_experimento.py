"""M9 missão 5: desenho, pré-registro com hash, orçamento e pipeline (SIMULADO) do experimento A-F."""
import json
import shutil
from pathlib import Path

import pytest

from palacio.evolucao import ev_experimento as XP

RAIZ = Path(__file__).resolve().parents[1]
PROTO = RAIZ / "research/m9/experimento_m9/protocolo.json"
BASE = {"MAGNUS": 0.6, "CHALLENGER": 0.7, "ORACLE": 0.85, "SUPERVISOR": 0.85, "PULSE": 0.8, "STRATEGIST": 0.8}


def test_formula_de_amostra_valores_conhecidos():
    # McNemar sem correção: delta=0,10, psi=0,20, alpha=0,05, poder 0,8 -> n=ceil((1,96*0,4472+0,8416*0,4359)^2/0,01)=155
    assert XP.tamanho_amostra_pareado(0.10, 0.20, 0.05) == 155
    assert XP.tamanho_amostra_pareado(0.10, 0.20, 0.05, deff=1.9) == 294
    assert XP.tamanho_amostra_pareado(0.05, 0.20, 0.0125, deff=1.9) > XP.tamanho_amostra_pareado(0.10, 0.20, 0.0125, deff=1.9)
    with pytest.raises(ValueError):
        XP.tamanho_amostra_pareado(0.5, 0.1, 0.05)


def test_n_pooled_da_config_cobre_o_necessario():
    n = XP.tamanho_amostra_pareado(0.10, 0.20, 0.05 / 4, deff=XP.deff_blocos())
    assert n <= XP.CONFIG["n_final_total"] == 6 * XP.CONFIG["n_final_por_agente"]


def test_orcamento_dentro_do_teto_ou_diz_em_quantos_dias():
    o = XP.orcamento()
    assert o["custo_esperado_usd"] < o["custo_pior_caso_usd"]
    assert o["parcela_diaria_usd"] <= XP.TETO_DIA
    assert o["dias_esperado"] * o["parcela_diaria_usd"] >= o["custo_esperado_usd"]
    assert o["avaliar_6_agentes_uma_vez"]["chamadas"] == 6 * XP.CONFIG["n_final_por_agente"]
    assert XP.custo_mensal_de_manutencao()["custo_mensal_esperado_usd"] > 0


def test_protocolo_congelado_bate_com_o_atual_e_detecta_mudanca(tmp_path):
    XP.verificar_congelamento(PROTO)
    ruim = json.loads(PROTO.read_text(encoding="utf-8"))
    ruim["config"]["n_final_por_agente"] = 10
    p = tmp_path / "p.json"
    p.write_text(json.dumps(ruim), encoding="utf-8")
    with pytest.raises(PermissionError):
        XP.verificar_congelamento(p)


def test_nao_ha_execucao_paga():
    with pytest.raises(PermissionError):
        XP.executar_real()
    assert XP.protocolo()["chamadas_pagas"] == 0 and "NÃO USADOS" in XP.protocolo()["holdout_e_dados_prospectivos"]


def test_pipeline_sem_efeito_nao_declara_melhoria():
    prov = XP.ProvedorSimulado(BASE, {}, {})
    r = XP.analisar(XP.executar_simulado(prov))
    assert r["rotulo"].startswith("SIMULADO")
    assert all(c["veredito"] == "NAO_DEMONSTRADA" for c in r["comparacoes"].values())


def test_pipeline_detecta_efeito_plantado_e_nao_o_placebo():
    prov = XP.ProvedorSimulado(BASE, {"C": 0.0, "B": 0.0, "D": 0.15, "E": 0.25}, {"D": 0.1})
    r = XP.analisar(XP.executar_simulado(prov))
    c = r["comparacoes"]
    assert c["E-C"]["veredito"] == "DEMONSTRADA" and c["C-A"]["veredito"] == "NAO_DEMONSTRADA" and c["C-B"]["veredito"] == "NAO_DEMONSTRADA"
    assert r["metricas_por_variante"]["F"]["custo_usd"] == 0.0


def test_resultado_simulado_gravado_tem_rotulo(tmp_path):
    f = tmp_path / "RESULTADO_SIMULADO.json"
    prov = XP.ProvedorSimulado(BASE, {"D": 0.15, "E": 0.25}, {"D": 0.1})
    r = XP.analisar(XP.executar_simulado(prov))
    f.write_text(json.dumps({**r, "aviso": "efeitos plantados no provedor falso; NÃO é evidência de aprendizado"}, ensure_ascii=False, indent=1, default=list), encoding="utf-8")
    assert json.loads(f.read_text(encoding="utf-8"))["rotulo"].startswith("SIMULADO")
