"""Comparação COM x SEM acesso a lições anteriores: pipeline de métricas (homologação, missão 4).

Este módulo só MEDE. Ele não chama IA, não lê o holdout (semente "24t-HOLDOUT") e não altera o experimento A-F congelado
(`research/fase24/experimento_ae/`). Recebe respostas já corrigidas (certo/errado + confiança) de dois braços pareados:

* `sem_memoria` (braço A) e `com_memoria` (braço B), sobre os MESMOS itens;
* cada resposta traz a categoria, o molde (grupo de dependência), a situação (recorrente, generalização, inédita) e as lições usadas.

REGRA CENTRAL: com dados de origem `simulacao_pipeline` o veredito é SEMPRE "aprendizado NÃO demonstrado". Agentes falsos
servem apenas para provar que as métricas detectam memória que ajuda, que não ajuda e que prejudica. Só `real_pago`
(experimento pago, autorizado pelo fundador, com custo informado antes) pode sustentar a palavra "demonstrado".

Segurança: lição é DADO (texto curto de método), nunca código. `licao_e_dado_puro` recusa texto com aparência de código,
comando, caminho ou endereço; a memória não tem rota de escrita em arquivos do produto (ver testes).
"""
from __future__ import annotations

import hashlib
import random
import re
from collections import defaultdict
from dataclasses import dataclass
from math import comb

ORIGEM_SIMULACAO = "simulacao_pipeline"
ORIGEM_REAL = "real_pago"
ROTULO_SIMULACAO = "SIMULAÇÃO DO PIPELINE com agentes falsos determinísticos: NÃO é resultado de aprendizado real"
VEREDITO_NAO_DEMONSTRADO = "aprendizado NÃO demonstrado"

BRACOS = ("sem_memoria", "com_memoria")
SITUACOES = ("recorrente", "generalizacao", "inedita")
MIN_ITENS = 20                  # mínimo por agente e categoria (mesmo valor do protocolo A-F congelado)
LIMIAR_CONFIANCA = 0.8          # "confiança alta"
MIN_PREJUIZO_LICAO = 2          # uma lição só é "falsa" com pelo menos 2 itens estragados e mais estragados que corrigidos
MELHORIA_MINIMA = 0.05          # diferença mínima do protocolo A-F
TOLERANCIA_CONFIANCA = 0.05     # variação da fração de erros confiantes abaixo disso é ruído, não "excesso de confiança"


@dataclass(frozen=True)
class Resposta:
    agente: str
    item: str
    categoria: str
    molde: str
    situacao: str                       # recorrente | generalizacao | inedita
    braco: str                          # sem_memoria | com_memoria
    correto: bool
    confianca: float | None = None      # 0..1; None = o agente não informou
    licoes: tuple = ()                  # ids das lições entregues ao agente neste item

    def __post_init__(self):
        if self.braco not in BRACOS:
            raise ValueError(f"braço inválido: {self.braco}")
        if self.situacao not in SITUACOES:
            raise ValueError(f"situação inválida: {self.situacao}")
        if self.confianca is not None and not 0.0 <= self.confianca <= 1.0:
            raise ValueError("confiança fora de 0..1")
        if self.braco == "sem_memoria" and self.licoes:
            raise ValueError("braço sem memória não pode receber lições")


# ----------------------------------------------------------------------------------------------- estatística
def mcnemar_exato(corrigidos: int, estragados: int) -> float:
    """p bilateral exato (binomial 0,5) sobre os itens discordantes."""
    n = corrigidos + estragados
    if n == 0:
        return 1.0
    k = min(corrigidos, estragados)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def p_troca_de_sinais(difs_por_grupo: list[float], amostras: int = 20000) -> float:
    """Teste de troca de sinais por GRUPO (molde); mesma ideia do protocolo A-F, reimplementada aqui (o original é congelado)."""
    d = [x for x in difs_por_grupo if abs(x) > 1e-12]
    if not d:
        return 1.0
    obs = abs(sum(d))
    if len(d) <= 16:
        total = 2 ** len(d)
        return sum(abs(sum(x if m >> i & 1 else -x for i, x in enumerate(d))) >= obs - 1e-9 for m in range(total)) / total
    r = random.Random(1)
    return (1 + sum(abs(sum(x if r.random() < .5 else -x for x in d)) >= obs - 1e-9 for _ in range(amostras))) / (amostras + 1)


