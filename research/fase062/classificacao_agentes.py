"""Fase 06.2 — classificação dos 24 agentes (item 06), com a evidência de cada uma.

Fonte das evidências: fase061/results/fichas_agentes.json (replay 2018-2021, ablação, poder preditivo, latência),
fase062/results/forense.json e fase062/results/multiverse.json. Agentes estruturais (risco, orquestração) não têm
ablação possível sem desligar proteções: classificados por função, e isso é dito explicitamente.
A classificação NÃO remove nenhum agente do site nem do escritório 3D (identidades visuais preservadas): é recomendação.
Uso: python research/fase062/classificacao_agentes.py
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLASSES = {"necessario", "complementar", "redundante", "inconclusivo", "sem_implementacao_funcional", "necessita_reformulacao"}

C = [
    ("ATLAS", "sem_implementacao_funcional", "sinal fixo em 0, fora de TECH e não lido por decide(); retirá-lo dá resultado idêntico (BTC e ETH)",
     "transformar em painel informativo ou dar-lhe uma função testável"),
    ("ORACLE", "sem_implementacao_funcional", "sem fonte de notícias integrada; notícias com horário verificável não obtidas gratuitamente em volume",
     "integrar RSS com carimbo de horário e testar prospectivamente"),
    ("PULSE", "sem_implementacao_funcional", "sem fonte; substituto testado (medo e ganância) sem poder preditivo (Holm 0,986)", "manter desligado"),
    ("LEVIATHAN", "sem_implementacao_funcional", "sem fonte; on-chain gratuito avaliado em F62-D (ver ml_lab.json)", "só integrar se F62-D mostrar valor"),
    ("MACRO", "sem_implementacao_funcional", "sem fonte; juros de 10 anos avaliados em F62-D", "só integrar se F62-D mostrar valor"),
    ("NEURAL", "sem_implementacao_funcional", "sem modelo; modelos de ML da Fase 06.2 não superaram a regra simples", "manter desligado"),
    ("VISION", "inconclusivo", "acerto 50%, retorno seguindo o sinal ~0 (Holm 1,0); ablação −101 USDT sem significância", "observar prospectivamente"),
    ("TREND", "inconclusivo", "acerto ~49%; ablação −278 USDT (sem ele o sistema perdeu menos), Holm ≥ 0,54", "observar prospectivamente"),
    ("VOLUME", "necessita_reformulacao", "pior contribuição e com o mesmo sinal nos 2 ativos: sem ele +594 (BTC) e +440 USDT (ETH); Holm 0,56/1,0 — não significativo, mas consistente",
     "revisar a regra de OBV/VWAP; não retirar sem teste prospectivo"),
    ("FLOW", "inconclusivo", "sem livro de ofertas histórico: impossível medir; ablação idêntica no replay", "medir só com dados prospectivos do livro"),
    ("LEVELS", "inconclusivo", "emite sinal em só 4% das análises; menor p de Holm entre os agentes (0,113), ainda não significativo", "observar prospectivamente"),
    ("EINSTEIN", "necessita_reformulacao", "não emite sinal direcional (0 sinais em 2018-2021), mas retirá-lo muda o resultado (influência indireta)",
     "documentar a influência e torná-la explícita"),
    ("CHRONOS", "inconclusivo", "efeito do desenvolvimento não se repetiu no período independente (Holm 0,926)", "observar prospectivamente"),
    ("MULTIVERSE", "redundante", "concorda com o sinal do retorno dos últimos 499 candles em 99-100% das vezes; acerto de 55% = taxa-base de altas (Holm 1,0)",
     "substituir por um cálculo de momento explícito ou retirar do voto"),
    ("GUARDIAN", "necessario", "proteção da carteira (exposição e drawdown); estrutural, não ablado", "manter"),
    ("CAPITAL", "necessario", "dimensionamento; o erro de arredondamento foi corrigido (4743880)", "manter"),
    ("SHIELD", "necessario", "stop e alvo; 183/311 stops no período (62%/52% com o preço subindo nas 24 h seguintes)",
     "manter a proteção; estudar a distância do stop prospectivamente, sem afrouxar por resultado histórico"),
    ("SENTINEL", "necessita_reformulacao", "necessário como proteção, mas 31% das horas em HALT foram causadas por lacunas antigas da corretora dentro da janela de 499 candles (9.604 de 9.621 horas explicadas)",
     "limitar a verificação de lacunas às velas recentes; mudança de proteção exige revisão do proprietário"),
    ("SUPERVISOR", "complementar", "governança dos relatórios; estrutural", "manter"),
    ("CHALLENGER", "complementar", "contestação; mantém objeção por fontes críticas indisponíveis", "manter"),
    ("STRATEGIST", "necessario", "consolida o parecer; caminho de decisão", "manter"),
    ("MAGNUS", "necessario", "decisão final subordinada ao motor de risco", "manter"),
    ("EXECUTOR", "necessario", "execução no simulador", "manter"),
    ("AUDITOR", "necessario", "trilha de auditoria", "manter"),
]


def main():
    assert len(C) == 24 and all(c[1] in CLASSES for c in C)
    out = {"observacao": "recomendação de pesquisa; nada foi removido do site nem do escritório 3D",
           "agentes": [{"agente": a, "classificacao": k, "evidencia": e, "recomendacao": r} for a, k, e, r in C],
           "contagem": {k: sum(1 for c in C if c[1] == k) for k in sorted(CLASSES)}}
    (HERE / "results" / "classificacao_agentes.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(out["contagem"])


if __name__ == "__main__":
    main()
