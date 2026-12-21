"""Referência SEM IA nos mesmos casos: (a) NÃO OPERAR (sempre WAIT=2) e (b) núcleo determinístico de produção
(BUY se TREND em alta sem objeção de TREND/VOLUME; senão WAIT). Códigos de voto: 0 abstém, 1 BUY, 2 WAIT."""


def voto_nao_operar(n: int) -> list:
    return [2] * n


def voto_nucleo(s: dict) -> list:
    return [1 if (t == 1 and o == 0 and v == 0) else 2 for t, o, v in zip(s["trend"], s["trend_obj"], s["vol_obj"])]


def comparar(agente, ref) -> dict:
    n = len(agente)
    assert n == len(ref), "casos desalinhados"
    return {"n": n, "concordancia": round(sum(a == r for a, r in zip(agente, ref)) / n, 4) if n else 0.0,
            "agente_compra_ref_espera": sum(a == 1 and r != 1 for a, r in zip(agente, ref)),
            "agente_espera_ref_compra": sum(a != 1 and r == 1 for a, r in zip(agente, ref)),
            "abstencoes": sum(a == 0 for a in agente)}
