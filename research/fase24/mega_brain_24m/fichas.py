"""Fase 24-M: ficha individual dos 24 agentes (gera FICHAS_24_AGENTES.json e docs/fase-24m/FICHAS_24_AGENTES.md).

Classificação por REGRAS FIXAS (escritas antes de calcular; nenhuma nota subjetiva):
 1 CRÍTICO                 taxa de erro de execução em produção (desde 16/12) >= 20%
 2 PRECISA DE MELHORIAS    qualquer um: (a) exceção ou falha silenciosa no centro de treinamento (versão de produção);
                           (b) agente de IA com >= 3 dos 10 elementos exigidos ausentes no prompt atual, ou >= 10%
                           de respostas inválidas; (c) calibração medida pior que a referência (habilidade < 0)
 3 EVIDÊNCIA INSUFICIENTE  passou em 1–2 mas não há tarefa verificável nem amostra (>= 30 execuções reais) para medir
                           competência
 4 SATISFATÓRIO            passou em 1–2 e a função é verificável por teste/medida, sem contribuição negativa
 5 EXCELENTE               SATISFATÓRIO + contribuição marginal positiva com p de Holm < 0,05 e IC fora de zero
Cada agente recebe a classe da PRODUÇÃO (v1) e a classe com as melhorias experimentais v2 (só o que foi medido).
"""
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.mega_brain import agentes_robustos as R  # noqa: E402
from palacio.mega_brain import centro_treinamento as T  # noqa: E402

