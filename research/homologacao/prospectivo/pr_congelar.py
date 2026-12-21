"""Gera UMA vez protocolo_prospectivo.json e o hash SHA-256 em arquivo separado. Recusa sobrescrever (congelado)."""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "baixa_frequencia"))
sys.path.insert(0, str(AQUI.parent / "rentabilidade_m5"))
import bf_estrategias as E  # noqa: E402
import m5_estrategias as S  # noqa: E402
import pr_avaliador as AV  # noqa: E402
import pr_spec as SP  # noqa: E402


def construir() -> dict:
    alfa = AV.ALFA_FAMILIA / AV.HOLM
    sharpes = (0.5, 1.0, 2.0, 3.0)
    return {
        "versao": 1,
        "advertencia": ("Os pontos de 30, 60 e 90 dias NÃO são evidência estatística suficiente: são pontos de acompanhamento (monitorar falhas, reprovar cedo). "
                        "Aprovação só na avaliação confirmatória, com no mínimo 365 dias de simulação, e mesmo assim só como candidata a sombra/produção sob autorização do fundador."),
        "janela": {"inicio_utc": "2026-12-16T00:00:00Z", "inicio_open_time_ms": 1_797_379_200_000, "aquecimento_dias": AV.AQUECIMENTO,
                   "nota": "marcos contados em dias de SIMULAÇÃO após 30 dias de aquecimento dos sinais, todos dentro do arquivo prospectivo (61, 91 e 121 candles por ativo); "
                           "nenhum dado anterior a 2026-12-16 entra nos sinais"},
        "acompanhamento_dias_de_simulacao": list(AV.PONTOS),
        "dados": {"ativos": ["BTCUSDT", "ETHUSDT"], "tipo": "candles diários spot FECHADOS UTC", "coleta": "manual, sob demanda do operador, somente leitura, nunca agendada, nunca na VPS",
                  "arquivo": "local, fora do git, append-only com hash encadeado"},
        "estrategias": {
            "H-LF1": {"regra": "por bolso (50/50 BTC/ETH): comprado se close[d]/close[d-30]-1 > 0, senão caixa", "parametros": {"janela_momentum": E.JANELA_MOM}},
            "H-LF2": {"regra": "H-LF1 com tamanho min(1, 0,40/vol20 anualizada), banda 10 pp", "parametros": {"janela_momentum": E.JANELA_MOM, "janela_vol": E.JANELA_VOL, "alvo_vol": E.ALVO_VOL, "banda": E.BANDA_LF2}},
            "H-LF3": {"regra": "rotação BTC/ETH/caixa às segundas, histerese 5 pp, capital único", "parametros": {"janela_momentum": E.JANELA_MOM, "histerese": E.HISTERESE_LF3}},
            "M5-2": {"regra": "comprado se a média dos retornos de 30 dias ponderada pelo volume do dia > 0", "parametros": {"janela": S.JANELA_VWM}},
            "M5-3": {"regra": "posição = 0,5*[ret30>0] + 0,5*[ret5<0]", "parametros": {"janela_momentum": S.JANELA_MOM, "janela_reversao": S.JANELA_REV, "peso_momentum": 0.5, "peso_reversao": 0.5}},
            "M5-4": {"regra": "H-LF1 com bloqueio se funding médio de 7 dias > 0,03% por 8 h", "parametros": {"limiar_funding": S.LIMIAR_FUNDING}, "estado": "NÃO AVALIADO nos marcos: exige coleta de funding"},
            "HF-2": {"regra": "pré-registrada em TRES_HIPOTESES_FINANCEIRAS.md (EWMA, meta 40%, saída a 120%, banda 25%)", "estado": "NÃO IMPLEMENTADA no avaliador; congelada só por referência"},
        },
        "execucao": "sinal no fechamento de d; ordem na abertura de d+1; spot, sem alavancagem, sem venda a descoberto; US$ 10.000 simulados; encerramento final com custo",
        "custos": {"oficial": {"taxa": 0.0010, "slippage": 0.0005}, "estresse": {"taxa": 0.0015, "slippage": 0.0020}, "taxa": "observada (tabela pública)", "slippage": "estimado (premissa)"},
        "benchmarks": ["caixa", "bh_50_50", "bh_exposicao_equivalente", "controle_aleatorio_giro"],
        "criterios_aprovacao": {
            "marcos_30_60_90": "nunca aprovam; só INCONCLUSIVO ou SINAL DE REPROVAÇÃO PRECOCE (a partir de 60 dias, limite superior do IC95% do retorno diário médio contra o caixa < 0)",
            "dias_minimos_confirmatorio": AV.CONFIRMATORIO_DIAS,
            "confirmatorio": ["1 retorno líquido composto > 0 (oficial)", "2 limite inferior do IC95% da diferença contra B&H de exposição equivalente > 0 e p de Holm < 0,05 contra o caixa",
                              "3 queda máxima <= a do B&H 50/50", "4 retorno > 0 no cenário elevado", "5 >= 60% dos blocos trimestrais positivos e >= 2 de 3 tercis de volatilidade positivos",
                              "6 percentil >= 95 no controle aleatório de giro equivalente"],
            "familia_confirmatoria": "5 estratégias x {caixa, B&H equivalente} = 10 testes (Holm); Sharpe deflacionado com N = 164 e sensibilidade 300"},
        "regras_de_risco": {"alavancagem": 0, "venda_a_descoberto": False, "dinheiro_real": False, "chamadas_pagas": False,
                            "alerta_queda_maxima_pct": AV.LIMITE_QUEDA_PCT, "acao_do_alerta": "apenas marcar a estratégia como EM OBSERVAÇÃO no relatório; nenhuma ação automática"},
        "estatistica": {"alpha_familia": 0.05, "holm_testes": AV.HOLM, "unilateral": True, "semente": AV.SEMENTE, "n_testes_sharpe_deflacionado": [154, 300],
                        "bootstrap": {"tipo": "estacionário", "bloco_medio": 20, "reamostragens": 5000}, "controle_aleatorio": {"trajetorias": 1000, "semente": AV.SEMENTE}},
        "poder": {
            "premissas": ["retornos diários i.i.d. normais (cripto tem caudas pesadas e clusters: poder real menor)", "teste unilateral de Sharpe > 0 com alfa = 0,05/6 (Holm, pior caso do 1º passo)",
                          "Sharpe verdadeiro constante e conhecido", "sem deflação por N testes (ela reduz ainda mais o poder)",
                          "o teste contra o B&H de exposição equivalente tem informação menor que o teste contra zero: estes valores são um TETO"],
            "pontos": [{"dias": k, "poder_por_sharpe_verdadeiro": {str(s): round(AV.poder(s, k, alfa), 6) for s in sharpes},
                        "sharpe_minimo_detectavel_80pct": round(AV.sharpe_minimo_detectavel(k, alfa), 4)} for k in AV.PONTOS],
            "dias_para_sharpe_1_com_80pct_de_poder": round(365 * ((AV.sharpe_minimo_detectavel(365, alfa)) / 1.0) ** 2, 1)},
    }


def main():
    if SP.ARQ_JSON.exists() or SP.ARQ_HASH.exists():
        print("protocolo já congelado; recusa sobrescrever", file=sys.stderr)
        return 1
    txt = json.dumps(construir(), ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    SP.ARQ_JSON.write_bytes(txt.encode("utf-8"))
    SP.ARQ_HASH.write_text(f"{SP.hash_canonico(txt.encode('utf-8'))}  protocolo_prospectivo.json\n", encoding="utf-8")
    print(SP.ARQ_HASH.read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
