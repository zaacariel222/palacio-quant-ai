"""Fase 12.2 — relatório executivo diário (português), montado só com dados gravados no servidor.

Nada é estimado ou preenchido: o que não existe aparece como "sem dados" com a origem esperada.
"""
from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

SINAIS_DIRECIONAIS = {"BUY", "SELL"}


def _curva(store) -> dict:
    pts = [float(e["equity"]) for e in reversed(store.events("equity", 5000)) if e.get("equity") is not None]
    if not pts:
        return {"situacao": "sem curva de patrimônio gravada"}
    pico, maior = pts[0], 0.0
    for v in pts:
        pico = max(pico, v)
        maior = max(maior, (pico - v) / pico if pico else 0.0)
    return {"drawdown_atual_pct": round((max(pts) - pts[-1]) / max(pts) * 100, 4), "drawdown_maximo_pct": round(maior * 100, 4),
            "pontos": len(pts)}


def _json(caminho: Path) -> dict | None:
    try:
        return json.loads(caminho.read_text("utf-8"))
    except (OSError, ValueError):
        return None


def relatorio(svc, dia: date | None = None, env=None, now: datetime | None = None) -> dict:
    from palacio import aprendizado
    from palacio.central import central
    env = os.environ if env is None else env
    now = now or datetime.now(timezone.utc)
    dia = dia or now.date()
    ini = datetime.combine(dia, time.min, timezone.utc)
    fim = ini + timedelta(days=1)
    reunioes = [m for m in svc.store.events("meeting", 2000)
                if ini <= datetime.fromisoformat(m["at"]) < fim]

    agentes: dict[str, dict] = defaultdict(lambda: {"relatorios": 0, "ok": 0, "sinais": Counter(), "objecoes": 0,
                                                    "situacoes": Counter()})
    oportunidades = 0
    for m in reunioes:
        for r in m["reports"]:
            a = agentes[r["agent"]]
            a["relatorios"] += 1
            st = r.get("status", "ok")
            a["situacoes"][st] += 1
            a["ok"] += st == "ok"
            if r.get("signal"):
                a["sinais"][r["signal"]] += 1
                oportunidades += r["signal"] in SINAIS_DIRECIONAIS
            a["objecoes"] += len(r.get("objections") or [])
    por_agente = {k: {**v, "sinais": dict(v["sinais"]), "situacoes": dict(v["situacoes"])} for k, v in sorted(agentes.items())}

    decisoes = [{"em": m["at"], "ativo": m["symbol"], "acao": m["decision"]["action"], "tipo_wait": m.get("tipo_wait"),
                 "aprovado_pelo_risco": m.get("risk_approved"), "motivos_do_risco": m.get("risk_reasons", []),
                 "motivo": m["decision"]["rationale"][:300]} for m in reunioes]
    aceitas = [d for d in decisoes if d["acao"] not in ("WAIT", "HOLD") and d["aprovado_pelo_risco"]]

    ia = svc.store.db.execute("SELECT COUNT(*), COALESCE(SUM(cost_usd),0), "
                              "COALESCE(SUM(CASE WHEN status<>'ok' THEN 1 ELSE 0 END),0) FROM ai_calls WHERE day=?",
                              (dia.isoformat(),))[0]
    c = central(svc, env, now)
    ate = int(fim.timestamp() * 1000)
    diag = aprendizado.diagnostico(svc.store, min(ate, int(now.timestamp() * 1000)))

    est = Path(env["PALACIO_ESTRATEGIAS_DIR"]) if env.get("PALACIO_ESTRATEGIAS_DIR") else None
    hoje = _json(est / "comparacao" / f"{dia.isoformat()}.json") if est else None
    ontem = _json(est / "comparacao" / f"{(dia - timedelta(days=1)).isoformat()}.json") if est else None
    carteiras, melhoraram, pioraram = [], [], []
    if hoje:
        antes = {r["carteira"]: r["resultado_liquido_pct"] for r in (ontem or {}).get("ranking", [])}
        for r in hoje["ranking"]:
            var = None if r["carteira"] not in antes else round(r["resultado_liquido_pct"] - antes[r["carteira"]], 4)
            carteiras.append({**{k: r.get(k) for k in ("carteira", "patrimonio", "resultado_liquido_pct", "drawdown_pct",
                                                        "operacoes")}, "variacao_no_dia_pp": var})
            if var is not None and var > 0:
                melhoraram.append(r["carteira"])
            elif var is not None and var < 0:
                pioraram.append(r["carteira"])
    campeonato = _json(est / "campeonato" / "estado.json") if est else None

    problemas = []
    for nome, a in por_agente.items():
        ruins = {k: v for k, v in a["situacoes"].items() if k != "ok"}
        if ruins:
            problemas.append(f"{nome}: {ruins}")
    problemas += [f"{n}: deterioração de acerto" for n, v in diag["agentes"].items() if v.get("deterioracao")]
    problemas += [f"fonte desatualizada: {f}" for f, v in diag["fontes"].items() if v.get("desatualizada")]

    out = {
        "dia": dia.isoformat(), "gerado_em": now.isoformat(timespec="seconds"), "dinheiro_real": False,
        "patrimonio": c["resultado_liquido"], "drawdown": _curva(svc.store),
        "analises": {"reunioes": len(reunioes), "relatorios_de_agentes": sum(a["relatorios"] for a in por_agente.values()),
                     "oportunidades_sinalizadas": oportunidades, "decisoes_aceitas": len(aceitas),
                     "decisoes_recusadas_ou_espera": len(decisoes) - len(aceitas)},
        "agentes": por_agente, "decisoes": decisoes,
        "carteiras": carteiras or {"situacao": "sem ranking do dia", "origem": "PALACIO_ESTRATEGIAS_DIR/comparacao"},
        "estrategias_melhoraram": melhoraram, "estrategias_pioraram": pioraram,
        "campeonato": campeonato or {"situacao": "campeonato das candidatas ainda sem estado gravado"},
        "custos": {"ia_usd": round(float(ia[1]), 6), "chamadas_ia": int(ia[0]), "falhas_ia": int(ia[2]),
                   "taxas_acumuladas": c["resultado_liquido"].get("taxas_pagas"),
                   "derrapagem_acumulada": c["resultado_liquido"].get("derrapagem_paga")},
        "problemas_dos_agentes": problemas, "falhas_e_indisponibilidades": c["alertas"],
        "laboratorio": c["laboratorio"], "vps": c["vps"], "backups": c["backups"], "disponibilidade": c["disponibilidade"],
    }
    out["texto"] = texto(out)
    return out


