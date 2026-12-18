"""Relatório diário e auditoria por agente do modo sombra, gerados SOMENTE a partir dos diários encadeados (somente leitura)."""
import collections
import json
from datetime import datetime, timezone
from pathlib import Path

from palacio.sombra.motor import Diario

AVISO = ("DESCRITIVO. Nenhum número abaixo tem significância estatística (poucos dias, ~1 ciclo/hora/ativo). Não usar para ajustar parâmetros: "
         "os parâmetros estão congelados por hash e qualquer mudança aborta a execução.")


def _dia(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def auditoria_agentes(decisoes: list[dict]) -> dict:
    aud = collections.defaultdict(lambda: {"ciclos": 0, "status": collections.Counter(), "sinais": collections.Counter(), "modos": collections.Counter(), "objecoes": 0})
    for d in decisoes:
        for a in d.get("agentes", []):
            x = aud[a["agente"]]
            x["ciclos"] += 1
            x["status"][a["status"]] += 1
            x["sinais"][a["sinal"]] += 1
            x["modos"][a["modo"]] += 1
            x["objecoes"] += a["objecoes"]
    return {k: {"ciclos": v["ciclos"], "status": dict(v["status"]), "sinais": dict(v["sinais"]), "modos": dict(v["modos"]), "objecoes": v["objecoes"],
                "taxa_sem_dados_ou_erro": round(1 - v["status"].get("ok", 0) / v["ciclos"], 4) if v["ciclos"] else None} for k, v in sorted(aud.items())}


def relatorio(pasta: Path, dia: str | None = None) -> dict:
    pasta = Path(pasta)
    dec = Diario.ler(pasta / "decisoes.jsonl")
    eq = Diario.ler(pasta / "patrimonio.jsonl")
    rec = Diario.ler(pasta / "recursos.jsonl")
    ev = Diario.ler(pasta / "eventos.jsonl")
    if dia:
        dec, eq = [d for d in dec if _dia(d["candle_ms"]) == dia], [e for e in eq if _dia(e["candle_ms"]) == dia]
        ciclos = {d["ciclo"] for d in dec}
        rec = [r for r in rec if r["ciclo"] in ciclos]
    patr = eq[-1]["patrimonio"] if eq else {}
    ini = json.loads((pasta / "sombra_estado.json").read_text(encoding="utf-8")) if (pasta / "sombra_estado.json").exists() else {}
    capital = None
    try:
        capital = json.loads(ini["estado"])["livros"]["sombra"]["capital_inicial"]
    except Exception:  # noqa: BLE001
        pass
    acoes = collections.Counter(d["acao"] for d in dec)
    res = collections.Counter(d["resultado"] for d in dec)
    return {"dia": dia or "todos", "aviso": AVISO,
            "ciclos": len(dec), "resultados": dict(res), "acoes": dict(acoes), "ordens_sombra": sum(1 for d in dec if d.get("ordem_sombra")),
            "ciclos_bloqueados_por_dados": sum(1 for d in dec if d["problemas_de_dados"]),
            "patrimonio_final": {k: round(v, 4) for k, v in patr.items()},
            "retorno_pct_vs_capital": {k: round((v / capital - 1) * 100, 4) for k, v in patr.items()} if capital else None,
            "custos_pagos": {k: round(v, 4) for k, v in (eq[-1]["custos_pagos"] if eq else {}).items()},
            "recursos": {"ciclo_medio_s": round(sum(r["duracao_s"] for r in rec) / len(rec), 3) if rec else None, "ciclo_max_s": max((r["duracao_s"] for r in rec), default=None),
                         "rss_max_mb": max((r["rss_mb"] for r in rec), default=None), "pasta_mb": rec[-1]["pasta_mb"] if rec else None},
            "eventos": [e["evento"] for e in ev], "agentes": auditoria_agentes(dec),
            "integridade": {k: Diario.verificar(pasta / f"{k}.jsonl") for k in ("decisoes", "patrimonio", "eventos", "recursos")}}


def escrever(pasta: Path, dia: str | None = None) -> Path:
    r = relatorio(pasta, dia)
    out = Path(pasta) / "relatorios"
    out.mkdir(exist_ok=True)
    nome = dia or "acumulado"
    (out / f"{nome}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    linhas = [f"# Relatório do modo sombra — {r['dia']}", "", f"> {r['aviso']}", "", f"Ciclos: {r['ciclos']} | resultados: {r['resultados']} | ações: {r['acoes']} | ordens simuladas: {r['ordens_sombra']}",
              f"Patrimônio final: {r['patrimonio_final']}", f"Retorno % sobre o capital inicial: {r['retorno_pct_vs_capital']}", f"Custos pagos: {r['custos_pagos']}",
              f"Recursos: {r['recursos']}", f"Integridade dos diários: {r['integridade']}", "", "## Auditoria por agente", "", "| agente | ciclos | status | sinais | sem dado/erro |", "|---|---|---|---|---|"]
    linhas += [f"| {k} | {v['ciclos']} | {v['status']} | {v['sinais']} | {v['taxa_sem_dados_ou_erro']} |" for k, v in r["agentes"].items()]
    (out / f"{nome}.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return out / f"{nome}.md"
