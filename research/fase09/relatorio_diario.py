"""Fase 09 — relatório gerencial diário (somente leitura; nada é alterado). Tudo vem dos bancos reais da VPS.

Seções pedidas pelo proprietário: agentes ativos e indisponíveis, dados analisados, oportunidades, decisões e
justificativas, operações simuladas, lucro ou prejuízo líquido, custos de IA, falhas e melhorias comprovadas.
Sem resultado, a seção diz "nenhum" — nunca preenche com estimativa.
Uso (na VPS, contêiner descartável): python -m research.fase09.relatorio_diario AAAA-MM-DD
  variáveis: DATABASE_URL; PALACIO_CONTAS_DIR (carteiras por conta, só leitura); PESQUISA_DIR (banco do trabalhador)
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from palacio.db import Database

ESPERADAS_POR_DIA = 48  # 24 h × 2 ativos


def _q(db, sql, args=()):
    return db.execute(sql, args)


def _ro(path: Path):
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def gerar(dia: str, db: Database, contas_dir: Path | None, pesquisa: Path | None, capital: float = 10000.0) -> str:
    fim = (date.fromisoformat(dia) + timedelta(days=1)).isoformat()
    reunioes = [json.loads(p) for (p,) in _q(db, "SELECT payload FROM audit WHERE event='meeting' AND created_at >= ? "
                                                 "AND created_at < ? ORDER BY id", (dia, fim))]
    sombra = [json.loads(p) for (p,) in _q(db, "SELECT payload FROM audit WHERE event='sombra' AND created_at >= ? "
                                               "AND created_at < ? ORDER BY id", (dia, fim))]
    erros = _q(db, "SELECT payload FROM audit WHERE event='agent_error' AND created_at >= ? AND created_at < ?", (dia, fim))
    ia_dia = _q(db, "SELECT COUNT(*), COALESCE(SUM(tokens),0), COALESCE(SUM(cost_usd),0) FROM ai_calls WHERE day=?", (dia,))[0]
    ia_mes = _q(db, "SELECT COALESCE(SUM(cost_usd),0) FROM ai_calls WHERE day LIKE ?", (dia[:7] + "%",))[0][0]
    L = [f"# Relatório diário — {dia} (UTC)", "",
         "Somente simulação. Dinheiro real desativado. Números vindos dos registros; nada estimado.", ""]

    # 1. agentes
    L += ["## 1. Agentes", ""]
    if reunioes:
        st = Counter()
        por_agente: dict[str, Counter] = {}
        for m in reunioes:
            for r in m["reports"]:
                por_agente.setdefault(r["agent"], Counter())[r["status"]] += 1
        ativos = sorted(a for a, c in por_agente.items() if c["ok"] == sum(c.values()))
        parciais = {a: dict(c) for a, c in por_agente.items() if 0 < c["ok"] < sum(c.values())}
        fora = {a: dict(c) for a, c in por_agente.items() if c["ok"] == 0}
        L += [f"- Ativos em todas as reuniões: {len(ativos)} de {len(por_agente)}",
              f"- Parcialmente disponíveis: {parciais or 'nenhum'}",
              f"- Indisponíveis o dia todo: {fora or 'nenhum'}", ""]
    else:
        L += ["- Nenhuma reunião registrada no dia.", ""]

    # 2. dados analisados
    horas = Counter((m["symbol"], m["at"][:13]) for m in reunioes)
    L += ["## 2. Dados analisados", "",
          f"- Reuniões: {len(reunioes)} de {ESPERADAS_POR_DIA} esperadas; repetidas (mesmo ativo e hora): "
          f"{sum(n - 1 for n in horas.values())}"]
    if pesquisa and (pesquisa / "prospectivo.sqlite").exists():
        w = _ro(pesquisa / "prospectivo.sqlite")
        ini, fi = [int(datetime.fromisoformat(x).replace(tzinfo=timezone.utc).timestamp() * 1000) for x in (dia, fim)]
        feitas = w.execute("SELECT COUNT(*) FROM fila WHERE estado='feito' AND hora>=? AND hora<?", (ini, fi)).fetchone()[0]
        abandon = w.execute("SELECT hora, tentativas, erro FROM fila WHERE estado='erro' AND hora>=? AND hora<?", (ini, fi)).fetchall()
        L += [f"- Pesquisa prospectiva: {feitas} horas processadas; com erro: {len(abandon)}"
              + "".join(f"\n  - {datetime.fromtimestamp(h / 1000, timezone.utc):%H:%M} ({t} tentativas): {e[:150]}"
                        for h, t, e in abandon)]
    L.append("")

    # 3. oportunidades
    eventos = [m for m in reunioes if m.get("evento")]
    L += ["## 3. Oportunidades identificadas", "",
          f"- Horas com evento relevante (gatilho para a IA): {len(eventos)} de {len(reunioes)}"]
    for m in eventos[:12]:
        L.append(f"  - {m['at'][11:16]} {m['symbol']}: {m['evento']}")
    concl = [s for s in sombra if s.get("situacao") == "concluida"]
    L += [f"- Modo sombra (modelo local, não decide): {len(concl)} reuniões concluídas, "
          f"{sum(1 for s in sombra if s.get('situacao') == 'ignorada')} ignoradas por estar ocupado; "
          f"sinais do MAGNUS sombra: {dict(Counter(s.get('sinal_magnus_sombra') for s in concl)) or 'nenhum'}", ""]

    # 4. decisões
    L += ["## 4. Decisões e justificativas", "",
          f"- Decisões: {dict(Counter(m['decision']['action'] for m in reunioes)) or 'nenhuma'}",
          f"- Tipos de WAIT: {dict(Counter(m.get('tipo_wait') or 'anterior à Fase 09' for m in reunioes if m['decision']['action'] == 'WAIT')) or 'nenhum'}",
          "- Justificativas mais frequentes:"]
    for texto, n in Counter(m["decision"]["rationale"][:160] for m in reunioes).most_common(4):
        L.append(f"  - {n}× {texto}")
    L.append("")

    # 5. operações e resultado
    fills = _q(db, "SELECT realized_pnl, fee FROM fills WHERE created_at >= ? AND created_at < ?", (dia, fim))
    pnl = sum(float(r or 0) for r, _ in fills)
    taxas = sum(float(f or 0) for _, f in fills)
    L += ["## 5. Operações simuladas e resultado líquido", "",
          f"- Carteira do sistema: {len(fills)} execuções no dia; resultado realizado no dia {pnl:+.2f} USDT "
          f"(taxas {taxas:.2f})"]
    port = _q(db, "SELECT value FROM state WHERE key='broker'")
    if port:
        p = json.loads(port[0][0])["portfolio"]
        L.append(f"  - caixa {float(p['cash']):.2f}; posições abertas: {list(p.get('positions', {})) or 'nenhuma'}; "
                 f"resultado realizado desde o início: {float(p.get('cash', capital)) - capital:+.2f} (sem posições abertas = líquido)")
    if contas_dir and contas_dir.exists():
        for f in sorted(contas_dir.glob("*.db")):
            c = _ro(f)
            st = c.execute("SELECT value FROM state WHERE key='broker'").fetchone()
            n = c.execute("SELECT COUNT(*) FROM fills").fetchone()[0]
            caixa = float(json.loads(st[0])["portfolio"]["cash"]) if st else capital
            L.append(f"  - conta …{f.stem[-6:]}: {n} execuções no total; caixa {caixa:.2f} ({caixa - capital:+.2f})")
    L.append("")

    # 6. custos
    L += ["## 6. Custos de IA", "",
          f"- Dia: {ia_dia[0]} chamadas pagas ou locais, {ia_dia[1]} tokens, US$ {float(ia_dia[2]):.4f}",
          f"- Mês: US$ {float(ia_mes):.4f}",
          f"- Modo sombra: US$ 0 (modelo local); {sum(s.get('chamadas', 0) for s in concl)} chamadas, "
          f"{sum(s.get('validas', 0) for s in concl)} válidas", ""]

    # 7. falhas
    faltando = ESPERADAS_POR_DIA - len(horas) if dia < datetime.now(timezone.utc).date().isoformat() else None
    L += ["## 7. Falhas encontradas", "",
          f"- Erros de agentes: {len(erros)}" + ("".join(f"\n  - {json.loads(e[0]).get('agent')}: "
                                                         f"{json.loads(e[0]).get('error', '')[:120]}" for e in erros[:8])),
          f"- Reuniões faltando no dia: {faltando if faltando is not None else 'dia em andamento'}", ""]

    # 8. melhorias
    L += ["## 8. Melhorias comprovadas", ""]
    rel = pesquisa / "relatorios_prospectivos.json" if pesquisa else None
    if rel and rel.exists():
        L.append("- Registro prospectivo (regras em observação, nunca promovidas automaticamente): "
                 + json.dumps(json.loads(rel.read_text("utf-8")), ensure_ascii=False)[:600])
    L += ["- Critério: só conta como melhoria comprovada o que superar o controle em dados prospectivos, com amostra "
          "mínima e teste estatístico. Até lá: **nenhuma melhoria comprovada**.", ""]
    return "\n".join(L)


def _tem(db, tabela, coluna) -> bool:
    try:
        db.execute(f"SELECT {coluna} FROM {tabela} LIMIT 1")
        return True
    except Exception:
        return False


if __name__ == "__main__":
    dia = sys.argv[1] if len(sys.argv) > 1 else (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
    contas = os.environ.get("PALACIO_CONTAS_DIR")
    pesq = os.environ.get("PESQUISA_DIR")
    print(gerar(dia, Database(os.environ["DATABASE_URL"]), Path(contas) if contas else None, Path(pesq) if pesq else None))