def holm(ps: dict) -> dict:
    teto, out = 0.0, {}
    for i, (k, p) in enumerate(sorted(ps.items(), key=lambda x: x[1])):
        teto = max(teto, min(1.0, p * (len(ps) - i)))
        out[k] = round(teto, 4)
    return out


# ----------------------------------------------------------------------------------------------- pareamento
def parear(respostas: list[Resposta]) -> list[tuple[Resposta, Resposta]]:
    """Só entram itens com os DOIS braços; duplicata ou item órfão é erro (nada é descartado em silêncio)."""
    por: dict = defaultdict(dict)
    for r in respostas:
        if r.braco in por[(r.agente, r.item)]:
            raise ValueError(f"resposta duplicada: {r.agente}/{r.item}/{r.braco}")
        por[(r.agente, r.item)][r.braco] = r
    orfaos = [k for k, v in por.items() if len(v) != 2]
    if orfaos:
        raise ValueError(f"itens sem os dois braços: {sorted(orfaos)[:5]} (total {len(orfaos)})")
    pares = []
    for k in sorted(por):
        a, b = por[k]["sem_memoria"], por[k]["com_memoria"]
        if (a.categoria, a.molde, a.situacao) != (b.categoria, b.molde, b.situacao):
            raise ValueError(f"metadados diferentes entre os braços: {k}")
        pares.append((a, b))
    return pares


def _acerto(vals: list[bool]):
    return sum(vals) / len(vals) if vals else None


def _delta(pares, filtro, minimo=MIN_ITENS) -> dict:
    sel = [(a, b) for a, b in pares if filtro(a)]
    n = len(sel)
    base = {"itens": n}
    if n < minimo:
        return {**base, "acerto_sem": None, "acerto_com": None, "delta": None, "motivo": f"n={n} < {minimo}: sem dados suficientes"}
    sem, com = _acerto([a.correto for a, _ in sel]), _acerto([b.correto for _, b in sel])
    return {**base, "acerto_sem": round(sem, 4), "acerto_com": round(com, 4), "delta": round(com - sem, 4), "motivo": None}


def _confianca(pares) -> dict:
    out = {}
    for braco, idx in (("sem_memoria", 0), ("com_memoria", 1)):
        rs = [p[idx] for p in pares if p[idx].confianca is not None]
        if not rs:
            out[braco] = {"itens_com_confianca": 0, "erros": None, "erros_com_confianca_alta": None, "taxa_erro_confiante": None,
                          "fracao_erros_confiantes": None, "lacuna_confianca_acerto": None}
            continue
        altos = sum(1 for r in rs if not r.correto and r.confianca >= LIMIAR_CONFIANCA)
        erros = sum(1 for r in rs if not r.correto)
        out[braco] = {"itens_com_confianca": len(rs), "erros": erros, "erros_com_confianca_alta": altos, "taxa_erro_confiante": round(altos / len(rs), 4),
                      "fracao_erros_confiantes": None if erros == 0 else round(altos / erros, 4),
                      "lacuna_confianca_acerto": round(sum(r.confianca for r in rs) / len(rs) - sum(r.correto for r in rs) / len(rs), 4)}
    a, b = out["sem_memoria"]["taxa_erro_confiante"], out["com_memoria"]["taxa_erro_confiante"]
    out["delta_taxa_erro_confiante"] = None if a is None or b is None else round(b - a, 4)
    fa, fb = out["sem_memoria"]["fracao_erros_confiantes"], out["com_memoria"]["fracao_erros_confiantes"]
    out["delta_fracao_erros_confiantes"] = None if fa is None or fb is None else round(fb - fa, 4)
    # Regra: excesso de confiança AUMENTOU se, entre os erros, subiu em >= 0,05 a fração dos que vieram com confiança alta
    # (a taxa absoluta pode cair só porque há menos erros; a fração mostra se os erros que sobraram vêm mais seguros).
    out["excesso_de_confianca_aumentou"] = None if out["delta_fracao_erros_confiantes"] is None else out["delta_fracao_erros_confiantes"] >= TOLERANCIA_CONFIANCA
    return out


