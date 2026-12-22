"""Verificações específicas da leitura do que o Grok publicou (dado externo NÃO confiável; nada é executado).

Confere: SHAs declarados existem e pertencem à branch citada; arquivos declarados como lidos existem nos commits citados; horário declarado
não é posterior ao commit que o contém; números citados sobre o conselho batem com o arquivo-fonte; leitura sem hash fica como DECLARADA.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402


def _t(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def verificar(repo: Path, sha: str, dados: dict, de: str = "grok") -> tuple[list[dict], list[dict]]:
    """Devolve (divergencias, validacoes) a partir dos JSON já lidos do commit `sha`."""
    div, val = [], []
    le = dados.get(f"knowledge/{de}/leitura.json") or {}
    commits = le.get("commits_estudados") or {}
    existentes = {}
    for ramo, shas in commits.items():
        for s in shas if isinstance(shas, list) else []:
            try:
                kc._git(repo, "cat-file", "-e", s + "^{commit}")
            except kc.ErroConhecimento:
                div.append({"documento": "leitura.json", "tipo": "sha_inexistente", "detalhe": f"{ramo}: {str(s)[:12]}"})
                continue
            try:
                kc._git(repo, "merge-base", "--is-ancestor", s, f"origin/{ramo}")
                existentes.setdefault(ramo, []).append(s)
            except kc.ErroConhecimento:
                div.append({"documento": "leitura.json", "tipo": "sha_fora_da_branch", "detalhe": f"{s[:12]} não é ancestral de origin/{ramo}"})
    val.append({"item": "SHAs declarados existem e pertencem à branch citada", "ok": not any(d["tipo"].startswith("sha_") for d in div), "verificados": sum(len(v) for v in existentes.values())})
    todos = [s for v in existentes.values() for s in v]
    ausentes = []
    for a in le.get("arquivos_lidos") or []:
        if not any(_existe(repo, s, a) for s in todos):
            ausentes.append(a)
    if ausentes:
        div.append({"documento": "leitura.json", "tipo": "arquivo_lido_inexistente", "detalhe": "; ".join(ausentes)[:200]})
    if le and not le.get("documentos_examinados") and not (le.get("meta") or {}).get("documentos_examinados"):
        div.append({"documento": "leitura.json", "tipo": "leitura_sem_hash", "detalhe": "lista arquivos lidos sem sha256 por documento: a leitura é DECLARADA, não COMPROVADA"})
    cm = _t(kc._git(repo, "log", "-1", "--format=%cI", sha, "--", f"knowledge/{de}/ESTADO_ATUAL.json").strip())
    for doc, campo in ((f"knowledge/{de}/ESTADO_ATUAL.json", "ultima_sincronizacao_utc"), (f"knowledge/{de}/leitura.json", "data_utc")):
        decl = _t((dados.get(doc) or {}).get(campo))
        quando = _t(kc._git(repo, "log", "-1", "--format=%cI", sha, "--", doc).strip())
        if decl and quando and decl > quando + timedelta(minutes=1):
            div.append({"documento": doc.split("/")[-1], "tipo": "horario", "detalhe": f"{campo} declarado ({decl:%H:%M:%SZ}) é posterior ao commit que o contém ({quando:%H:%M:%SZ})"})
    est = dados.get(f"knowledge/{de}/ESTADO_ATUAL.json") or {}
    val.append({"item": "monitoramento recorrente declarado como inexistente (sem promessa de operação contínua)", "ok": est.get("monitoramento_recorrente") is False})
    return div, val


def _existe(repo: Path, s: str, caminho: str) -> bool:
    try:
        kc._git(repo, "cat-file", "-e", f"{s}:{caminho}")
        return True
    except kc.ErroConhecimento:
        return False


def conferir_conselho(repo: Path, sha_conselho: str, texto_relatorio: str) -> dict:
    """Confere os números do relatório do Grok contra research/m9/RESULTADO_CONSELHO.json no commit citado."""
    d = json.loads(kc._conteudo_em(repo, sha_conselho, "research/m9/RESULTADO_CONSELHO.json").decode("utf-8"))
    a, dp = d["acuracia"], d["diferencas_pareadas"]["conselho_vs_voto"]
    esperado = {"n=165": d["n_itens"] == 165, "98,18%": round(a["conselho_completo"] * 100, 2) == 98.18, "95,76%": round(a["voto_simples"] * 100, 2) == 95.76,
                "4 a favor, 0 contra": (dp["ganha"], dp["perde"]) == (4, 0), "p-McNemar 0,125": dp["p_mcnemar"] == 0.125,
                "32 itens da calculadora": d["itens_decididos_pela_calculadora"] == 32, "93,94% melhor individual pós-hoc": round(a["melhor_individual_escolhido_depois_de_ver"] * 100, 2) == 93.94,
                "N_ef 2,15": d["concordancia"]["n_efetivo_opinioes_independentes"] == 2.15}
    citado = {k: (k.split(" ")[0].replace("%", "") in texto_relatorio or k.split(",")[0] in texto_relatorio) for k in esperado}
    return {"conferem_com_a_fonte": esperado, "citados_no_relatorio": citado, "todos_conferem": all(esperado.values())}
