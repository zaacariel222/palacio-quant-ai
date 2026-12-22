"""Consolidação determinística das três branches (claude, manu, grok), somente leitura sobre o Git.

Separa, para cada documento: INDEXADO (a central o viu e conhece o hash) de LIDO (alguma inteligência registrou leitura):
  lido_por[<ia>] = "comprovada" (registro com sha256 que confere com o conteúdo no commit citado) | "declarada" (cita o arquivo sem hash) | "nao_registrada".
Nunca altera o que outra inteligência publicou: escreve só em `knowledge/claude/central/` (saída própria) via `gravar`.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402
import kc_sync as sy  # noqa: E402


def _json(repo: Path, ref: str, caminho: str):
    try:
        d = json.loads(kc._conteudo_em(repo, ref, caminho).decode("utf-8"))
    except (kc.ErroConhecimento, ValueError, UnicodeDecodeError):
        return None
    return d if isinstance(d, dict) else None


def _arquivos(repo: Path, ref: str, pasta: str) -> list[str]:
    try:
        return [l for l in kc._git(repo, "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", ref, pasta).splitlines() if l.endswith((".json", ".md"))]
    except kc.ErroConhecimento:
        return []


def _dict(x) -> dict:
    return x if isinstance(x, dict) else {}


def _hex40(x) -> bool:
    return isinstance(x, str) and re.fullmatch(r"[0-9a-f]{40}", x) is not None


def leituras_declaradas(repo: Path, ref: str, ia: str) -> dict:
    """O que `ia` registrou ter lido: {caminho: {'sha256': str|None, 'commit': str|None}}. Aceita o formato do kc (meta.documentos_examinados) e o do Grok.
    Qualquer campo com tipo inesperado é ignorado (nunca derruba a consolidação)."""
    d = _json(repo, ref, f"knowledge/{ia}/leitura.json") or {}
    out = {}
    for c, i in _dict(_dict(d.get("meta")).get("documentos_examinados")).items():
        if isinstance(c, str) and isinstance(i, dict):
            out[c] = {"sha256": i.get("sha256") if isinstance(i.get("sha256"), str) else None, "commit": i.get("commit") if _hex40(i.get("commit")) else None}
    for chave in ("arquivos_lidos", "arquivos_examinados"):
        lista = d.get(chave)
        for c in lista if isinstance(lista, list) else []:
            if isinstance(c, str):
                out.setdefault(c, {"sha256": None, "commit": None})
    return out


def _ultimos_shas(repo: Path, ref: str, ia: str) -> dict:
    """SHAs que a inteligência DECLARA ter estudado ({ramo: [sha]}). Declaração NÃO é prova: ver `_comprovados`."""
    d = _json(repo, ref, f"knowledge/{ia}/leitura.json") or {}
    r = {}
    for ramo, v in _dict(d.get("commits_estudados")).items():
        if isinstance(ramo, str):
            r[ramo] = [s for s in (v if isinstance(v, list) else [v]) if _hex40(s)]
    return r


def _comprovados(repo: Path, ref: str, ia: str, ramos: list[str]) -> dict:
    """Leituras COMPROVADAS: documento com sha256 igual ao blob do commit citado (que existe). Cada commit é atribuído às branches `origin/<ramo>` das quais é ancestral."""
    out: dict[str, list[str]] = {}
    for c, i in leituras_declaradas(repo, ref, ia).items():
        if not (i["commit"] and i["sha256"]):
            continue
        try:
            if kc._sha(kc._conteudo_em(repo, i["commit"], c)) != i["sha256"]:
                continue
        except kc.ErroConhecimento:
            continue
        for ramo in ramos:
            try:
                kc._git(repo, "merge-base", "--is-ancestor", i["commit"], f"origin/{ramo}")
            except kc.ErroConhecimento:
                continue
            if i["commit"] not in out.setdefault(ramo, []):
                out[ramo].append(i["commit"])
    return out


def _estudos(repo: Path, h: str, ia: str, refs: dict) -> tuple[dict, dict]:
    """(comprovados, declarados_sem_prova) por ramo. Comprovado = documento com hash que confere no commit citado; no registro do próprio Claude também vale
    `ultimo_commit_lido` (gravado só pelo modo estrito: commit ancestral + hash igual). Declarar um SHA, sozinho, NUNCA prova leitura."""
    decl = _ultimos_shas(repo, h, ia)
    ramos = sorted({r.replace("origin/", "") for r in refs.values()} | set(decl))
    comp = {k: list(v) for k, v in _comprovados(repo, h, ia, ramos).items()}
    if ia == "claude":
        sinc = _json(repo, h, f"knowledge/{ia}/sincronizacao.json") or {}
        for ref_l, s in _dict(sinc.get("ultimo_commit_lido")).items():
            if isinstance(ref_l, str) and _hex40(s):
                comp.setdefault(ref_l.replace("origin/", ""), []).append(s)
    sem_prova = {r: [s for s in v if s not in comp.get(r, [])] for r, v in decl.items()}
    return comp, {r: v for r, v in sem_prova.items() if v}


def _ancestral(repo: Path, s: str, ramo: str) -> bool:
    try:
        kc._git(repo, "merge-base", "--is-ancestor", s, f"origin/{ramo}")
        return True
    except kc.ErroConhecimento:
        return False


def _titulos(repo: Path, ref: str, ia: str) -> list[str]:
    out = []
    for c in _arquivos(repo, ref, f"knowledge/{ia}/pesquisas/"):
        d = _json(repo, ref, c) if c.endswith(".json") else None
        if not isinstance(d, dict):
            continue
        lst = d.get("pesquisas") or d.get("pesquisas_realizadas")
        for p in lst if isinstance(lst, list) else []:
            out.append(str(p.get("titulo", "")) if isinstance(p, dict) else str(p))
    return [t for t in out if t]


def _tokens(s: str) -> set:
    return {w for w in re.findall(r"\w{4,}", s.lower())}


def consolidar(repo: Path, refs: dict[str, str], raiz: Path | None = None, agora: str | None = None) -> dict:
    """refs = {'claude': 'origin/claude/knowledge', 'manu': 'origin/manu/knowledge', 'grok': 'origin/grok/knowledge'}."""
    repo = Path(repo)
    saida = {"gerado_em_utc": agora or kc.agora_utc(), "participantes": {}, "documentos": {}, "divergencias": [], "duplicados": [], "missoes_incompletas": [], "desatualizadas": [],
             "regra": "INDEXADO != LIDO: a central só indexa; leitura exige registro do próprio participante (comprovada = sha256 confere)."}
    heads = {}
    for ia, ref in refs.items():
        try:
            heads[ia] = kc._git(repo, "rev-parse", "--verify", ref + "^{commit}").strip()
        except kc.ErroConhecimento as e:
            saida["participantes"][ia] = {"ref": ref, "erro": str(e)[:100]}
            saida["divergencias"].append({"tipo": "ref_ausente", "participante": ia, "detalhe": ref})
    declaradas = {ia: leituras_declaradas(repo, refs[ia], ia) for ia in heads}
    for ia, h in heads.items():
      try:
          arquivos = _arquivos(repo, h, f"knowledge/{ia}/")
          saida["participantes"][ia] = {"ref": refs[ia], "head": h, "documentos_publicados": len(arquivos), "commit_data": kc._git(repo, "log", "-1", "--format=%cI", h).strip(),
                                        "declara_ter_estudado_sem_prova": _estudos(repo, h, ia, refs)[1]}
          for a in arquivos:
              conteudo = kc._conteudo_em(repo, h, a)
              hsh = kc._sha(conteudo)
              reg = {"autor": ia, "head": h, "sha256": hsh, "classe": sy.classificar(a), "indexado": True, "lido_por": {}}
              for outra in heads:
                  if outra == ia:
                      continue
                  dec = declaradas[outra].get(a)
                  if not dec:
                      reg["lido_por"][outra] = "nao_registrada"
                  elif dec["sha256"] is None:
                      reg["lido_por"][outra] = "declarada"
                  elif dec["sha256"] == hsh:
                      ok_commit = bool(dec["commit"])
                      if ok_commit:
                          try:
                              kc._git(repo, "cat-file", "-e", dec["commit"] + "^{commit}")
                          except kc.ErroConhecimento:
                              ok_commit = False
                      reg["lido_por"][outra] = "comprovada" if ok_commit else "hash_confere_sem_commit_valido"
                  else:
                      reg["lido_por"][outra] = "desatualizada"          # leu uma versão anterior: o arquivo mudou depois
              saida["documentos"][a] = reg
      except Exception as e:                                   # JSON hostil de UM participante nunca derruba a consolidação dos outros
        saida["divergencias"].append({"tipo": "documento_malformado", "participante": ia, "detalhe": f"{type(e).__name__}: {str(e)[:100]}"})
    # defasagem e informação desatualizada
    for ia, h in heads.items():
        for outra, info in saida["participantes"].items():
            if outra == ia or "head" not in info:
                continue
            ramo_alvo = refs[outra].replace("origin/", "")
            estudados = [s for s in _estudos(repo, h, ia, refs)[0].get(ramo_alvo, []) if _ancestral(repo, s, ramo_alvo)]
            if estudados:
                ultimo = estudados[-1]
                try:
                    atraso = int(kc._git(repo, "rev-list", "--count", f"{ultimo}..{info['head']}").strip())
                except kc.ErroConhecimento:
                    atraso = None
                if atraso:
                    saida["desatualizadas"].append({"quem": ia, "sobre": outra, "ultimo_estudado": ultimo, "head_atual": info["head"], "commits_a_frente": atraso})
    # divergências verificáveis: SHA declarado que não existe
    for ia, h in heads.items():
        for ramo, shas in _ultimos_shas(repo, h, ia).items():
            for s in shas:
                try:
                    kc._git(repo, "cat-file", "-e", s + "^{commit}")
                except kc.ErroConhecimento:
                    saida["divergencias"].append({"tipo": "sha_inexistente", "participante": ia, "detalhe": f"{ramo}:{s[:12]}"})
    # trabalho duplicado: títulos de pesquisa muito parecidos entre participantes diferentes
    t = {ia: _titulos(repo, h, ia) for ia, h in heads.items()}
    ias = sorted(t)
    for i, a in enumerate(ias):
        for b in ias[i + 1:]:
            for x in t[a]:
                for y in t[b]:
                    ta, tb = _tokens(x), _tokens(y)
                    if ta and tb and len(ta & tb) / len(ta | tb) >= 0.5:
                        saida["duplicados"].append({"entre": [a, b], "titulos": [x[:90], y[:90]], "similaridade": round(len(ta & tb) / len(ta | tb), 2)})
    # missões incompletas declaradas pelos próprios participantes
    for ia, h in heads.items():
        for c in _arquivos(repo, h, f"knowledge/{ia}/pesquisas/"):
            d = _json(repo, h, c) if c.endswith(".json") else None
            if isinstance(d, dict):
                pend = d.get("pendentes")
                for p in pend if isinstance(pend, list) else []:
                    saida["missoes_incompletas"].append({"participante": ia, "item": str(p)[:140]})
                pesq = d.get("pesquisas")
                for p in pesq if isinstance(pesq, list) else []:
                    if isinstance(p, dict) and not str(p.get("status", "CONCLUIDA")).startswith("CONCLUIDA"):
                        saida["missoes_incompletas"].append({"participante": ia, "item": f"{p.get('id', '?')}: {p.get('status')}"})
    nao_lidos = sorted(a for a, r in saida["documentos"].items() if r["classe"] != "saida_gerada" and any(v in ("nao_registrada", "desatualizada") for v in r["lido_por"].values()))
    saida["resumo"] = {"documentos_indexados": len(saida["documentos"]), "com_leitura_pendente_de_alguem": len(nao_lidos), "divergencias": len(saida["divergencias"]),
                       "desatualizadas": len(saida["desatualizadas"]), "duplicados": len(saida["duplicados"]), "missoes_incompletas": len(saida["missoes_incompletas"])}
    return saida


def atualizacao_para(repo: Path, para: str, refs: dict[str, str], consolidado: dict | None = None) -> dict:
    """Documento de novidades para quem só funciona sob demanda: apenas o que mudou desde a ÚLTIMA leitura confirmada por `para`
    (confirmada = SHA existente e ancestral da branch citada). Sem leitura confirmada de uma branch, diz isso e lista só o essencial."""
    repo = Path(repo)
    refs_ = dict(refs)
    cons = consolidado or consolidar(repo, refs_)
    comp, decl = _estudos(repo, cons["participantes"][para]["head"], para, refs_) if "head" in cons["participantes"].get(para, {}) else ({}, {})
    novidades = {}
    for ia, ref in refs_.items():
        if ia == para or "head" not in cons["participantes"].get(ia, {}):
            continue
        head = cons["participantes"][ia]["head"]
        ramo = ref.replace("origin/", "")
        confirmado = next((s for s in reversed(comp.get(ramo, [])) if _ancestral(repo, s, ramo)), None)
        declarado = None if confirmado else next((s for s in reversed(decl.get(ramo, [])) if _ancestral(repo, s, ramo)), None)
        base, tipo_base = confirmado or declarado, ("comprovada" if confirmado else ("declarada_sem_prova" if declarado else "nenhuma"))
        if confirmado == head:
            novidades[ia] = {"estado": "SEM_NOVIDADE", "head": head, "base": tipo_base}
            continue
        arqs = ([l for l in kc._git(repo, "-c", "core.quotepath=off", "diff", "--name-only", f"{base}..{head}").splitlines() if l] if base else sy._primeira_vez(repo, ref, head))
        rel = [a for a in arqs if sy.classificar(a) == "relevante" and a.startswith(sy.PREFIXOS_LEITURA)]
        estado = "NOVIDADES" if rel else ("DECLARADO_EM_DIA_NAO_COMPROVADO" if declarado == head else "SO_ROTINA")
        novidades[ia] = {"estado": estado, "base": tipo_base, "ultima_leitura_confirmada": confirmado, "ultimo_declarado_sem_prova": declarado, "head": head,
                         "commits_a_frente": int(kc._git(repo, "rev-list", "--count", f"{base}..{head}").strip()) if base else None,
                         "ler_nesta_ordem": sorted(rel)[:60], "omitidos_por_serem_rotina_ou_gerados": len(arqs) - len(rel)}
    outras = {}
    for ramo, shas in decl.items():                      # branches que ele declara ter estudado e que não são as 3 de conhecimento
        if ramo in {r.replace("origin/", "") for r in refs_.values()}:
            continue
        try:
            cab = kc._git(repo, "rev-parse", "--verify", f"origin/{ramo}^{{commit}}").strip()
            atraso = int(kc._git(repo, "rev-list", "--count", f"{shas[-1]}..{cab}").strip()) if _ancestral(repo, shas[-1], ramo) else None
        except kc.ErroConhecimento:
            continue
        outras[ramo] = {"declarado_sem_prova": shas[-1], "head": cab, "commits_a_frente": atraso}
    objs = [d for d in cons.get("divergencias", [])]
    return {"para": para, "gerado_em_utc": cons["gerado_em_utc"], "novidades": novidades, "outras_branches_declaradas": outras, "divergencias_a_conhecer": objs,
            "aviso": "Este arquivo é preparado pelo Claude e só é consumido quando o destinatário for acionado. Publicá-lo no GitHub NÃO significa que o destinatário trabalhou: só o registro de leitura dele (SHA + hash) prova leitura.",
            "como_responder": f"Registre a leitura em knowledge/{para}/leitura.json (SHAs completos + sha256 por documento) e publique só em {refs_[para].replace('origin/', '')}."}


def gravar(raiz: Path, nome: str, obj: dict) -> Path:
    dest = Path(raiz) / "claude" / "central" / nome
    dest.parent.mkdir(parents=True, exist_ok=True)
    kc._gravar_atomico(dest, kc.sanear(obj))
    return dest


# ---- memória canônica e detecção de memória desatualizada ---------------------------------------------------------------
def memoria_canonica(repo: Path, refs: dict[str, str], cons: dict | None = None) -> dict:
    """Fonte canônica de cada participante = a ref dele no Git. Para cada um: ÚLTIMO PUBLICADO (head real) e, para cada outro, ÚLTIMO EFETIVAMENTE
    ESTUDADO (SHA do registro de leitura dele que existe e é ancestral da branch citada) e quantos commits ficaram para trás."""
    repo = Path(repo)
    cons = cons or consolidar(repo, refs)
    out = {}
    for ia, info in cons["participantes"].items():
        if "head" not in info:
            out[ia] = {"fonte_canonica": refs[ia], "erro": info.get("erro")}
            continue
        est = _json(repo, info["head"], f"knowledge/{ia}/ESTADO_ATUAL.json") or {}
        decl = {str(k): (v.get("sha") if isinstance(v, dict) else v) for k, v in _dict(est.get("commits_efetivamente_estudados")).items()}
        lido = {}
        comp, sem_prova = _estudos(repo, info["head"], ia, refs)
        for ramo, shas in comp.items():
            ok = [s for s in shas if _ancestral(repo, s, ramo)]
            if ok:
                alvo = next((i for i, r in refs.items() if r == f"origin/{ramo}"), None)
                head_alvo = cons["participantes"].get(alvo, {}).get("head") if alvo else None
                try:
                    cab = head_alvo or kc._git(repo, "rev-parse", "--verify", f"origin/{ramo}^{{commit}}").strip()
                    atraso = int(kc._git(repo, "rev-list", "--count", f"{ok[-1]}..{cab}").strip())
                except kc.ErroConhecimento:
                    atraso = None
                lido[ramo] = {"ultimo_estudado": ok[-1], "commits_de_atraso": atraso, "desatualizado": bool(atraso)}
        out[ia] = {"fonte_canonica": refs[ia], "ultimo_publicado": info["head"], "publicado_em": info["commit_data"], "ultimo_efetivamente_estudado": lido,
                   "estado_atual_declara": decl, "declarado_sem_prova": sem_prova, "memoria_desatualizada": [r for r, v in lido.items() if v["desatualizado"]]}
    return {"gerado_em_utc": cons["gerado_em_utc"], "participantes": out,
            "como_usar": "Cada participante lê a própria entrada aqui: `ultimo_publicado` (o que a branch tem agora) e `ultimo_efetivamente_estudado` (o que o registro de leitura comprova). "
                         "Qualquer SHA escrito à mão em um ESTADO_ATUAL.md é um instantâneo datado, nunca a fonte canônica."}


def renderizar_estado_md(mem: dict) -> str:
    L = ["# ESTADO ATUAL (gerado; não edite à mão)", "", f"Gerado em {mem['gerado_em_utc']} a partir do Git. Fonte canônica de cada participante: a branch dele. "
         "SHAs citados em documentos antigos são instantâneos datados e ficam preservados em `knowledge/historico/`.", ""]
    for ia, v in sorted(mem["participantes"].items()):
        L.append(f"## {ia}")
        if "ultimo_publicado" not in v:
            L += [f"- fonte: `{v['fonte_canonica']}`: INDISPONÍVEL ({v.get('erro')})", ""]
            continue
        L += [f"- fonte canônica: `{v['fonte_canonica']}`", f"- último publicado: `{v['ultimo_publicado']}` ({v['publicado_em']})"]
        for ramo, e in sorted(v["ultimo_efetivamente_estudado"].items()):
            L.append(f"- último efetivamente estudado em `{ramo}`: `{e['ultimo_estudado']}`" + (f" — DESATUALIZADO ({e['commits_de_atraso']} commit(s) à frente)" if e["desatualizado"] else " — em dia"))
        if not v["ultimo_efetivamente_estudado"]:
            L.append("- nenhum estudo de outra branch comprovável pelo registro de leitura")
        L.append("")
    return "\n".join(L)


def arquivar_e_regravar_estado(raiz: Path, mem: dict) -> dict:
    """Preserva o ESTADO_ATUAL.md anterior em knowledge/historico/ (nunca sobrescreve evidência) e grava o gerado."""
    raiz = Path(raiz)
    atual = raiz / "ESTADO_ATUAL.md"
    arq = None
    if atual.exists():
        hist = raiz / "historico"
        hist.mkdir(parents=True, exist_ok=True)
        sha = kc._sha(atual.read_bytes())[:12]
        arq = hist / f"ESTADO_ATUAL_{sha}.md"
        if not arq.exists():
            arq.write_bytes(atual.read_bytes())
    atual.write_text(renderizar_estado_md(mem) + "\n", encoding="utf-8", newline="\n")
    pj = raiz / "claude" / "ESTADO_ATUAL.json"
    if pj.exists():                                       # o JSON próprio também nunca é sobrescrito sem guardar a versão anterior
        hist = raiz / "historico"
        hist.mkdir(parents=True, exist_ok=True)
        cp = hist / f"ESTADO_ATUAL_claude_{kc._sha(pj.read_bytes())[:12]}.json"
        if not cp.exists():
            cp.write_bytes(pj.read_bytes())
    return {"arquivado_em": str(arq) if arq else None}


def estado_json(mem: dict, ia: str = "claude") -> dict:
    """ESTADO_ATUAL.json da própria inteligência, GERADO a partir do Git (nenhum horário ou SHA digitado à mão).
    `gerado_em_utc` é o relógio no momento da geração, sempre anterior ao commit que o publica (o horário nunca fica no futuro)."""
    v = mem["participantes"][ia]
    return {"agente": "Claude Code", "papel": "Engenharia (executor) do Palácio Quant AI", "branch_autorizada": "claude/knowledge", "pasta_autorizada": "knowledge/claude/",
            "gerado_em_utc": mem["gerado_em_utc"], "fonte_canonica": v.get("fonte_canonica"), "ultimo_publicado_antes_desta_geracao": v.get("ultimo_publicado"),
            "ultimo_efetivamente_estudado": {r: e["ultimo_estudado"] for r, e in v.get("ultimo_efetivamente_estudado", {}).items()},
            "memoria_desatualizada_em": v.get("memoria_desatualizada", []),
            "recibos": "knowledge/claude/recibos/", "respostas": "knowledge/claude/respostas/", "central": "knowledge/claude/central/",
            "como_responder": "Registre em knowledge/<sua pasta>/leitura.json o arquivo lido (caminho + sha256 do conteúdo + SHA completo do commit). Só isso comprova leitura.",
            "codigo_da_central": "branch claude/m11-central-conhecimento e claude/integracao-m9-m10-m11 (tools/conhecimento/)",
            "politica_seguranca": {"apenas_informacoes_publicas": True, "publica_gabaritos": False, "altera_main_ou_producao": False, "altera_branches_terceiros": False},
            "monitoramento_recorrente": False,
            "nota": "Detectar não é ler; publicar não é ler. Só consta como lido o que tem hash conferido contra o commit. Volta Claude→Manu: ver knowledge/manu/leitura.json (registro dela) e os recibos."}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--raiz", default="knowledge")
    ap.add_argument("--claude", default="origin/claude/knowledge")
    ap.add_argument("--manu", default="origin/manu/knowledge")
    ap.add_argument("--grok", default="origin/grok/knowledge")
    ap.add_argument("--regravar-estado", action="store_true", help="arquiva o ESTADO_ATUAL.md anterior e grava o gerado")
    ap.add_argument("--atualizacao-para", choices=("grok", "manu"))
    a = ap.parse_args(argv)
    refs = {"claude": a.claude, "manu": a.manu, "grok": a.grok}
    c = consolidar(Path(a.repo), refs)
    gravar(Path(a.raiz), "CENTRAL.json", c)
    mem = memoria_canonica(Path(a.repo), refs, c)
    gravar(Path(a.raiz), "MEMORIA_CANONICA.json", mem)
    if a.regravar_estado:
        arquivar_e_regravar_estado(Path(a.raiz), mem)
        kc._gravar_atomico(Path(a.raiz) / "claude" / "ESTADO_ATUAL.json", kc.sanear(estado_json(mem)))
    print(json.dumps(c["resumo"], ensure_ascii=False))
    if a.atualizacao_para:
        u = atualizacao_para(Path(a.repo), a.atualizacao_para, refs, c)
        sha = u["novidades"].get("claude", {}).get("head", "x")[:12]
        print(gravar(Path(a.raiz), f"ATUALIZACAO_PARA_{a.atualizacao_para.upper()}.json", u))
    return 0


if __name__ == "__main__":
    sys.exit(main())
