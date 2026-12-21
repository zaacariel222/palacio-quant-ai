"""Valida o pipeline de métricas COM x SEM memória com agentes FALSOS determinísticos. SIMULAÇÃO: não é aprendizado real.

Uso: python research/homologacao/validar_pipeline_ae.py   (sem IA, sem rede; não lê nem gera o holdout)
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.coletivo import comparacao_memoria as CM  # noqa: E402


def main():
    out = {"rotulo": CM.ROTULO_SIMULACAO, "origem": CM.ORIGEM_SIMULACAO,
           "veredito_global": CM.VEREDITO_NAO_DEMONSTRADO,
           "descricao": "4 políticas de agente falso com efeito conhecido; prova que as métricas o recuperam. Nenhuma chamada de IA.", "cenarios": {}}
    for pol in CM.POLITICAS:
        resp, previo = CM.cenario_simulado(pol)
        m = CM.metricas(resp, CM.ORIGEM_SIMULACAO, previo)
        ag = m["agregado"]
        out["cenarios"][pol] = {
            "itens_pareados": ag["itens_pareados"], "acerto_sem": ag["acerto_sem"], "acerto_com": ag["acerto_com"], "delta_acerto": ag["delta_acerto"],
            "corrigidos": ag["corrigidos"], "regressoes": ag["regressoes"], "beneficio_liquido_itens": ag["beneficio_liquido_itens"],
            "p_mcnemar_descritivo": ag["p_mcnemar_descritivo"], "p_troca_de_sinais_por_molde": ag["p_troca_de_sinais_por_molde"],
            "reincidencia_de_erros": ag["reincidencia_de_erros"],
            "evolucao_em_situacoes_ineditas": ag["evolucao_em_situacoes_ineditas"], "generalizacao": ag["generalizacao"],
            "excesso_de_confianca": ag["excesso_de_confianca"], "falsas_licoes": m["falsas_licoes"],
            "licoes": m["licoes"], "promocao_por_agente_e_categoria": m["promocao_por_agente_e_categoria"],
            "veredito": m["veredito"]}
    d = RAIZ / "docs/homologacao/dados"
    d.mkdir(parents=True, exist_ok=True)
    (d / "aprendizado_ae_simulacao.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for pol, c in out["cenarios"].items():
        print(pol, {k: c[k] for k in ("acerto_sem", "acerto_com", "delta_acerto", "corrigidos", "regressoes", "beneficio_liquido_itens", "p_troca_de_sinais_por_molde")},
              "falsas:", c["falsas_licoes"], "| conf:", c["excesso_de_confianca"]["delta_fracao_erros_confiantes"], c["excesso_de_confianca"]["excesso_de_confianca_aumentou"],
              "| reinc:", c["reincidencia_de_erros"].get("taxa_sem"), c["reincidencia_de_erros"].get("taxa_com"),
              "| inedita:", c["evolucao_em_situacoes_ineditas"]["delta"], "| gen:", c["generalizacao"]["delta"], "|", c["veredito"]["efeito_da_memoria_nos_dados"])


if __name__ == "__main__":
    main()