def _pct(v):
    return "sem dados" if v is None else f"{v:+.4f}%"


def texto(r: dict) -> str:
    a, p = r["analises"], r["patrimonio"]
    d = r["drawdown"]
    L = [f"# Relatório executivo — {r['dia']}", "", "Simulação; nenhum dinheiro real.", "",
         "## Patrimônio", f"- Sistema oficial: {p.get('patrimonio')} (dia {_pct(p.get('dia_pct'))}, acumulado {_pct(p.get('acumulada_pct'))})",
         f"- Drawdown atual {d.get('drawdown_atual_pct', 'sem dados')}% · máximo {d.get('drawdown_maximo_pct', 'sem dados')}%", "",
         "## Atividade",
         f"- {a['reunioes']} reuniões, {a['relatorios_de_agentes']} análises de agentes, {a['oportunidades_sinalizadas']} sinais de compra/venda",
         f"- Decisões aceitas: {a['decisoes_aceitas']} · em espera ou recusadas: {a['decisoes_recusadas_ou_espera']}"]
    motivos = Counter((x["acao"], x["tipo_wait"] or "-") for x in r["decisoes"])
    L += [f"  - {acao} ({tipo}): {n}×" for (acao, tipo), n in motivos.most_common()]
    L += ["", "## Agentes"]
    L += [f"- {n}: {v['relatorios']} análises, {v['ok']} válidas, sinais {v['sinais'] or '-'}, {v['objecoes']} objeções"
          for n, v in r["agentes"].items()]
    L += ["", "## Carteiras (prospectivo, sombra)"]
    if isinstance(r["carteiras"], list):
        L += [f"- {x['carteira']}: {x['patrimonio']:.2f} ({x['resultado_liquido_pct']:+.4f}%; no dia "
              f"{'sem dia anterior' if x['variacao_no_dia_pp'] is None else format(x['variacao_no_dia_pp'], '+.4f') + ' p.p.'})"
              for x in r["carteiras"]]
    else:
        L.append(f"- {r['carteiras']['situacao']}")
    L += [f"- Melhoraram: {', '.join(r['estrategias_melhoraram']) or 'nenhuma'} · pioraram: {', '.join(r['estrategias_pioraram']) or 'nenhuma'}",
          "", "## Custos", f"- IA: US$ {r['custos']['ia_usd']:.4f} em {r['custos']['chamadas_ia']} chamadas ({r['custos']['falhas_ia']} falhas)",
          "", "## Problemas"]
    L += [f"- {x}" for x in r["problemas_dos_agentes"] + r["falhas_e_indisponibilidades"]] or ["- nenhum"]
    lab, bk = r["laboratorio"], r["backups"]
    L += ["", "## Infraestrutura", f"- Laboratório: {lab.get('experimentos', lab.get('situacao'))}, {lab.get('simulacoes_aprox', '?')} simulações",
          f"- Backups: banco {bk.get('banco_idade_h', '?')} h, contas {bk.get('contas_idade_h', '?')} h",
          f"- VPS: {json.dumps(r['vps'], ensure_ascii=False)[:200]}"]
    return "\n".join(L) + "\n"
