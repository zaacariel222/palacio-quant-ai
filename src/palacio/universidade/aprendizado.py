"""Aprendizado supervisionado com validação independente (6 níveis), determinístico e sem rede.

ALUNO = o código determinístico REAL de cada agente de código (palacio.orchestrator.analysts); agentes de IA NÃO são executados
(avaliação 'NÃO VERIFICADO – exige chamada paga'; só se descreve a bateria pronta).
Itens: séries sintéticas geradas por semente (nenhum gabarito fixo). Rótulo = BUY se o retorno nas 12 velas seguintes > 0,30% (custo ida e
volta), senão WAIT. Pontuação por item: BUY certo +1, BUY errado -1, WAIT/abstenção em item WAIT +1, WAIT/abstenção em item BUY 0.
Referência sem IA = NÃO OPERAR (sempre WAIT). LIÇÃO (família fixa, 1 parâmetro): abster-se quando |retorno das últimas 30 velas| < tau;
tau escolhido SÓ no treino (grade pré-declarada; empate -> menor tau). Lição só é 'validada' se melhora a validação independente em pelo
menos MIN_GANHO_VALIDACAO sem piorar o controle (itens limpos). Nível 6: semente fornecida por avaliador externo, nunca gerável aqui."""
import hashlib
import random
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from palacio.data.binance import Candle
from palacio.orchestrator import analysts as A
from palacio.schemas import Action

NIVEIS = ("Fundamentos", "Interpretação de mercado", "Cenários contraditórios", "Crises e eventos extremos",
          "Decisões sob incerteza", "Avaliação independente fora da amostra")