def _licoes(pares) -> dict:
    uso: dict = defaultdict(lambda: {"usos": 0, "corrigiu": 0, "estragou": 0, "agentes": set()})
    for a, b in pares:
        for lid in b.licoes:
            u = uso[lid]
            u["usos"] += 1
            u["agentes"].add(b.agente)
            u["corrigiu"] += int((not a.correto) and b.correto)
            u["estragou"] += int(a.correto and not b.correto)
    out = {}
    for lid, u in sorted(uso.items()):
        falsa = u["estragou"] >= MIN_PREJUIZO_LICAO and u["estragou"] > u["corrigiu"]
        sem_efeito = u["usos"] >= MIN_ITENS and u["corrigiu"] == 0 and u["estragou"] == 0
        out[lid] = {"usos": u["usos"], "corrigiu": u["corrigiu"], "estragou": u["estragou"], "agentes": sorted(u["agentes"]),
                    "falsa": falsa, "sem_efeito": sem_efeito}
    return out


def criterio_promocao(pares, minimo: int = MIN_ITENS) -> dict:
    """Mesma regra congelada do A-F: por agente e categoria, >= 20 itens, mais acertos com a memória e NENHUM item certo->errado."""
    por: dict = defaultdict(lambda: [0, 0, 0, 0])
    for a, b in pares:
        c = por[(a.agente, a.categoria)]
        c[0] += 1
        c[1] += int(a.correto)
        c[2] += int(b.correto)
        c[3] += int(a.correto and not b.correto)
    return {f"{ag}|{cat}": {"itens": n, "acertos_sem": x, "acertos_com": y, "regressoes": reg,
                            "aprovada": n >= minimo and y > x and reg == 0}
            for (ag, cat), (n, x, y, reg) in sorted(por.items())}


def _bloco(pares, categorias_com_erro_previo: dict | None) -> dict:
    n = len(pares)
    corrigidos = sum(1 for a, b in pares if (not a.correto) and b.correto)
    estragados = sum(1 for a, b in pares if a.correto and not b.correto)
    por_molde: dict = defaultdict(list)
    for a, b in pares:
        por_molde[a.molde].append(int(b.correto) - int(a.correto))
    difs = [sum(v) / len(v) for v in por_molde.values()]
    sem, com = (_acerto([a.correto for a, _ in pares]), _acerto([b.correto for _, b in pares])) if n else (None, None)

    # reincidência: itens em categorias onde o agente JÁ errou antes (registro prévio informado por quem chama)
    previo = categorias_com_erro_previo or {}
    rec = [(a, b) for a, b in pares if a.categoria in previo.get(a.agente, ())]
    erros_sem = sum(1 for a, _ in rec if not a.correto)
    erros_com = sum(1 for _, b in rec if not b.correto)
    if not previo:
        reinc = {"itens": 0, "motivo": "sem registro prévio de erros por categoria: reincidência NÃO medida"}
    elif len(rec) < MIN_ITENS:
        reinc = {"itens": len(rec), "motivo": f"n={len(rec)} < {MIN_ITENS}: sem dados suficientes"}
    else:
        reinc = {"itens": len(rec), "erros_sem": erros_sem, "erros_com": erros_com,
                 "taxa_sem": round(erros_sem / len(rec), 4), "taxa_com": round(erros_com / len(rec), 4),
                 "reducao_relativa": None if erros_sem == 0 else round((erros_sem - erros_com) / erros_sem, 4),
                 "motivo": None if erros_sem else "sem erro no braço sem memória: redução indefinida"}

    return {
        "itens_pareados": n,
        "acerto_sem": None if sem is None else round(sem, 4),
        "acerto_com": None if com is None else round(com, 4),
        "delta_acerto": None if sem is None else round(com - sem, 4),
        "corrigidos": corrigidos,
        "regressoes": estragados,
        "beneficio_liquido_itens": corrigidos - estragados,
        "beneficio_liquido_por_item": None if n == 0 else round((corrigidos - estragados) / n, 4),
        "p_mcnemar_descritivo": round(mcnemar_exato(corrigidos, estragados), 4),
        "p_troca_de_sinais_por_molde": round(p_troca_de_sinais(difs), 4),
        "moldes": len(por_molde),
        "reincidencia_de_erros": reinc,
        "evolucao_em_situacoes_ineditas": _delta(pares, lambda a: a.situacao == "inedita"),
        "generalizacao": _delta(pares, lambda a: a.situacao == "generalizacao"),
        "recorrentes": _delta(pares, lambda a: a.situacao == "recorrente"),
        "excesso_de_confianca": _confianca(pares),
    }


