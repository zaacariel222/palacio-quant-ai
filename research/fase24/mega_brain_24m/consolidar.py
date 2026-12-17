"""Fase 24-M: consolida a avaliação dos 24 agentes e gera a proposta de painel (somente desenvolvimento).

    python consolidar.py REUNIOES.json AI_CALLS.json SNAPSHOT.json

Lê RESULTADO_ABCD.json e REGISTRO_AGENTES.json desta pasta (se ausentes, marca como indisponível).
Escreve AVALIACAO_AGENTES.json e painel_proposta.html (sem dados privados: só agentes, contagens e custos).
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[2] / "src"))
from palacio.mega_brain import avaliacao as AV  # noqa: E402
from palacio.mega_brain import painel as PN  # noqa: E402

TRAVAS = {"SENTINEL", "GUARDIAN", "CAPITAL", "SHIELD", "EXECUTOR", "AUDITOR"}
FONTE_EXTERNA = {"ORACLE", "PULSE", "LEVIATHAN", "MACRO", "FLOW"}
ABLACAO_DE = {"VOLUME": "sem_VOLUME", "SENTINEL": "sem_SENTINEL", "TREND": "sem_TREND"}
PRECISAO_DE = {"TREND": "TREND", "VISION": "VISION_MACD", "VOLUME": "VOLUME", "EINSTEIN": "EINSTEIN",
               "LEVELS": "LEVELS", "NEURAL": "NEURAL", "MULTIVERSE": "MULTIVERSE"}


def ler(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main(reunioes_p: Path, chamadas_p: Path, snapshot_p: Path):
    reunioes = json.loads(reunioes_p.read_text(encoding="utf-8"))
    oficiais = [m for m in reunioes if m["at"] >= "2026-12-16"]
    prod = AV.de_reunioes(oficiais)
    ia = AV.de_chamadas_ia(json.loads(chamadas_p.read_text(encoding="utf-8")))
    snap = json.loads(snapshot_p.read_text(encoding="utf-8"))
    abcd, reg = ler(AQUI / "RESULTADO_ABCD.json"), ler(AQUI / "REGISTRO_AGENTES.json")
    conselho_reunioes = [m for m in oficiais if m.get("tipo_wait") != "sem_evento"]
    decisoes = Counter(m["decisao"] for m in oficiais)
    base = abcd["variantes"]["A"] if abcd else None
    out = {}
    for a in AV.AGENTES:
        abl = None
        if abcd and a in ABLACAO_DE:
            v = abcd["variantes"][ABLACAO_DE[a]]
            p = abcd["p_holm"][ABLACAO_DE[a]]
            piora = (v["resultado_liquido"] < base["resultado_liquido"] or v["queda_max_pct"] < base["queda_max_pct"])
            abl = {"variante": ABLACAO_DE[a], "operacoes": v["operacoes"], "resultado_liquido": v["resultado_liquido"],
                   "queda_max_pct": v["queda_max_pct"], "p_holm": p,
                   "decisoes_identicas": v["operacoes"] == base["operacoes"]
                   and v["resultado_liquido"] == base["resultado_liquido"],
                   "piora_significativa": bool(piora and p < 0.05)}
        prec = reg["precisao_24h"].get(PRECISAO_DE.get(a, ""), None) if reg else None
        if prec and prec["casos"]:
            prec = {**prec, "margem_95_pp": AV.margem_pp(prec["casos"], 4)}
        if a == "TREND" and abcd:
            v = abcd["variantes"]["sem_objecao_SMA100"]
            extra_sma = {"variante": "sem_objecao_SMA100", "operacoes": v["operacoes"],
                         "resultado_liquido": v["resultado_liquido"], "queda_max_pct": v["queda_max_pct"],
                         "p_holm": abcd["p_holm"]["sem_objecao_SMA100"]}
        else:
            extra_sma = None
        calc = reg["execucao_calculo"].get(a) if reg else None
        out[a] = {
            "producao_desde_16_12": prod[a],
            "erros_registrados_desde_16_12": snap.get("erros_desde_16_12", {}).get(a, 0),
            "memoria_entradas": snap.get("memoria", {}).get(a),
            "ia": ia.get(a),
            "calculo_historico": calc,
            "precisao_24h": prec,
            "ablacao": abl,
            "ablacao_objecao_sma100": extra_sma,
            "fonte_externa_sem_historico": a in FONTE_EXTERNA,
            "veredito": AV.veredito(a, abl, a in TRAVAS, prec["vantagem_pp"] if prec else None,
                                    0 if a in AV.IA else None, prec.get("margem_95_pp") if prec else None),
        }
    resumo = {"reunioes_oficiais": len(oficiais), "decisoes": dict(decisoes),
              "reunioes_com_conselho": len(conselho_reunioes),
              "ia_mudou_decisoes": "0 de 14 (24-L: conselho e regras disseram WAIT em todas)",
              "calibracao": reg["calibracao"] if reg else None,
              "redundancia_pares_acima_0_5": sorted(
                  {tuple(sorted((x, y))) + (c,) for x, l in (reg or {}).get("redundancia_correlacao", {}).items()
                   for y, c in l.items() if x != y and c is not None and abs(c) > 0.5})}
    (AQUI / "AVALIACAO_AGENTES.json").write_text(json.dumps({"resumo": resumo, "agentes": out}, ensure_ascii=False,
                                                            indent=1), encoding="utf-8")
    # painel
    divergencias = None
    if reg:
        divergencias = {"pares_redundantes(|r|>0,5)": resumo["redundancia_pares_acima_0_5"] or "nenhum",
                        "reunioes_conselho_desde_16_12": len(conselho_reunioes),
                        "objecoes_TREND": prod["TREND"]["com_objecao"], "objecoes_VOLUME": prod["VOLUME"]["com_objecao"]}
    mb = None
    if abcd:
        c = abcd["variantes"]["C"]
        mb = {"versao": "mega-brain-24m-v1 (somente simulação, nunca ligado ao executor)",
              "deliberacoes": c["conselho"]["APOIAR"] + c["conselho"]["ABSTER"],
              "apoiou": c["conselho"]["APOIAR"], "absteve": c["conselho"]["ABSTER"],
              "C_supera_A_pelo_criterio": abcd["C_supera_A"]["conclusao"]}
    exp = None
    if abcd:
        exp = {k: f'{v["operacoes"]} op., {v["resultado_liquido"]:+.2f} USDT, queda {v["queda_max_pct"]}%'
               for k, v in abcd["variantes"].items()}
        exp["aviso"] = "replay exploratório 03/2025–12/2026 com US$ 10.000 simulados; não é rentabilidade real"
    dias = sorted({c.get("day") for c in json.loads(chamadas_p.read_text(encoding="utf-8")) if c.get("day") >= "2026-12-16"})
    custo_oficial = sum(float(c["cost_usd"] or 0) for c in json.loads(chamadas_p.read_text(encoding="utf-8"))
                        if c.get("day") >= "2026-12-16")
    agora = datetime.now(timezone.utc)
    p = PN.montar(snap, out, ia, {"ia_mensal_projetado_usd": round(custo_oficial / max(1, len(dias)) * 30, 2),
                                  "infra_mensal_brl": 108.99, "divergencias": divergencias, "mega_brain": mb,
                                  "resumo": exp}, agora)
    (AQUI / "painel_proposta.html").write_text(PN.html(p), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False, indent=1))
    for a, v in out.items():
        print(f"{a:11s} {v['veredito']}")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:4]))
