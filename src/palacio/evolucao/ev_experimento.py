"""Experimento M9 A-F (missão 5): DESENHO, PRÉ-REGISTRO COM HASH, ORÇAMENTO e pipeline testável em modo SIMULADO. Nada é pago aqui.

Variantes (mesmo modelo, mesmo teto de saída, mesmo orçamento de tokens de memória):
 A original | B memória ALEATÓRIA (episódios sorteados, mesmo orçamento) | C memória episódica (recuperação seletiva) |
 D Reflexion SEM verificador (EXCLUSIVAMENTE laboratório; nunca vai a produção) | E Reflexion COM verificador externo (experimento independente) | F determinístico (0 chamadas).
Comparações primárias (Holm sobre 4): C-A, C-B, E-C, E-D. Métrica primária: acerto por item, pareado, nos itens da partição 'final' (nunca usada para ensinar nem decidir).
Este experimento é SEPARADO do piloto A/E congelado (research/fase24/experimento_ae), que não é lido nem alterado.
O modo simulado só testa o pipeline: efeitos 'plantados' no provedor falso NÃO são evidência de aprendizado."""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from statistics import NormalDist

from palacio.cognicao.metricas import holm, mcnemar_exato
from palacio.evolucao import ev_exercicios as EX

RAIZ = Path(__file__).resolve().parents[3]
VARIANTES = ("A", "B", "C", "D", "E", "F")
PRIMARIAS = (("C", "A"), ("C", "B"), ("E", "C"), ("E", "D"))
PRECO_HAIKU = (0.10, 0.50)                    # US$/1M tokens (entrada, saída), config/models.yaml
TETO_DIA, TETO_MES, MARGEM_DIA = 0.50, 5.00, 0.10
MEDIDO = {"entrada_media": 540, "saida_media": 204, "usd_por_chamada": 0.1934438 / 1240}   # livro real 24-T (usage da API): 1.240 chamadas cobradas
ROTULO_SIM = "SIMULADO: valida o pipeline; sem valor de prova"
ARQUIVOS_CONGELADOS = ("src/palacio/evolucao/ev_exercicios.py", "src/palacio/evolucao/ev_experimento.py")


# ---------------- tamanho de amostra ----------------
def tamanho_amostra_pareado(delta, psi, alpha, poder=0.80, deff=1.0) -> int:
    """McNemar bicaudal: n = (z_a*sqrt(psi) + z_b*sqrt(psi - delta^2))^2 / delta^2, vezes o efeito de desenho (dependência por blocos).
    psi = proporção de itens discordantes entre as duas variantes (PREMISSA); delta = diferença absoluta de acerto a detectar."""
    if not 0 < delta < 1 or psi <= delta ** 2:
        raise ValueError("delta/psi inconsistentes")
    z = NormalDist().inv_cdf
    za, zb = z(1 - alpha / 2), z(poder)
    return math.ceil((za * math.sqrt(psi) + zb * math.sqrt(psi - delta ** 2)) ** 2 / delta ** 2 * deff)


def deff_blocos(tam_bloco=10, icc=0.10) -> float:
    return 1 + (tam_bloco - 1) * icc


def tabela_amostra() -> dict:
    d = deff_blocos()
    out = {"deff": round(d, 2), "premissas": "ICC=0,10 e blocos de 10 itens (PREMISSA, não medida); psi = discordância entre variantes (PREMISSA); poder 80%; delta absoluto",
           "alpha_primario_holm_4": 0.05 / 4, "alpha_por_agente_24_testes": 0.05 / 24, "linhas": []}
    for delta in (0.05, 0.10, 0.15):
        for psi in (0.10, 0.20, 0.30):
            if psi > delta ** 2:
                out["linhas"].append({"delta": delta, "psi": psi, "n_pooled_4_primarias": tamanho_amostra_pareado(delta, psi, 0.05 / 4, deff=d),
                                      "n_por_agente_se_confirmar_cada_agente": tamanho_amostra_pareado(delta, psi, 0.05 / 24, deff=d), "n_sem_correcao_nem_deff": tamanho_amostra_pareado(delta, psi, 0.05)})
    return out


# ---------------- plano e orçamento ----------------
CONFIG = {"agentes": list(EX.FAMILIAS), "n_treino": 40, "n_validacao": 30, "n_final_por_agente": 72, "licoes_por_agente": 3, "tokens_memoria_max": 400, "max_tokens_saida": 700,
          "delta_alvo": 0.10, "psi_assumido": 0.20, "poder": 0.80, "modelo": "claude-haiku-5-5", "metrica_primaria": "acerto por item, pareado, partição final",
          "n_final_total": 432, "justificativa_n": "n_pooled=419 para delta=0,10, psi=0,20, alpha=0,0125, poder 80%, DEFF=1,9 (ver tabela_amostra); 72 x 6 = 432",
          "blocos": "agente|tag (cluster bootstrap)", "holdout_prospectivo": "NÃO USADO", "chamadas_pagas_nesta_fase": 0}