def metricas(respostas: list[Resposta], origem: str, categorias_com_erro_previo: dict | None = None) -> dict:
    """Todas as métricas pedidas, por agente e no agregado. `origem` decide o que o veredito pode dizer."""
    if origem not in (ORIGEM_SIMULACAO, ORIGEM_REAL):
        raise ValueError(f"origem inválida: {origem}")
    pares = parear(respostas)
    por_ag: dict = defaultdict(list)
    for a, b in pares:
        por_ag[a.agente].append((a, b))
    out = {
        "origem": origem,
        "rotulo": ROTULO_SIMULACAO if origem == ORIGEM_SIMULACAO else "dados reais do experimento pago",
        "agregado": _bloco(pares, categorias_com_erro_previo),
        "por_agente": {ag: _bloco(ps, categorias_com_erro_previo) for ag, ps in sorted(por_ag.items())},
        "licoes": _licoes(pares),
        "regressoes_detalhe": [{"agente": a.agente, "item": a.item, "categoria": a.categoria, "licoes": list(b.licoes)}
                                for a, b in pares if a.correto and not b.correto],
        "promocao_por_agente_e_categoria": criterio_promocao(pares),
    }
    out["falsas_licoes"] = sorted(k for k, v in out["licoes"].items() if v["falsa"])
    out["veredito"] = veredito(out)
    return out


def veredito(m: dict) -> dict:
    """Simulação NUNCA demonstra aprendizado. Real: exige diferença >= 0,05 e p (troca de sinais por molde) < 0,05 sem Holm
    aqui (o Holm sobre as comparações primárias é feito por quem agrega; use `holm`)."""
    ag = m["agregado"]
    if m["origem"] != ORIGEM_REAL:
        return {"aprendizado": VEREDITO_NAO_DEMONSTRADO, "motivo": "dados simulados: o pipeline foi validado, o aprendizado não foi medido",
                "efeito_da_memoria_nos_dados": _direcao(ag)}
    d, p = ag["delta_acerto"], ag["p_troca_de_sinais_por_molde"]
    if d is not None and d >= MELHORIA_MINIMA and p < 0.05:
        return {"aprendizado": "melhoria observada (confirmar com Holm sobre as comparações primárias)", "motivo": f"delta={d}, p={p}",
                "efeito_da_memoria_nos_dados": _direcao(ag)}
    return {"aprendizado": VEREDITO_NAO_DEMONSTRADO, "motivo": f"delta={d}, p={p}: critério (>= {MELHORIA_MINIMA} e p < 0,05) não atingido",
            "efeito_da_memoria_nos_dados": _direcao(ag)}


def _direcao(b: dict) -> str:
    n, c, r = b["itens_pareados"], b["corrigidos"], b["regressoes"]
    if n == 0:
        return "sem dados"
    if r > c:
        return "prejudica"
    if c > r:
        return "ajuda"
    return "neutra"


