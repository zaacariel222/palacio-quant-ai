"""Módulo 6 — Auditoria e supervisão.

Cada ciclo vira um registro na trilha de auditoria existente (encadeada por hash), com o que cada módulo viu e
decidiu, custo de IA e tempo. A supervisão verifica a própria trilha e o estado da carteira.
"""
from __future__ import annotations

from palacio import custos


def registrar(store, registro: dict) -> str:
    return store.log("reuniao_nucleo", registro)


def supervisao(store, broker) -> dict:
    return {"trilha_integra": store.verify_audit(), "parado": broker.halted,
            "premissa_custo_lado": custos.CUSTO_LADO}