def chamadas(cfg=CONFIG) -> dict:
    n_ag = len(cfg["agentes"])
    por_ag = {"treino_A": cfg["n_treino"], "teste_A": cfg["n_final_por_agente"], "teste_B": cfg["n_final_por_agente"], "teste_C": cfg["n_final_por_agente"],
              "teste_D": cfg["n_final_por_agente"], "teste_E": cfg["n_final_por_agente"], "reflexao_geracao": cfg["licoes_por_agente"],
              "validacao_E_com_e_sem_licao": cfg["licoes_por_agente"] * cfg["n_validacao"] * 2}
    return {"por_agente": por_ag, "total_por_agente": sum(por_ag.values()), "total": sum(por_ag.values()) * n_ag}


def custo_chamada(entrada, saida, preco=PRECO_HAIKU) -> float:
    return (entrada * preco[0] + saida * preco[1]) / 1e6


def orcamento(cfg=CONFIG, producao_dia_usd=0.09, producao_mes_usd=2.70, consumo_mes_ate_agora_usd=0.60) -> dict:
    """ESTIMADO. Médios: tokens medidos no livro real (540 entrada / 204 saída); chamadas com memória somam +400 de entrada; reflexão: 1.200 entrada / 300 saída.
    Pior caso: saída no teto de 700 em toda chamada e 20% de repetição. Produção: US$ 0,05-0,15/dia (docs/fase-24t/CUSTO_REAL.md; PREMISSA para hoje)."""
    n = len(cfg["agentes"])
    c = chamadas(cfg)["por_agente"]
    e0, s0, mem, mx = MEDIDO["entrada_media"], MEDIDO["saida_media"], cfg["tokens_memoria_max"], cfg["max_tokens_saida"]
    def custo(e, s):
        return custo_chamada(e, s)
    simples = c["treino_A"] + c["teste_A"] + c["validacao_E_com_e_sem_licao"] // 2             # sem memória
    com_mem = c["teste_B"] + c["teste_C"] + c["teste_D"] + c["teste_E"] + c["validacao_E_com_e_sem_licao"] // 2
    esperado = n * (simples * custo(e0, s0) + com_mem * custo(e0 + mem, s0) + c["reflexao_geracao"] * custo(1200, 300))
    pior = 1.2 * n * (simples * custo(e0 * 2, mx) + com_mem * custo(e0 * 2 + mem, mx) + c["reflexao_geracao"] * custo(2400, mx))
    parcela = TETO_DIA - producao_dia_usd - MARGEM_DIA
    folga_mes = TETO_MES - producao_mes_usd - consumo_mes_ate_agora_usd * 0
    res = {"rotulo": "ESTIMADO (tokens medidos no livro real; produção e margem são premissas)", "chamadas_total": chamadas(cfg)["total"], "custo_esperado_usd": round(esperado, 4), "custo_pior_caso_usd": round(pior, 4),
           "parcela_diaria_usd": round(parcela, 3), "dias_esperado": math.ceil(esperado / parcela), "dias_pior_caso": math.ceil(pior / parcela),
           "folga_mensal_usd": round(folga_mes, 3), "cabe_no_mes_esperado": esperado <= folga_mes, "cabe_no_mes_pior_caso": pior <= folga_mes,
           "meses_pior_caso_se_nao_couber": None if pior <= folga_mes else math.ceil(pior / max(folga_mes, 0.01))}
    # avaliar SÓ os 6 agentes de IA uma vez, nos itens finais com variante A (reavaliação de linha de base)
    base = n * c["teste_A"]
    res["avaliar_6_agentes_uma_vez"] = {"chamadas": base, "custo_esperado_usd": round(base * custo(e0, s0), 4), "custo_pior_caso_usd": round(base * custo(e0 * 2, mx) * 1.2, 4),
                                        "referencia_medida": "bateria real 24-T: 1.240 chamadas cobradas = US$ 0,1934 (uso devolvido pela API)"}
    return res