BASE_SEMENTE = {"treino": 10_000, "validacao": 20_000, "controle": 30_000}      # pré-declarado; semente = base + nivel*1000 + i
N_VELAS, N_FUTURO, LIMIAR_BUY = 120, 12, 0.003
GRADE_TAU = (0.0, 0.01, 0.02, 0.03, 0.05, 0.08)
MIN_GANHO_VALIDACAO = 0.05
ALUNOS_CODIGO = ("TREND", "VOLUME", "LEVELS", "VISION", "EINSTEIN")
AGENTES_IA = ("ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
_AGORA = datetime(2026, 1, 1, tzinfo=timezone.utc)
_CFG = {1: (("alta", "baixa", "lateral"), 0.004, 0.004), 2: (("alta", "baixa", "lateral"), 0.010, 0.003),
        3: (("contraditorio",), 0.008, 0.004), 4: (("crise", "pico"), 0.006, 0.004), 5: (("alta", "baixa", "lateral"), 0.020, 0.001)}
_TODOS_REGIMES = ("alta", "baixa", "lateral", "contraditorio", "crise", "pico")


class VazamentoError(Exception):
    pass


@dataclass(frozen=True)
class Item:
    nivel: int
    particao: str            # treino | validacao | controle | independente
    semente: int
    regime: str
    velas: tuple             # (open, high, low, close, volume) x N_VELAS (só o passado)
    rotulo: str              # BUY | WAIT (calculado do futuro gerado, que NÃO fica no item)
    impressao: str


@dataclass(frozen=True)
class Licao:
    agente: str
    tau: float
    n_treino: int
    score_treino_antes: float
    score_treino_depois: float


def _serie(regime, rng, ruido, drift):
    n, nf = N_VELAS, N_FUTURO
    fut_sinal = 1
    if regime == "contraditorio":
        fut_sinal = 1 if rng.random() < 0.5 else -1

    def mu(t):
        if regime == "alta":
            return drift
        if regime == "baixa":
            return -drift
        if regime == "lateral":
            return 0.0
        if regime == "contraditorio":
            return drift if t < n - 10 else -drift if t < n else fut_sinal * drift
        if regime == "crise":
            return drift / 2 if t < n - 15 else -0.03 if t < n else -0.005
        return 0.0 if t < n - 5 else 0.03 if t < n else -0.01                      # pico
    p, velas = 100.0, []
    for t in range(n + nf):
        r = mu(t) + rng.gauss(0, ruido)
        o, c = p, p * (1 + r)
        hi, lo = max(o, c) * (1 + abs(rng.gauss(0, ruido * 0.3))), min(o, c) * (1 - abs(rng.gauss(0, ruido * 0.3)))
        v = max(10.0, 1000 * (1 + 0.3 * rng.gauss(0, 1)))
        if regime in ("crise", "pico") and n - 15 <= t < n:
            v *= 2
        if regime == "contraditorio":
            v *= max(0.3, 1 - t / (1.5 * n))
        velas.append((o, hi, lo, c, v))
        p = c
    return velas


def _item(nivel, particao, semente) -> Item:
    rng = random.Random(semente)
    if nivel == 6:
        regime, ruido, drift = _TODOS_REGIMES[rng.randrange(6)], rng.uniform(0.004, 0.02), rng.uniform(0.001, 0.004)
    else:
        regs, ruido, drift = _CFG[1 if particao == "controle" else nivel]
        regime = regs[semente % len(regs)]
    velas = _serie(regime, rng, ruido, drift)
    fut = velas[-1][3] / velas[N_VELAS - 1][3] - 1
    passado = tuple(velas[:N_VELAS])
    imp = hashlib.sha256(repr([[round(x, 6) for x in v] for v in passado]).encode()).hexdigest()[:20]
    return Item(nivel, particao, semente, regime, passado, "BUY" if fut > LIMIAR_BUY else "WAIT", imp)


def gerar_itens(nivel: int, particao: str, n: int, semente_base: int | None = None) -> list:
    if nivel == 6:
        if particao != "independente" or semente_base is None:
            raise ValueError("nível 6 só existe como 'independente' com semente fornecida por avaliador externo")
        return [_item(6, "independente", semente_base * 1000 + i) for i in range(n)]
    if particao not in BASE_SEMENTE or not 1 <= nivel <= 5 or n > 1000:
        raise ValueError("nível/partição inválidos")
    return [_item(nivel, particao, BASE_SEMENTE[particao] + nivel * 1000 + i) for i in range(n)]


def validar_sem_vazamento(treino, validacao) -> None:
    if any(i.particao != "treino" for i in treino) or any(i.particao == "treino" for i in validacao):
        raise VazamentoError("partição incorreta")
    if {i.semente for i in treino} & {i.semente for i in validacao}:
        raise VazamentoError("semente compartilhada entre treino e validação")
    if {i.impressao for i in treino} & {i.impressao for i in validacao}:
        raise VazamentoError("série idêntica em treino e validação")


# ---------- alunos (código real dos agentes) ----------
_MEMO: dict = {}


def _votos_item(item) -> dict:
    if item.impressao not in _MEMO:
        candles = [Candle(open_time=i * 3_600_000, open=v[0], high=v[1], low=v[2], close=v[3], volume=v[4]) for i, v in enumerate(item.velas)]
        ctx = A.Context(symbol="SIM", interval="1h", candles=candles, quotes={}, source="sintetico", now=_AGORA, portfolio=None, limits=None)
        out = {}
        tr = A.trend(ctx)
        out["TREND"] = 0 if tr.status != "ok" else 1 if tr.signal is Action.BUY else 2
        vo = A.volume(ctx)
        out["VOLUME"] = 2 if vo.status == "ok" and vo.objections else 0
        lv = A.levels(ctx)
        out["LEVELS"] = 0 if lv.status != "ok" else 1 if "rompimento" in lv.summary else 2 if "perda de suporte" in lv.summary else 0
        vi = A.vision(ctx)
        out["VISION"] = 0 if vi.status != "ok" else 1 if vi.summary.startswith("engolfo de alta") else 2 if vi.summary.startswith("engolfo de baixa") else 0
        ei = A.einstein(ctx)
        m = re.search(r"t=(-?[0-9.]+):", ei.summary) if ei.status == "ok" else None
        t = float(m.group(1)) if m else 0.0
        out["EINSTEIN"] = 1 if t > 1.96 else 2 if t < -1.96 else 0
        _MEMO[item.impressao] = out
    return _MEMO[item.impressao]


def _forca(item) -> float:
    return abs(item.velas[-1][3] / item.velas[-31][3] - 1)


def voto(agente, item, licao=None) -> int:
    if licao is not None and _forca(item) < licao.tau:
        return 0
    return _votos_item(item)[agente]


def pontuar(v: int, rotulo: str) -> int:
    if v == 1:
        return 1 if rotulo == "BUY" else -1
    return 1 if rotulo == "WAIT" else 0


def score(agente, itens, licao=None) -> float:
    return sum(pontuar(voto(agente, i, licao), i.rotulo) for i in itens) / len(itens)


def score_nao_operar(itens) -> float:
    return sum(pontuar(2, i.rotulo) for i in itens) / len(itens)


def propor_licao(agente, itens_treino) -> Licao:
    if agente not in ALUNOS_CODIGO:
        raise ValueError(f"{agente} não tem aluno de código")
    if not itens_treino or any(i.particao != "treino" for i in itens_treino):
        raise VazamentoError("a lição só pode ser gerada a partir de itens de treino")
    melhor = None
    for tau in GRADE_TAU:
        s = score(agente, itens_treino, Licao(agente, tau, 0, 0, 0))
        if melhor is None or s > melhor[0] + 1e-12:
            melhor = (s, tau)
    return Licao(agente, melhor[1], len(itens_treino), round(score(agente, itens_treino), 6), round(melhor[0], 6))


def decidir_licao(val_antes, val_depois, ctl_antes, ctl_depois) -> dict:
    ganho = val_depois - val_antes
    ctl = ctl_depois - ctl_antes
    ok = ganho >= MIN_GANHO_VALIDACAO - 1e-12 and ctl >= -1e-12
    return {"validada": bool(ok), "ganho_validacao": round(ganho, 6), "variacao_controle": round(ctl, 6),
            "motivo": "melhora a validação independente sem piorar o controle" if ok else
            ("piora o controle" if ctl < -1e-12 else "ganho na validação abaixo do mínimo pré-declarado")}


def _avaliar_licao(agente, treino, val, ctl) -> dict:
    validar_sem_vazamento(treino, val)
    lic = propor_licao(agente, treino)
    if lic.tau == 0.0:
        return {"tau": 0.0, "validada": False, "motivo": "nenhuma lição proposta (tau=0: o treino não achou ganho)"}
    d = decidir_licao(score(agente, val), score(agente, val, lic), score(agente, ctl), score(agente, ctl, lic))
    d.update({"tau": lic.tau, "score_treino_antes": lic.score_treino_antes, "score_treino_depois": lic.score_treino_depois,
              "validacao_antes": round(score(agente, val), 6), "validacao_depois": round(score(agente, val, lic), 6)})
    return d


def executar_bateria(alunos, semente_n6=None, n_por_particao: int = 40) -> dict:
    n = n_por_particao
    res = {"pre_declaracao": {"niveis": list(NIVEIS), "n_por_particao": n, "grade_tau": list(GRADE_TAU), "min_ganho_validacao": MIN_GANHO_VALIDACAO,
                              "limiar_buy": LIMIAR_BUY, "bases_semente": BASE_SEMENTE, "referencia": "NÃO OPERAR (sempre WAIT)",
                              "progressao": "o agente só é 'liberado' ao nível seguinte se a pontuação de validação sem lição >= NÃO OPERAR"},
           "nivel6": {"semente_exposta": False, "compromisso_sha256": None if semente_n6 is None else hashlib.sha256(f"n6|{semente_n6}".encode()).hexdigest()},
           "agentes": {}, "limites": ["itens sintéticos (não são mercado real)", "n pequeno: ganhos podem ser ruído; sem teste de significância",
                                      "aluno = código do agente com as velas de 1 h simuladas", "agentes de IA: bateria descrita, NÃO executada"]}
    dados = {nv: (gerar_itens(nv, "treino", n), gerar_itens(nv, "validacao", n), gerar_itens(nv, "controle", n)) for nv in range(1, 6)}
    pool = tuple(sum((list(dados[nv][k]) for nv in range(1, 6)), []) for k in range(3))
    ind = gerar_itens(6, "independente", n, semente_n6) if semente_n6 is not None else None
    for ag in alunos:
        niveis = []
        for nv in range(1, 6):
            tr, va, ct = dados[nv]
            s, ref = score(ag, va), score_nao_operar(va)
            niveis.append({"nivel": nv, "nome": NIVEIS[nv - 1], "n_validacao": len(va), "score_validacao": round(s, 4),
                           "referencia_nao_operar": round(ref, 4), "supera_nao_operar": bool(s > ref + 1e-12), "liberado_proximo": bool(s >= ref - 1e-12),
                           "licao": _avaliar_licao(ag, tr, va, ct)})
        lic_pool = _avaliar_licao(ag, *pool)
        n6 = {"nivel": 6, "nome": NIVEIS[5]}
        if ind is None:
            n6["status"] = "NÃO EXECUTADO: semente independente não fornecida (nunca é gerada aqui)"
        else:
            lic = propor_licao(ag, pool[0]) if lic_pool["validada"] else None
            s, ref = score(ag, ind), score_nao_operar(ind)
            n6.update({"status": "executado", "n": len(ind), "score": round(s, 4), "referencia_nao_operar": round(ref, 4), "supera_nao_operar": bool(s > ref + 1e-12),
                       "licao_aplicada": None if lic is None else lic.tau, "score_com_licao": None if lic is None else round(score(ag, ind, lic), 4)})
        niveis.append(n6)
        res["agentes"][ag] = {"niveis": niveis, "licao_agrupada_n1_5": lic_pool}
    return res


def descrever_bateria_ia() -> dict:
    """Descrição da bateria pronta para os agentes de IA. NÃO executa nada (exige chamada paga)."""
    return {"agentes": {a: {"status": "NÃO VERIFICADO – exige chamada paga", "executada": False,
                            "bateria": "mesmos 6 níveis e geradores; itens anonimizados (sem nome de ativo/data); corretor determinístico congelado; "
                                       "dimensões 24-T (calibração, contestação, incerteza, matemática, premissa falsa); nível 6 com semente externa",
                            "chamadas_pagas_estimadas": "não calculado aqui (depende de autorização e do orçamento do fundador)"} for a in AGENTES_IA}}
