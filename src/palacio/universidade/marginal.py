"""Contribuição marginal (leave-one-out). Motor simplificado e determinístico: o conselho decide por maioria (>= 2 votos e estritamente
maior); a posição decidida no fechamento do dia d rende o retorno r[d] (retorno realizado APÓS a decisão); custo por lado opcional.
Para dados REAIS reaproveita-se o resultado já produzido (docs/homologacao/dados/baixa_frequencia_agentes.json, motor com custos e
controle aleatório); agentes sem sinal histórico ficam 'sem evidência disponível'. Nunca se inventa sinal."""
import json
from pathlib import Path

CAMINHO_REAL = Path(__file__).resolve().parents[3] / "docs/homologacao/dados/baixa_frequencia_agentes.json"
CONSELHO_REAL = "conselho_6_vozes_com_LEVELS_VISION"


def valor_conselho(votos: dict, retornos, vozes, custo_lado: float = 0.0015) -> float:
    pos, total = 0.0, 0.0
    for d, r in enumerate(retornos):
        nb = sum(votos[v][d] == 1 for v in vozes)
        nw = sum(votos[v][d] == 2 for v in vozes)
        novo = 1.0 if (nb >= 2 and nb > nw) else 0.0 if (nw >= 2 and nw > nb) else pos
        if novo != pos:
            total -= custo_lado
        pos = novo
        total += pos * r
    return total


def leave_one_out(vozes, valor) -> dict:
    """contribuição de X = valor(todos) - valor(todos sem X). Positivo: X ajuda."""
    vozes = tuple(vozes)
    cheio = valor(vozes)
    return {v: cheio - valor(tuple(x for x in vozes if x != v)) for v in vozes}


def contribuicao_real_armazenada(catalogo: dict, caminho=None) -> dict:
    d = json.loads(Path(caminho or CAMINHO_REAL).read_text("utf-8"))
    bloco = d[CONSELHO_REAL]
    contrib = bloco["contribuicao_por_agente"]
    out = {}
    for nome in catalogo:
        if nome in contrib:
            c = contrib[nome]
            out[nome] = {"situacao": "medida", "liquida_pp": c["contribuicao_liquida_pp"], "bruta_pp": c["contribuicao_bruta_pp"],
                         "delta_operacoes": c["delta_operacoes"], "leitura": c["leitura"],
                         "fonte": "baixa_frequencia_agentes.json (conselho de 6 vozes, 654 dias, BTC+ETH, exploratório, 1 janela, sem IC por agente)"}
        elif nome in ("ORACLE", "MAGNUS"):
            out[nome] = {"situacao": "sem evidência disponível", "motivo": "depende de IA paga; sem sinal histórico (só contrato de exportação)"}
        else:
            out[nome] = {"situacao": "sem evidência disponível", "motivo": "sem sinal direcional histórico (agente de dados/risco/execução ou sem cache de sinais)"}
    return out