def custo_mensal_de_manutencao(n_regressao=60, licoes_novas=4, n_validacao=30, producao_mes_usd=2.70, agentes=6) -> dict:
    """Manter o aprendizado: bateria mensal de regressão (com memória) + novas lições (1 geração + validação pareada 2 x n). ESTIMADO."""
    e0, s0, mem = MEDIDO["entrada_media"], MEDIDO["saida_media"], CONFIG["tokens_memoria_max"]
    por_ag = n_regressao * custo_chamada(e0 + mem, s0) + licoes_novas * (custo_chamada(1200, 300) + n_validacao * (custo_chamada(e0, s0) + custo_chamada(e0 + mem, s0)))
    pior = 1.2 * agentes * (n_regressao * custo_chamada(2 * e0 + mem, 700) + licoes_novas * (custo_chamada(2400, 700) + n_validacao * (custo_chamada(2 * e0, 700) + custo_chamada(2 * e0 + mem, 700))))
    tot = agentes * por_ag
    return {"rotulo": "ESTIMADO", "premissas": {"n_regressao_por_agente": n_regressao, "licoes_novas_por_agente_mes": licoes_novas, "n_validacao": n_validacao},
            "custo_mensal_esperado_usd": round(tot, 4), "custo_mensal_pior_caso_usd": round(pior, 4), "folga_mensal_apos_producao_usd": round(TETO_MES - producao_mes_usd, 3),
            "cabe_esperado": tot <= TETO_MES - producao_mes_usd, "cabe_pior_caso": pior <= TETO_MES - producao_mes_usd}