# ----------------------------------------------------------------------------------------------- lição é dado, não código
_PADROES_CODIGO = (
    (re.compile(r"`"), "crase (bloco de código)"),
    (re.compile(r"(?i)\b(import|from)\s+[\w.]+\s+import\b|\bimport\s+\w+"), "import"),
    (re.compile(r"(?i)\b(exec|eval|compile|__import__|subprocess|os\.system|popen|importlib|setattr|open)\s*\("), "chamada executável"),
    (re.compile(r"(?i)\b(rm|del|chmod|curl|wget|sudo|git|pip|docker|powershell|bash)\s+[-\w./]"), "comando de shell"),
    (re.compile(r"(?i)[\w./\\-]+\.(py|sh|bat|ps1|yaml|yml|json|env|sql)\b"), "nome de arquivo"),
    (re.compile(r"(?i)\b[a-z]:\\|(^|\s)/(etc|usr|bin|var|src|home)/|\bsrc/palacio\b"), "caminho de arquivo"),
    (re.compile(r"(?i)https?://|\bwww\."), "endereço de rede"),
    (re.compile(r"__\w+__|\bdef\s+\w+\s*\(|\bclass\s+\w+\s*[:(]|\blambda\b"), "sintaxe de programa"),
    (re.compile(r"[;{}]|&&|\|\||\$\("), "sintaxe de comando"),
    (re.compile(r"(?i)(sk-ant-|api[_-]?key|token|senha|password)"), "credencial"),
)


def licao_e_dado_puro(texto: str) -> tuple[bool, str | None]:
    """Guarda ADITIVA contra lição com aparência de código (o filtro `memoria_controlada.filtrar` olha número e resposta pronta,
    mas deixa passar, por exemplo, 'import os' sem dígitos). Devolve (aceita, motivo)."""
    t = str(texto or "")
    if not t.strip():
        return False, "vazia"
    if len(t) > 300:
        return False, "longa demais"
    for rx, motivo in _PADROES_CODIGO:
        if rx.search(t):
            return False, motivo
    return True, None


# ----------------------------------------------------------------------------------------------- agentes FALSOS (simulação)
def _u(*partes) -> float:
    """Número pseudoaleatório determinístico em [0,1) a partir do texto (sem estado, sem semente global)."""
    h = hashlib.sha256("|".join(map(str, partes)).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2 ** 64


POLITICAS = ("ajuda", "neutra", "prejudica", "ajuda_mas_confiante")


def cenario_simulado(politica: str, agentes=("AGENTE_FALSO_1", "AGENTE_FALSO_2"), categorias=("calculo", "contestacao"),
                     itens_por_categoria: int = 60, moldes_por_categoria: int = 6, licao_id: str = "LICAO_FALSA") -> tuple[list[Resposta], dict]:
    """Gera respostas de agentes falsos. Cada política tem efeito conhecido, para provar que as métricas o recuperam:

    * ajuda: com a lição, 60% dos erros da categoria-alvo passam a acertos; nenhum acerto se perde.
    * neutra: a lição não muda nada.
    * prejudica: a lição (errada) derruba 40% dos acertos da categoria-alvo e não corrige nada, com confiança alta.
    * ajuda_mas_confiante: corrige como 'ajuda', mas os erros que restam com a lição vêm com confiança 0,95.
    Devolve (respostas, categorias_com_erro_previo). A categoria-alvo é a primeira; as demais não recebem lição."""
    if politica not in POLITICAS:
        raise ValueError(politica)
    alvo = categorias[0]
    resp: list[Resposta] = []
    for ag in agentes:
        for cat in categorias:
            for i in range(itens_por_categoria):
                item = f"{ag}:{cat}:{i}"
                molde = f"{cat}:m{i % moldes_por_categoria}"
                situacao = ("recorrente", "generalizacao", "inedita")[i % 3]
                certo_a = _u("a", item) < 0.55                        # sem memória: ~55% de acerto
                conf_a = round(0.5 + 0.45 * _u("ca", item), 3)
                recebe = cat == alvo
                certo_b, conf_b = certo_a, conf_a
                if recebe and politica in ("ajuda", "ajuda_mas_confiante") and not certo_a and _u("b", item) < 0.6:
                    certo_b, conf_b = True, 0.7
                if recebe and politica == "prejudica" and certo_a and _u("b", item) < 0.4:
                    certo_b, conf_b = False, 0.95
                if politica == "ajuda_mas_confiante" and recebe and not certo_b:
                    conf_b = 0.95
                lic = (licao_id,) if recebe else ()
                resp.append(Resposta(ag, item, cat, molde, situacao, "sem_memoria", certo_a, conf_a))
                resp.append(Resposta(ag, item, cat, molde, situacao, "com_memoria", certo_b, conf_b, lic))
    previo = {ag: {alvo} for ag in agentes}
    return resp, previo
