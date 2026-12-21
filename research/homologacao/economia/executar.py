"""Reproduz toda a Missão 4 (economia). Uso (da raiz):
  PYTHONPATH=src:tests python research/homologacao/economia/executar.py [--livro CAMINHO_ai_calls.csv] [--sem-medicao]
Grava docs/homologacao/dados/economia.json. Sem rede, sem chave, sem chamada paga. Sem o livro de IA a parte de IA fica
'NÃO VERIFICADO'. O livro é de produção e NÃO é versionado; só agregados entram no JSON."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path[:0] = [str(AQUI), str(RAIZ / "src"), str(RAIZ / "tests")]
import ec_custos  # noqa: E402
import ec_livro  # noqa: E402
import ec_vps  # noqa: E402

ORCAMENTOS = (5, 20, 100)


def montar(livro: str | None, medicao: bool = True) -> dict:
    out = {"rotulo": "ECONOMIA E EFICIÊNCIA — simulação; nenhuma chamada paga, nenhum dinheiro real, VPS não consultada",
           "custos": ec_custos.laboratorio(), "vps": ec_vps.dimensionar()}
    if livro and Path(livro).exists():
        rows = ec_livro.ler_livro(livro)
        out["ia"] = {"origem": "livro de IA de produção (cópia local somente leitura); só agregados aqui",
                     "auditoria": ec_livro.auditoria(rows)}
        unit = ec_livro.custos_unitarios(rows)
        out["orcamentos_mensais_ia"] = {
            "premissas": {"horas_mes": ec_livro.HORAS_MES, "ativos": ec_livro.ATIVOS + 0, "reserva": ec_livro.RESERVA,
                          "ativos_nota": "INFERIDO (2 chamadas ORACLE por hora no livro)",
                          "taxa_evento": "PARAMÉTRICA ilustrativa; a taxa real de eventos não está no livro (NÃO VERIFICADO)",
                          "politica": "evento primeiro, barato primeiro (pré-declarada em ec_livro.cenario_orcamento)",
                          "ganho_financeiro": "NÃO DEMONSTRADO: 24-J mediu 0 decisões mudadas pela IA; nenhum agente de IA tem marginal comprovada"},
            "cenarios": {str(b): {str(int(e * 100)) + "pct_horas_com_evento": ec_livro.cenario_orcamento(b, unit, e)
                                  for e in ec_livro.TAXA_EVENTO_ILUSTRATIVA} for b in ORCAMENTOS}}
    else:
        out["ia"] = {"auditoria": "NÃO VERIFICADO (livro de IA indisponível nesta execução)"}
        out["orcamentos_mensais_ia"] = "NÃO VERIFICADO"
    try:
        import ec_prompts
        out["pipeline_fixture_ia_e_cache"] = ec_prompts.sondar()
    except Exception as e:  # noqa: BLE001
        out["pipeline_fixture_ia_e_cache"] = f"indisponível: {type(e).__name__}"
    if medicao:
        import ec_medicao
        out["medicao_local"] = ec_medicao.medir()
        out["medicao_memo"] = ec_medicao.medir_memo()
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--livro", default=os.environ.get("PALACIO_LIVRO_IA"))
    ap.add_argument("--sem-medicao", action="store_true")
    ap.add_argument("--saida", default=str(RAIZ / "docs/homologacao/dados/economia.json"))
    a = ap.parse_args()
    d = montar(a.livro, not a.sem_medicao)
    Path(a.saida).write_text(json.dumps(d, ensure_ascii=False, indent=1, default=str), "utf-8")
    print("gravado", a.saida)
