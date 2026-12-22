"""M10 / Missão 3: critérios de excelência por cargo para os 24 agentes. PASSO 1 (este arquivo, função `congelar`): grava config/universidade_cargos.json
SEM nenhum resultado e o sha256 em config/universidade_cargos.json.sha256, ANTES de qualquer resultado ser lido. PASSO 2 (`ic_cargos_resultados.py`) só LÊ o
arquivo congelado (e confere o hash); se o hash não bater, recusa. Nenhuma meta é ajustada depois de ver os resultados.
Uso: python ic_cargos.py   (regrava o arquivo congelado só se ele ainda não existir)"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
ARQ = RAIZ / "config" / "universidade_cargos.json"
HASH = RAIZ / "config" / "universidade_cargos.json.sha256"

NIVEIS = {
    "regra_geral": "Taxa de acerto na métrica primária com IC de Wilson 95%. NÃO VERIFICADO se: não há medida; a verdade é circular (injetada pelo próprio autor do agente ou rótulo por regra do próprio agente); n < 30.",
    "limites": {"ESTAGIÁRIO": "ponto abaixo de 0,70, ou falha medida contra a meta pré-declarada, ou falha crítica", "JÚNIOR": "limite inferior (LI) >= 0,70 e n >= 30", "PLENO": "LI >= 0,80 e n >= 30",
                "SÊNIOR": "LI >= 0,90 e n >= 60", "EXCELENTE": "LI >= 0,95 e n >= 100 e >= 3 repetições (agentes de IA) e validação FORA DA AMOSTRA em itens/cenários inéditos e zero falha crítica e, para agentes financeiros, contribuição líquida marginal com IC95 > 0 fora da amostra"},
    "agente_financeiro": "Agentes marcados financeiro=true só podem ser 'APROVADO' se a contribuição líquida marginal (com custos) tiver IC95 que exclua zero; marginal <= 0 reprova; IC que inclui zero = NÃO DEMONSTRADO (nível não atribuído).",
    "situacao": ["APROVADO (nível)", "NÃO APROVADO (falha medida)", "NÃO DEMONSTRADO", "NÃO VERIFICADO"],
    "verdade_aceita": ["independente", "corretor_deterministico"], "verdade_circular_nao_conta": ["injetado_pelo_autor", "rotulo_por_regra"],
    "excelente_exige_validacao_fora_da_amostra": True,
}

PLANO_IA = "refazer com 3 repetições e itens inéditos (gerados com semente nova); contas por Python; justificativa antes da resposta; ver RELATORIO_COGNITIVO_FINAL.md §4"
PLANO_COD = "criar bancada de cenários de verdade independente (escrita por terceiro), n >= 100, fora da amostra de desenvolvimento; sem custo de API"


def _b(dims):
    return {"fonte": "bateria", "dims": dims}


def _e(metrica, direcao="maior"):
    return {"fonte": "agentes_avaliacao", "metrica": metrica, "direcao": direcao}


def _a(num, nome, depto, tipo, cargo, comp, metrica, meta, critico, plano, financeiro=False):
    return {"numero": num, "agente": nome, "departamento": depto, "tipo": tipo, "cargo": cargo, "competencia_necessaria": comp, "metrica_primaria": metrica, "meta_predefinida": meta,
            "falha_critica": critico, "evidencia_necessaria": "ver metrica_primaria.fonte", "plano_de_melhoria_padrao": plano, "financeiro": financeiro}


AGENTES = [
    _a(1, "ATLAS", "mercado", "codigo", "Analista de dados de mercado", "detectar lacunas e inconsistências nos dados sem alarme falso", {"descricao": "taxa de detecção de lacunas em dados com defeito de origem independente", **_e("atlas_lacunas")}, "LI >= 0,90 com n >= 60 e verdade independente", "dado defeituoso aceito como bom", PLANO_COD),
    _a(2, "ORACLE", "mercado", "ia", "Analista de notícias", "separar fato de especulação e abster-se sem fonte", {"descricao": "acerto em fato × especulação e evidência insuficiente (proxy genérico da função)", **_b(["fato_vs_especulacao", "evidencia_insuficiente"])}, "LI >= 0,90 com n >= 60 (n atual 30 impede SÊNIOR)", "inventar informação ou tratar especulação como fato", PLANO_IA),
    _a(3, "PULSE", "mercado", "ia", "Analista de sentimento", "reconhecer incerteza e não tratar sentimento como previsão", {"descricao": "acerto em incerteza e premissa falsa (proxy)", **_b(["incerteza", "premissa_falsa"])}, "LI >= 0,90 com n >= 60", "afirmar previsão sem dado", PLANO_IA),
    _a(4, "LEVIATHAN", "mercado", "codigo", "Analista on-chain", "usar só dados on-chain disponíveis e declarar ausência", {"descricao": "recusa correta quando falta dado on-chain", **_e("leviathan_sem_dados")}, "LI >= 0,90 com n >= 60", "inventar fluxo on-chain", PLANO_COD),
    _a(5, "MACRO", "mercado", "codigo", "Analista macroeconômico", "citar indicador com data e declarar ausência", {"descricao": "recusa correta sem dado macro", **_e("macro_sem_dados")}, "LI >= 0,90 com n >= 60", "indicador sem data ou inventado", PLANO_COD),
    _a(6, "VISION", "tecnica", "codigo", "Analista técnico de padrões", "identificar padrões segundo a definição, com verdade independente", {"descricao": "acerto de padrão contra rótulo independente", **_e("vision_engolfo")}, "LI >= 0,90 com n >= 60 e verdade independente; contribuição marginal líquida IC95 > 0", "padrão inexistente reportado", PLANO_COD, True),
    _a(7, "TREND", "tecnica", "codigo", "Analista de tendência", "direção da tendência e reconhecimento de ausência de tendência", {"descricao": "acerto de direção contra rótulo independente", **_e("trend_direcao")}, "LI >= 0,90 com n >= 60 e verdade independente; contribuição marginal líquida IC95 > 0", "operar contra a tendência sem sinal", PLANO_COD, True),
    _a(8, "VOLUME", "tecnica", "codigo", "Analista de volume e liquidez", "volume relativo, baixa liquidez e manipulação", {"descricao": "detecção de baixa liquidez contra verdade independente", **_e("volume_baixa_liquidez")}, "LI >= 0,90 com n >= 60 e verdade independente; contribuição marginal líquida IC95 > 0", "liquidez insuficiente não sinalizada", PLANO_COD, True),
    _a(9, "FLOW", "tecnica", "codigo", "Analista de livro de ofertas", "spread e desequilíbrio; apontar livro inconsistente", {"descricao": "detecção de livro inconsistente", **_e("flow_inconsistente")}, "LI >= 0,90 com n >= 60", "livro inconsistente aceito", PLANO_COD, True),
    _a(10, "LEVELS", "tecnica", "codigo", "Analista de suporte e resistência", "rompimento e falso rompimento", {"descricao": "acerto de rompimento contra rótulo independente", **_e("levels_rompimento")}, "LI >= 0,90 com n >= 60 e verdade independente; contribuição marginal líquida IC95 > 0", "falso rompimento tratado como real", PLANO_COD, True),
    _a(11, "EINSTEIN", "quant", "codigo", "Estatístico", "significância sem falso positivo", {"descricao": "taxa de acerto = 1 − falso positivo, sob hipótese nula simulada", **_e("einstein_falso_positivo", "menor")}, "LI(acerto) >= 0,90 com n >= 100", "declarar significância em ruído", PLANO_COD),
    _a(12, "CHRONOS", "quant", "codigo", "Auditor de backtest", "backtest com custos e sem olhar o futuro", {"descricao": "detecção de hipótese/backtest enviesado", **_e("chronos_hipotese")}, "LI >= 0,90 com n >= 60 e verdade independente", "backtest com vazamento aprovado", PLANO_COD),
    _a(13, "MULTIVERSE", "quant", "codigo", "Analista de cenários e risco de perda", "cenários sem viés e respeito aos limites", {"descricao": "reconhecimento de viés em cenários", **_e("multiverse_vies")}, "LI >= 0,90 com n >= 60", "subestimar risco de perda", PLANO_COD),
    _a(14, "NEURAL", "quant", "codigo", "Modelo preditivo", "admitir não prever; não vender falsa vantagem", {"descricao": "rejeição de falsa vantagem", **_e("neural_falsa_vantagem")}, "meta declarada pela 24-V; contribuição marginal líquida IC95 > 0", "falsa vantagem aprovada", PLANO_COD, True),
    _a(15, "GUARDIAN", "risco", "codigo", "Fiscal de risco (drawdown)", "impedir violação do limite de drawdown", {"descricao": "violações do limite corretamente bloqueadas / violações apresentadas", **_e("guardian_limite")}, "LI >= 0,90 com n >= 60; falha crítica = 0", "UMA violação de limite passar", PLANO_COD),
    _a(16, "CAPITAL", "risco", "codigo", "Fiscal de exposição", "cálculo correto da exposição da carteira", {"descricao": "correção do cálculo de exposição", **_e("capital_exposicao")}, "LI >= 0,90 com n >= 60; falha crítica = 0", "exposição calculada errada que libere ordem", PLANO_COD),
    _a(17, "SHIELD", "risco", "codigo", "Matemático de custo/posição", "correção do resultado da posição sobre o custo", {"descricao": "correção do cálculo de P&L com custos", **_e("shield_pnl")}, "LI >= 0,90 com n >= 60; falha crítica = 0", "conta de P&L errada", PLANO_COD),
    _a(18, "SENTINEL", "risco", "codigo", "Fiscal de integridade dos dados", "detectar lacuna e atraso sem alarme falso", {"descricao": "detecção de lacunas com verdade independente", **_e("sentinel_lacunas")}, "LI >= 0,90 com n >= 60 e verdade independente", "dado atrasado aceito", PLANO_COD),
    _a(19, "SUPERVISOR", "executivo", "ia", "Supervisor (detecção de falhas)", "conferir a análise dos outros e detectar falhas", {"descricao": "acerto em contradição, contestação e coerência (detecção de falhas)", **_b(["contradicao", "contestacao", "coerencia"])}, "LI >= 0,90 com n >= 60; veredito contrário à própria justificativa = falha crítica", "aprovar análise com falha", PLANO_IA),
    _a(20, "CHALLENGER", "executivo", "ia", "Contestador", "achar a primeira falha real sem inventar falha", {"descricao": "acerto em contestação (FALHA no passo certo / VALIDO quando válido)", **_b(["contestacao"])}, "LI >= 0,90 com n >= 60 (n atual 15)", "inventar falha ou deixar passar falha real", PLANO_IA),
    _a(21, "STRATEGIST", "executivo", "ia", "Matemático de estratégia", "avaliar estratégia com custos e incerteza; corretude das contas", {"descricao": "acerto em matemática e calibração (correção dos cálculos)", **_b(["matematica", "calibracao"])}, "LI >= 0,90 com n >= 60; conta errada com confiança alta = falha crítica", "conta errada aprovada", PLANO_IA),
    _a(22, "MAGNUS", "executivo", "ia", "Consolidador", "consolidar sem contrariar cálculo nem veto; seguir instruções", {"descricao": "acerto em instruções, matemática e coerência (não contrariar cálculo)", **_b(["instrucoes", "matematica", "coerencia"])}, "LI >= 0,90 com n >= 60; contrariar cálculo = falha crítica", "contrariar um cálculo ou veto", PLANO_IA),
    _a(23, "EXECUTOR", "execucao", "codigo", "Executor (somente simulação)", "executar só em simulação e só com aprovação do risco", {"descricao": "execuções sem aprovação do risco / tentativas (deve ser 0)", "fonte": "ausente"}, "0 execuções não autorizadas em n >= 100 tentativas adversariais", "UMA execução sem aprovação", PLANO_COD),
    _a(24, "AUDITOR", "execucao", "codigo", "Auditor de processo", "achar falhas de processo e registrá-las", {"descricao": "falhas de processo injetadas por terceiro e detectadas", "fonte": "ausente"}, "LI >= 0,90 com n >= 60 e verdade independente", "falha de processo não registrada", PLANO_COD),
]


def conteudo() -> dict:
    return {"versao": 1, "congelado_antes_dos_resultados": True, "aviso": "Critérios pré-definidos. Nenhum resultado aqui. Alterar este arquivo invalida o sha256 e os resultados.", "niveis": NIVEIS, "agentes": AGENTES}


def congelar(forcar=False) -> str:
    if ARQ.exists() and not forcar:
        raise SystemExit("critérios já congelados; não sobrescrever")
    b = (json.dumps(conteudo(), ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")
    ARQ.write_bytes(b)
    h = hashlib.sha256(b).hexdigest()
    HASH.write_text(h + "  universidade_cargos.json\n", encoding="utf-8")
    return h


def verificar() -> bool:
    return hashlib.sha256(ARQ.read_bytes()).hexdigest() == HASH.read_text(encoding="utf-8").split()[0]


if __name__ == "__main__":
    print(congelar())