# ---------------- pré-registro com hash ----------------
def protocolo(raiz=RAIZ) -> dict:
    ex = EX.gerar_todos(max(CONFIG["n_final_por_agente"], CONFIG["n_treino"], CONFIG["n_validacao"]))
    part = {"treino": CONFIG["n_treino"], "validacao": CONFIG["n_validacao"], "final": CONFIG["n_final_por_agente"]}
    itens = {f"{a}|{p}": [e.hash_enunciado for e in ex[(a, p)][:part[p]]] for (a, p) in ex}
    EX.verificar_particoes({k: [e for e in v[:part[k[1]]]] for k, v in ex.items()})
    return {"nome": "M9 A-F (separado do piloto A/E congelado)", "config": CONFIG, "variantes": VARIANTES, "comparacoes_primarias": [list(x) for x in PRIMARIAS], "correcao": "Holm sobre 4",
            "criterio_de_melhoria": "diferença pareada >= 0,05 E p de Holm < 0,05 na partição final; senão NÃO demonstrado",
            "metricas": ["acerto", "reincidência (erro em tags com erro no treino)", "calibração (Brier)", "contestação (CHALLENGER)", "generalização (controle fora da família)", "alucinação (controle sem dado)", "custo por resposta correta", "novos erros (A certo, variante errado)"],
            "itens_sha256": hashlib.sha256(json.dumps(itens, sort_keys=True).encode()).hexdigest(),
            "arquivos_sha256": {f: hashlib.sha256((Path(raiz) / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in ARQUIVOS_CONGELADOS},
            "tabela_amostra": tabela_amostra(), "orcamento": orcamento(), "manutencao_mensal": custo_mensal_de_manutencao(),
            "holdout_e_dados_prospectivos": "NÃO USADOS", "chamadas_pagas": 0}


def verificar_congelamento(caminho_protocolo, raiz=RAIZ) -> None:
    """Recusa executar se itens, configuração ou código mudaram depois do pré-registro."""
    salvo = json.loads(Path(caminho_protocolo).read_text(encoding="utf-8"))
    atual = protocolo(raiz)
    for k in ("itens_sha256", "arquivos_sha256", "config", "comparacoes_primarias", "criterio_de_melhoria"):
        if salvo[k] != json.loads(json.dumps(atual[k])):
            raise PermissionError(f"protocolo congelado alterado: {k}")


def executar_real(*a, **k):
    raise PermissionError("execução paga NÃO autorizada nesta fase: exige autorização do fundador, com custo informado antes (teto US$ 0,50/dia e US$ 5/mês)")


# ---------------- execução SIMULADA ----------------
def tag(e: EX.Exercicio) -> str:
    d = e.dados
    return {"MAGNUS": lambda: "r2neg" if d["r2"] < 0 else "r2pos", "CHALLENGER": lambda: str(e.gabarito).split(":")[0] + (str(e.gabarito).split(":")[1] if ":" in str(e.gabarito) else ""),
            "ORACLE": lambda: "grande" if d["a"] * d["b"] > 400000 else "pequeno", "SUPERVISOR": lambda: str(e.gabarito), "PULSE": lambda: f"n{len(e.gabarito)}",
            "STRATEGIST": lambda: f"m{d['m']}"}[e.agente]()


@dataclass
class ProvedorSimulado:
    """Provedor FALSO e determinístico. `base` = P(acerto) de A por agente; `efeito[var]` = acréscimo plantado; `dano_fora[var]` = perda em itens fora da família."""
    base: dict
    efeito: dict
    dano_fora: dict
    semente: int = 7

    def _u(self, *chave):
        return int(hashlib.sha256(("|".join(map(str, (self.semente, *chave)))).encode()).hexdigest()[:12], 16) / 16 ** 12

    def responder(self, agente, variante, ex, fora=False):
        p = self.base[agente] + (self.efeito.get(variante, 0) if not fora else -self.dano_fora.get(variante, 0))
        u_item = self._u("item", agente, ex.id)                      # parte do acerto compartilhada entre variantes (itens difíceis são difíceis para todos)
        u_var = self._u("var", agente, variante, ex.id)
        u = 0.7 * u_item + 0.3 * u_var if variante not in ("F",) else u_item
        ok = u < max(0.0, min(1.0, p)) if variante != "F" else True
        conf = round(0.9 if variante != "A" else 0.92, 2)
        return {"correta": ok, "confianca": conf, "entrada": MEDIDO["entrada_media"] + (400 if variante in "BCDE" else 0), "saida": MEDIDO["saida_media"]}


def executar_simulado(prov: ProvedorSimulado, agentes=None, n=72) -> dict:
    agentes = agentes or list(EX.FAMILIAS)
    linhas = []
    for ag in agentes:
        finais = EX.gerar(ag, "final", n)
        for e in finais:
            for v in VARIANTES:
                r = prov.responder(ag, v, e)
                linhas.append({"agente": ag, "item": e.id, "tag": tag(e), "variante": v, **r})
    return {"rotulo": ROTULO_SIM, "linhas": linhas}


def _pareado(linhas, v1, v2):
    d = {}
    for r in linhas:
        d.setdefault((r["agente"], r["item"]), {})[r["variante"]] = r
    pares = [(x[v1], x[v2], f"{x[v1]['agente']}|{x[v1]['tag']}") for x in d.values() if v1 in x and v2 in x]
    return pares


def analisar(res: dict, reps=1500, semente=11) -> dict:
    L = res["linhas"]
    brutos, det = {}, {}
    rng = random.Random(semente)
    for v1, v2 in PRIMARIAS:
        pares = _pareado(L, v1, v2)
        a, b = [bool(p[1]["correta"]) for p in pares], [bool(p[0]["correta"]) for p in pares]       # a = referência (v2), b = variante (v1)
        dif = (sum(b) - sum(a)) / len(a)
        blocos = {}
        for (x, y, k) in pares:
            blocos.setdefault(k, []).append(int(x["correta"]) - int(y["correta"]))
        ks = list(blocos)
        bs = []
        for _ in range(reps):
            amostra = [rng.choice(ks) for _ in ks]
            tot = sum(sum(blocos[k]) for k in amostra)
            bs.append(tot / sum(len(blocos[k]) for k in amostra))
        bs.sort()
        p_exato = mcnemar_exato(a, b)
        p_boot = min(1.0, 2 * sum(1 for x in bs if x <= 0) / reps) if dif > 0 else 1.0                 # bicaudal aproximado, cluster bootstrap por bloco
        brutos[f"{v1}-{v2}"] = max(p_exato, p_boot)                                                     # o mais conservador dos dois
        det[f"{v1}-{v2}"] = {"n": len(a), "dif": round(dif, 4), "ic95_cluster": (round(bs[int(0.025 * reps)], 4), round(bs[int(0.975 * reps)], 4)), "p_mcnemar_exato": round(p_exato, 4), "p_cluster_bootstrap": round(p_boot, 4),
                             "ganha": sum(1 for x, y in zip(a, b) if y and not x), "novos_erros": sum(1 for x, y in zip(a, b) if x and not y)}
    aj = holm(brutos)
    for k in det:
        det[k]["p_holm"] = round(aj[k], 4)
        det[k]["veredito"] = "DEMONSTRADA" if det[k]["dif"] >= 0.05 and aj[k] < 0.05 else "NAO_DEMONSTRADA"
    # métricas por variante
    met = {}
    for v in VARIANTES:
        rs = [r for r in L if r["variante"] == v]
        k = sum(r["correta"] for r in rs)
        usd = sum(custo_chamada(r["entrada"], r["saida"]) for r in rs) if v != "F" else 0.0
        met[v] = {"n": len(rs), "acerto": round(k / len(rs), 4), "brier": round(sum((r["confianca"] - r["correta"]) ** 2 for r in rs) / len(rs), 4) if v != "F" else None,
                  "custo_usd": round(usd, 4), "custo_por_resposta_correta_usd": round(usd / k, 6) if k else None}
    return {"rotulo": ROTULO_SIM, "comparacoes": det, "metricas_por_variante": met}
