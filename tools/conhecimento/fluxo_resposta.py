"""Fluxo reproduzível: <inteligência> publica -> Claude detecta -> Claude estuda -> Claude registra resposta -> a outra identifica a resposta.

Uso (a partir da raiz do repositório, com `git fetch origin` feito):
    python tools/conhecimento/fluxo_resposta.py --de manu --ref origin/manu/knowledge --estado knowledge/manu/ESTADO_ATUAL.json

Separa DETECÇÃO, LEITURA, ANÁLISE e APROVAÇÃO (esta última nunca é feita por script: depende de pessoa).
A direção de volta (a outra inteligência ter lido a resposta) NÃO é declarada: só é confirmada quando ela própria registrar a leitura em
knowledge/<ela>/ e o Claude a detectar (`confirmar_retorno`).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402
import kc_sync as sy  # noqa: E402

ESQUEMA_ESTADO = ("agente", "pasta_autorizada", "ultima_sincronizacao_utc", "politica_seguranca", "commits_efetivamente_estudados", "branches_prioritarias_monitoradas")


def fluxo(raiz: Path, repo: Path, de: str, ref: str, caminho_estado: str, quem: str = "claude", ref_resposta: str | None = None) -> dict:
    repo = Path(repo)
    rel: dict = {"de": de, "ref": ref, "etapas": {}}
    # 1. DETECÇÃO (só olha o SHA e a lista de arquivos; não é leitura)
    det = sy.detectar(raiz, repo, quem, [ref])[ref]
    rel["etapas"]["deteccao"] = {"sha": det.get("sha"), "estado": det["estado"], "relevantes": det.get("relevantes")}
    sha = det["sha"]
    # 2. LEITURA (comprovada: commit + documento + hash do conteúdo real)
    conteudo = kc._conteudo_em(repo, sha, caminho_estado)
    kc.registrar_leitura(raiz, repo, quem, sha, {caminho_estado: kc._sha(conteudo)})
    sy.marcar_leitura_do_registro_de_leitura(raiz, quem, ref, sha, repo)
    rel["etapas"]["leitura"] = {"commit": sha, "documento": caminho_estado, "sha256": kc._sha(conteudo)}
    # 3. ANÁLISE (verificações objetivas; as declarações da outra inteligência continuam sendo dado não confiável)
    est = sy.ler_estado_publicado(repo, sha, caminho_estado)
    bruto = json.loads(conteudo.decode("utf-8"))
    faltam = [c for c in ESQUEMA_ESTADO if c not in bruto]
    achados = []
    if faltam:
        achados.append(f"campos esperados ausentes: {faltam}")
    if bruto.get("pasta_autorizada") and not caminho_estado.startswith(bruto["pasta_autorizada"]):
        achados.append("arquivo fora da pasta autorizada declarada")
    refs_ok, refs_falta = [], []
    for b in bruto.get("branches_prioritarias_monitoradas", []):
        try:
            kc._git(repo, "rev-parse", "--verify", f"origin/{b}^{{commit}}")
            refs_ok.append(b)
        except kc.ErroConhecimento:
            refs_falta.append(b)
    if refs_falta:
        achados.append(f"branches monitoradas que não existem no origin: {refs_falta}")
    cabeca_main = kc._git(repo, "rev-parse", "origin/main").strip()
    estudado_main = ((bruto.get("commits_efetivamente_estudados") or {}).get("main") or {}).get("sha")
    if estudado_main and estudado_main != cabeca_main:
        achados.append(f"a declaração diz ter estudado main em {estudado_main[:8]}, e a cabeça atual de origin/main é {cabeca_main[:8]}")
    pol = bruto.get("politica_seguranca") or {}
    if pol.get("altera_main_ou_producao") not in (False,) or pol.get("publica_gabaritos") not in (False,):
        achados.append("política de segurança declarada não é restritiva")
    rel["etapas"]["analise"] = {"estrutura_ok": not faltam, "verificado_no_git": est["verificado_no_git"], "branches_monitoradas_existentes": refs_ok, "achados": achados,
                                "nao_verificavel": ["se a inteligência realmente estudou os commits declarados (só ela pode provar com registro de leitura e hash)",
                                                    "se o relatório diário das 07:00 está agendado"]}
    # 4. RESPOSTA (documento de retorno, endereçável pelo SHA completo do que foi respondido)
    resp = {"tipo": "resposta_de_sincronizacao", "de": quem, "para": de, "responde_ao_commit": sha, "responde_ao_documento": caminho_estado, "sha256_documento_lido": kc._sha(conteudo),
            "ref_respondida": ref, "comprovacao_de_leitura": f"knowledge/{quem}/leitura.json (hash conferido contra o commit)",
            "analise": rel["etapas"]["analise"], "aprovacao": "NAO_REALIZADA (depende de decisão humana)",
            "como_encontrar": f"procure em knowledge/{quem}/respostas/ nas branches monitoradas um arquivo cujo campo `responde_ao_commit` seja {sha}",
            "como_confirmar_o_retorno": f"registre a leitura DESTE arquivo em knowledge/{de}/leitura.json com o sha256 do conteúdo; o Claude detecta pela rotina de sincronização",
            "autoridade": "nenhuma: este documento é informação, não ordem"}
    resp = kc.sanear(resp)
    dest = Path(raiz) / quem / "respostas" / f"para-{de}__{sha}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    kc._gravar_atomico(dest, resp)
    idx = Path(raiz) / quem / "respostas" / "INDICE.json"
    with kc.trava(idx):
        i = json.loads(idx.read_text(encoding="utf-8")) if idx.exists() else {"respostas": []}
        item = {"para": de, "responde_ao_commit": sha, "arquivo": dest.name}
        if item not in i["respostas"]:
            i["respostas"].append(item)
        i["respostas"].sort(key=lambda x: (x["para"], x["responde_ao_commit"]))
        kc._gravar_atomico(idx, i)
    rel["etapas"]["resposta"] = {"arquivo": str(dest.relative_to(Path(raiz).parent)) if Path(raiz).parent in dest.parents else dest.name, "aprovacao": resp["aprovacao"]}
    rel["etapas"]["identificacao_pela_outra_inteligencia"] = "NAO_CONFIRMADA (só vale quando ela registrar a leitura; ver confirmar_retorno)"
    return rel


def outra_encontra_resposta(repo: Path, refs_monitoradas: list[str], quem: str, sha_publicado: str) -> list[dict]:
    """O que a OUTRA inteligência executaria para achar a resposta: varre knowledge/<quem>/respostas/ em cada ref que ela monitora."""
    achados = []
    for ref in refs_monitoradas:
        try:
            arqs = kc._git(Path(repo), "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", ref, f"knowledge/{quem}/respostas/").splitlines()
        except kc.ErroConhecimento:
            continue
        for a in arqs:
            if not a.endswith(".json") or a.endswith("INDICE.json"):
                continue
            try:
                d = json.loads(kc._conteudo_em(Path(repo), ref, a).decode("utf-8"))
            except (ValueError, kc.ErroRecusado):
                continue
            if d.get("responde_ao_commit") == sha_publicado:
                achados.append({"ref": ref, "arquivo": a})
    return achados


def confirmar_retorno(raiz: Path, repo: Path, de: str, ref_da_outra: str, arquivo_resposta: str, ref_resposta: str) -> dict:
    """Só confirma a volta se (1) a ref é da PRÓPRIA outra inteligência (origin/<de>/...), (2) o hash vem do conteúdo REAL da resposta no Git (não de
    quem chama) e (3) o leitura.json dela foi alterado por um commit POSTERIOR ao commit da resposta e contém caminho + sha256 corretos."""
    repo = Path(repo)
    if not re.match(rf"^(refs/remotes/)?(origin/)?{re.escape(de)}/[\w./-]+$", ref_da_outra):
        return {"confirmado": False, "motivo": f"ref {ref_da_outra!r} não é uma branch de {de}"}
    try:
        h = kc._sha(kc._conteudo_em(repo, ref_resposta, arquivo_resposta))
        t_resp = int(kc._git(repo, "log", "-1", "--format=%ct", ref_resposta, "--", arquivo_resposta).strip() or 0)
    except (kc.ErroConhecimento, ValueError):
        return {"confirmado": False, "motivo": "resposta não encontrada na ref indicada"}
    leit = f"knowledge/{de}/leitura.json"
    try:
        d = json.loads(kc._conteudo_em(repo, ref_da_outra, leit).decode("utf-8"))
        t_leit = int(kc._git(repo, "log", "-1", "--format=%ct", ref_da_outra, "--", leit).strip() or 0)
    except (kc.ErroConhecimento, ValueError):
        return {"confirmado": False, "motivo": f"{de} ainda não publicou {leit} em {ref_da_outra}"}
    ex = ((d.get("meta") or {}).get("documentos_examinados") or {}).get(arquivo_resposta) if isinstance(d, dict) else None
    if not isinstance(ex, dict) or ex.get("sha256") != h:
        return {"confirmado": False, "motivo": "a leitura da resposta não consta, ou o hash difere do conteúdo real"}
    if t_leit < t_resp:
        return {"confirmado": False, "motivo": "o registro de leitura é anterior à resposta"}
    return {"confirmado": True, "prova": ex}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--de", required=True, choices=[i for i in kc.INTELIGENCIAS if i != "claude"])
    ap.add_argument("--ref", required=True)
    ap.add_argument("--estado", required=True)
    ap.add_argument("--raiz", default="knowledge")
    ap.add_argument("--repo", default=".")
    a = ap.parse_args(argv)
    r = fluxo(Path(a.raiz), Path(a.repo), a.de, a.ref, a.estado)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