# categoria, função, decide?, entradas, quem usa a saída, melhoria concreta
META = {
    "ATLAS": ("científico", "consolida os dados de mercado e conta problemas de qualidade", "não decide",
              "candles, pares", "conselho (contexto)", "conta incoerências que ninguém bloqueia; validar antes de calcular"),
    "ORACLE": ("científico", "triagem das manchetes de 24 h", "não decide (WAIT em 100% das respostas)",
               "títulos, fonte, data", "conselho (contexto)", "uma chamada por hora para os dois ativos, só notícias novas, ritmo diário"),
    "PULSE": ("científico", "lê o índice de medo e ganância", "não decide (WAIT em 100%)", "índice agregado",
              "conselho (contexto)", "tratar índice ausente sem exceção; sem poder preditivo comprovado (Fase 06)"),
    "LEVIATHAN": ("científico", "descreve a atividade on-chain do Bitcoin", "não decide", "API on-chain pública",
                  "conselho (contexto)", "recusar resposta sem origem; dado descritivo, sem alvo verificável"),
    "MACRO": ("científico", "indicadores macroeconômicos e calendário do FOMC", "não decide", "inflação, juros, FOMC",
              "conselho (contexto)", "recusar resposta sem origem; calendário parcial"),
    "VISION": ("financeiro", "MACD, RSI, Bollinger e VWAP", "não decide", "candles", "conselho (contexto)",
               "validar quantidade e qualidade dos candles antes de calcular"),
    "TREND": ("financeiro", "cruzamento de médias SMA10×30 e posição vs SMA100", "DECIDE a entrada (BUY) e objeta (SMA100)",
              "candles", "núcleo e pipeline", "sem vantagem de acerto medida; objeção da SMA100 reduz perdas (não significativo)"),
    "VOLUME": ("financeiro", "volume atual contra a média", "objeta entradas com volume baixo", "candles",
               "núcleo e pipeline", "tratar volume zero como dado ausente, não como volume baixo"),
    "FLOW": ("financeiro", "spread e desequilíbrio do livro de ofertas", "não decide", "livro de ofertas ao vivo",
             "conselho (contexto)", "sem histórico do livro: impossível medir"),
    "LEVELS": ("financeiro", "suportes, resistências e Fibonacci", "não decide", "candles", "conselho (contexto)",
               "validar candles; acerto de rompimento abaixo da taxa base (não significativo)"),
    "EINSTEIN": ("científico", "estatística do retorno (t-teste, assimetria)", "não decide", "candles",
                 "conselho (contexto)", "validar candles"),
    "CHRONOS": ("científico", "teste histórico de cruzamento de médias", "não decide", "candles", "conselho (contexto)",
                "nenhuma falha encontrada nos cenários"),
    "MULTIVERSE": ("científico", "simulação de cenários de preço", "não decide", "candles", "conselho (contexto)",
                   "probabilidade de queda mal calibrada (Brier pior que a referência)"),
    "NEURAL": ("científico", "regressão logística de direção", "não decide (ele mesmo avisa: 'não usar')", "candles",
               "conselho (contexto)", "calibração pior que a referência; manter sem autoridade"),
    "GUARDIAN": ("proteção", "mede o drawdown da carteira", "objeta no limite (nunca disparou)", "carteira, cotações",
                 "núcleo e pipeline", "tratar carteira inconsistente sem exceção"),
    "CAPITAL": ("proteção", "mede a exposição da carteira", "não decide", "carteira, cotações", "painel",
                "divisão por zero com patrimônio zero"),
    "SHIELD": ("proteção", "acompanha o resultado da posição aberta", "não decide", "carteira, cotações", "painel",
               "posição sem cotação gera exceção"),
    "SENTINEL": ("proteção", "bloqueia entradas com dado ruim", "objeta (bloqueia entrada)", "candles, cotações, relógio",
                 "núcleo e pipeline", "só via lacunas e cotação atrasada: dado vazio/NaN/duplicado passa como 'íntegro'"),
    "SUPERVISOR": ("operacional", "consolida os relatórios (IA)", "não decide (WAIT em 100%)", "relatórios",
                   "CHALLENGER e MAGNUS", "prompt v2 com contradições e abstenção; 14 reuniões só"),
    "CHALLENGER": ("operacional", "contesta a proposta (IA)", "não decide", "relatórios, proposta", "MAGNUS",
                   "prompt v2 exige contestação quando a proposta não é WAIT"),
    "STRATEGIST": ("operacional", "define tamanho e invalidação (IA)", "não decide", "proposta, limites", "MAGNUS",
                   "prompt v2 limita ao teto recebido"),
    "MAGNUS": ("operacional", "propõe a decisão final ao motor de risco (IA)", "propõe; o risco veta (WAIT em 100%)",
               "síntese, contestação, estratégia", "motor de risco", "prompt v2 proíbe ignorar o veto do risco"),
    "EXECUTOR": ("operacional", "executa ordens aprovadas na carteira simulada", "executa; nenhuma ordem chegou",
                 "decisão aprovada", "carteira simulada", "função nunca exercitada em produção (0 ordens); coberta por testes"),
    "AUDITOR": ("operacional", "registra a reunião e a cadeia de auditoria", "não decide", "tudo", "auditoria",
                "função coberta por testes; sem alvo mensurável"),
}
IA = ("ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
PREDITIVOS = {"VISION": "VISION_MACD", "TREND": "TREND", "VOLUME": "VOLUME", "EINSTEIN": "EINSTEIN", "LEVELS": "LEVELS",
              "NEURAL": "NEURAL", "MULTIVERSE": "MULTIVERSE"}


def classificar(a: dict, treino_v1: dict, prompts: dict, calib: dict, nome: str) -> tuple[str, list[str]]:
    motivos = []
    prod = a["producao_desde_16_12"]
    exec_ = prod["execucoes"] - prod["sem_evento"]
    taxa_erro = prod["erro"] / exec_ if exec_ else 0
    if taxa_erro >= 0.20:
        return "CRÍTICO", [f"erro de execução em {taxa_erro:.0%} das execuções em produção ({prod['erro']}/{exec_})"]
    t = treino_v1["por_agente"].get(nome)
    if t and (t["excecao"] or t["falha_silenciosa"]):
        motivos.append(f"centro de treinamento (v1): {t['excecao']} exceção(ões), {t['falha_silenciosa']} falha(s) silenciosa(s): "
                       + ", ".join(t["falhas"]))
    if nome in IA:
        pa = prompts["agentes"][nome]
        if len(pa["elementos_ausentes"]) >= 3:
            motivos.append(f"prompt atual sem {len(pa['elementos_ausentes'])} de 10 elementos: "
                           + ", ".join(pa["elementos_ausentes"]))
        ia = a.get("ia")
        if ia and ia["chamadas"] and ia["invalidas"] / ia["chamadas"] >= 0.10:
            motivos.append(f"{ia['invalidas']}/{ia['chamadas']} respostas de IA inválidas")
    if calib.get(nome, {}).get("habilidade") is not None and calib[nome]["habilidade"] < 0:
        motivos.append(f"calibração pior que a referência (habilidade {calib[nome]['habilidade']:+.3f})")
    if motivos:
        return "PRECISA DE MELHORIAS", motivos
    amostra = prod["execucoes"] - prod["sem_evento"]
    verificavel = nome in PREDITIVOS or a["ablacao"] is not None or META[nome][0] == "proteção"
    if not verificavel or amostra < 30:
        return "EVIDÊNCIA INSUFICIENTE", [("sem tarefa verificável gravada" if not verificavel else f"amostra de {amostra} execuções")]
    ab = a["ablacao"]
    if ab and ab.get("piora_significativa"):
        return "EXCELENTE", ["a remoção piora o resultado com p de Holm < 0,05"]
    return "SATISFATÓRIO", ["executa sem falha e passa em todos os cenários; contribuição significativa não demonstrada"]


def main():
    av = json.loads((AQUI / "AVALIACAO_AGENTES.json").read_text(encoding="utf-8"))
    prompts = json.loads((AQUI / "RESULTADO_PROMPTS.json").read_text(encoding="utf-8"))
    reg = json.loads((AQUI / "REGISTRO_AGENTES.json").read_text(encoding="utf-8"))
    evo = json.loads((AQUI / "RESULTADO_EVOLUCAO.json").read_text(encoding="utf-8"))["agentes"]
    cal = {"NEURAL": reg["calibracao"]["NEURAL_prob_alta_1h"], "MULTIVERSE": reg["calibracao"]["MULTIVERSE_prob_queda_24h"]}
    v1 = T.treinar()
    v2f = dict(T.FUNCOES)
    v2f.update(R.funcoes_v2())
    v2 = T.treinar(v2f)
    fichas = {}
    for nome, a in av["agentes"].items():
        classe, motivos = classificar(a, v1, prompts, cal, nome)
        # com as melhorias v2: só retira motivos que o experimento corrigiu e que foram medidos
        classe2, motivos2 = classificar(a, v2, {"agentes": {k: {**p, "elementos_ausentes": [] if k in IA else p["elementos_ausentes"]}
                                                           for k, p in prompts["agentes"].items()}}, cal, nome) \
            if classe != "CRÍTICO" else ("CRÍTICO", ["ORACLE otimizado resolve a causa (replay), mas não está integrado"])
        cat, funcao, decide, entradas, usado_por, melhoria = META[nome]
        ev = evo.get(nome)
        fichas[nome] = {
            "categoria": cat, "funcao": funcao, "influencia_decisao": decide, "entradas": entradas,
            "saida_usada_por": usado_por, "usa_modelo": nome in IA,
            "producao": {k: a["producao_desde_16_12"][k] for k in ("execucoes", "ok", "erro", "sem_evento", "taxa_sucesso", "com_objecao")},
            "memoria_registros": a["memoria_entradas"], "ia": a["ia"], "latencia": a["calculo_historico"],
            "precisao_24h": a["precisao_24h"], "ablacao": a["ablacao"], "ablacao_objecao_sma100": a["ablacao_objecao_sma100"],
            "calibracao": cal.get(nome), "centro_de_treinamento_v1": v1["por_agente"].get(nome),
            "centro_de_treinamento_v2": v2["por_agente"].get(nome),
            "evolucao": ev and {k: ev[k] for k in ("ok_antes", "ok_depois", "divergencias_em_dados_limpos", "veredito")},
            "prompt": prompts["agentes"][nome], "prompt_v2": prompts["antes_depois"].get(nome),
            "classe_producao": classe, "motivos": motivos, "classe_com_v2": classe2, "motivos_v2": motivos2,
            "melhoria_individual": melhoria}
    (AQUI / "FICHAS_24_AGENTES.json").write_text(json.dumps(fichas, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    cont = lambda k: {c: sum(f[k] == c for f in fichas.values()) for c in  # noqa: E731
                      ("EXCELENTE", "SATISFATÓRIO", "PRECISA DE MELHORIAS", "CRÍTICO", "EVIDÊNCIA INSUFICIENTE")}
    print("produção:", cont("classe_producao"))
    print("com v2:", cont("classe_com_v2"))
    for n, f in fichas.items():
        print(f"{n:11s} {f['categoria']:11s} {f['classe_producao']:22s} -> {f['classe_com_v2']}")


if __name__ == "__main__":
    main()
