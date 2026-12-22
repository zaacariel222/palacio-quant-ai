"""Sincronização incremental por SHA entre as três inteligências (Claude Code, Grok, Manu), somente leitura sobre o Git.

* Cada inteligência tem registro INDEPENDENTE em knowledge/<inteligencia>/sincronizacao.json, escrito só por ela:
  último commit DETECTADO, LIDO e VALIDADO, última PUBLICAÇÃO, pendências, divergências e falhas.
  "Detectado" nunca vira "lido": a leitura só é registrada por `kc.registrar_leitura` (commit + documento + hash reais).
* Incremental: só reprocessa o que mudou desde o SHA já detectado; histórico reescrito (SHA antigo não é ancestral) vira divergência.
* Relevância: alteração de automação/índices gerados ou apenas documentação de rotina NÃO dispara nada; marcador [skip-sync] e saídas
  geradas são ignorados, o que impede ciclos entre as três inteligências.
* Nada é lido por checkout: `git ls-tree`/`git show` sobre a referência; nenhuma ref de outra inteligência é alterada.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402

# Saídas geradas pela própria automação: nunca disparam nova sincronização (anti-recursão).
SAIDAS_GERADAS = (re.compile(r"^knowledge/[^/]+/sincronizacao\.json$"), re.compile(r"^knowledge/(sincronizacao|estado_atual)\.json$"),
                  re.compile(r"^knowledge/ESTADO_ATUAL\.md$"), re.compile(r"^knowledge/historico/"), re.compile(r"^knowledge/banco/(indice|etapas)\.json$"))
RELEVANTES = (re.compile(r"^docs/(homologacao|finalizacao|auditoria|fase)"), re.compile(r"^research/"), re.compile(r"^src/"), re.compile(r"^config/"),
              re.compile(r"^tests/"), re.compile(r"^\.github/workflows/"), re.compile(r"^knowledge/(manu|grok|claude)/(relatorios|pesquisas|hipoteses|biblioteca|exercicios|auditorias)/"),
              re.compile(r"^knowledge/[^/]+/ESTADO_ATUAL\.json$"),
              re.compile(r"^knowledge/[^/]+/(leitura\.json|recibos/|respostas/)"))
MARCADOR_SKIP = "[skip-sync]"
PREFIXOS_LEITURA = ("knowledge/", "docs/", "research/homologacao/")
INICIAL = {"ultimo_commit_detectado": {}, "ultimo_commit_lido": {}, "ultimo_commit_validado": {}, "ultima_publicacao": None, "pendencias": [], "divergencias": [],
           "falhas_de_sincronizacao": [], "ultima_execucao": None}


def classificar(caminho: str) -> str:
    if any(p.search(caminho) for p in SAIDAS_GERADAS):
        return "saida_gerada"
    if any(p.search(caminho) for p in RELEVANTES):
        return "relevante"
    return "documentacao_rotina"


def _arq(raiz: Path, inteligencia: str) -> Path:
    if inteligencia not in kc.INTELIGENCIAS:
        raise kc.ErroRecusado(f"inteligência desconhecida: {inteligencia}")
    return Path(raiz) / inteligencia / "sincronizacao.json"


def carregar(raiz: Path, inteligencia: str) -> dict:
    a = _arq(raiz, inteligencia)
    if not a.exists():
        return json.loads(json.dumps(INICIAL))
    try:
        d = json.loads(a.read_text(encoding="utf-8"))
    except ValueError as e:
        raise kc.ErroCorrompido(f"registro de {inteligencia} ilegível: {e}") from e
    return {**json.loads(json.dumps(INICIAL)), **d}


def _salvar(raiz: Path, inteligencia: str, d: dict) -> None:
    a = _arq(raiz, inteligencia)
    a.parent.mkdir(parents=True, exist_ok=True)
    with kc.trava(a):
        kc._gravar_atomico(a, d)


def _e_ancestral(repo: Path, velho: str, novo: str) -> bool:
    import subprocess
    return subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", velho, novo], capture_output=True).returncode == 0


def _primeira_vez(repo: Path, ref: str, novo: str) -> list[str]:
    """Primeira detecção de uma ref: só o que ela acrescenta em relação à linha de base (origin/main ou main); sem base, a árvore inteira."""
    for base in ("origin/main", "main"):
        if base == ref:
            continue
        try:
            kc._git(repo, "rev-parse", "--verify", base + "^{commit}")
            return [l for l in kc._git(repo, "-c", "core.quotepath=off", "diff", "--name-only", f"{base}...{novo}").splitlines() if l]
        except kc.ErroConhecimento:
            continue
    return [l for l in kc._git(repo, "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", novo).splitlines()]


def detectar(raiz: Path, repo: Path, inteligencia: str, refs: list[str], agora: str | None = None) -> dict:
    """Atualiza SÓ o registro de `inteligencia`. Devolve o que mudou por ref (incremental) e o que é relevante."""
    repo = Path(repo)
    d = carregar(raiz, inteligencia)
    saida = {}
    for ref in refs:
        try:
            novo = kc._git(repo, "rev-parse", "--verify", ref + "^{commit}").strip()
        except kc.ErroConhecimento as e:
            d["falhas_de_sincronizacao"].append({"ref": ref, "erro": str(e)[:160], "em": agora or kc.agora_utc()})
            saida[ref] = {"estado": "FALHA"}
            continue
        velho = d["ultimo_commit_detectado"].get(ref)
        if velho == novo:
            saida[ref] = {"estado": "SEM_MUDANCA", "sha": novo}
            continue
        arquivos, estado = [], "NOVO"
        if velho is None:
            arquivos = _primeira_vez(repo, ref, novo)
        elif _e_ancestral(repo, velho, novo):
            arquivos = [l.split("\t")[-1] for l in kc._git(repo, "-c", "core.quotepath=off", "diff", "--name-status", f"{velho}..{novo}").splitlines()]
            estado = "AVANCOU"
            msgs = kc._git(repo, "log", "--format=%s", f"{velho}..{novo}")
            # [skip-sync] só vale para saídas geradas: nunca esconde mudança relevante (qualquer autor poderia escrever o marcador)
            if msgs.strip() and all(MARCADOR_SKIP in m for m in msgs.splitlines() if m) and not any(classificar(a) == "relevante" for a in arquivos):
                estado = "IGNORADO_SKIP_SYNC"
                arquivos = []
        else:
            estado = "HISTORIA_REESCRITA"
            d["divergencias"].append({"ref": ref, "de": velho, "para": novo, "motivo": "o SHA anterior não é ancestral (force-push ou troca de base)", "em": agora or kc.agora_utc()})
            arquivos = [l for l in kc._git(repo, "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", novo).splitlines()]
        dono = ref.replace("origin/", "").split("/")[0]                          # quem tem direito de escrever nesta branch
        alheios = sorted(a for a in arquivos if a.startswith("knowledge/") and len(a.split("/")) > 2 and a.split("/")[1] in kc.INTELIGENCIAS and a.split("/")[1] != dono) if dono in kc.INTELIGENCIAS else []
        if alheios:                                                              # ninguém escreve silenciosamente na pasta de outra inteligência
            d["divergencias"].append({"ref": ref, "tipo": "escrita_em_pasta_alheia", "arquivos": alheios[:20], "em": agora or kc.agora_utc()})
        if dono == inteligencia or dono not in kc.INTELIGENCIAS:                  # a pasta própria nunca é pendência (branch própria ou branch neutra como main)
            arquivos = [a for a in arquivos if not a.startswith(f"knowledge/{inteligencia}/")]
        cls = {c: [a for a in arquivos if classificar(a) == c] for c in ("relevante", "documentacao_rotina", "saida_gerada")}
        saida[ref] = {"estado": estado, "sha": novo, "relevantes": sorted(cls["relevante"]), "rotina": len(cls["documentacao_rotina"]), "geradas_ignoradas": len(cls["saida_gerada"]),
                      "dispara_leitura": bool(cls["relevante"])}
        d["ultimo_commit_detectado"][ref] = novo                      # detectado != lido
        for c in cls["relevante"]:
            if not c.startswith(PREFIXOS_LEITURA):          # código/testes: contados, não viram item de leitura documento a documento
                continue
            item = {"ref": ref, "caminho": c, "sha_commit": novo}
            if item not in d["pendencias"]:
                d["pendencias"].append(item)
        d.setdefault("codigo_alterado_por_ref", {})[ref] = {"arquivos_de_codigo_ou_teste": sum(1 for c in cls["relevante"] if not c.startswith(PREFIXOS_LEITURA)), "sha": novo}
    d["pendencias"].sort(key=lambda x: (x["ref"], x["caminho"]))
    d["ultima_execucao"] = agora or kc.agora_utc()
    _salvar(raiz, inteligencia, d)
    return saida


def marcar_leitura_do_registro_de_leitura(raiz: Path, inteligencia: str, ref: str, commit: str | None = None, repo: Path | None = None) -> dict:
    """Copia para o registro de sincronização o que `kc.registrar_leitura` JÁ comprovou. Com `commit` (SHA completo) e `repo`: só vale se o commit é
    ancestral de `ref`, e só retira a pendência cujo sha256 examinado é IGUAL ao do blob atual da ref (documento que mudou depois continua pendente).
    `commit` e `repo` são obrigatórios. Não existe atalho para marcar como lido."""
    if repo is None or not commit:
        raise kc.ErroRecusado("marcar leitura exige `commit` (SHA completo) e `repo`: o modo legado retirava pendência de documento alterado e foi removido")
    leit = Path(raiz) / inteligencia / "leitura.json"
    d = carregar(raiz, inteligencia)
    if not leit.exists():
        return {"retiradas": 0}
    meta = json.loads(leit.read_text(encoding="utf-8")).get("meta", {})
    exam = meta.get("documentos_examinados", {})
    if True:
        if not re.fullmatch(r"[0-9a-f]{40}", commit or "") or not _e_ancestral(Path(repo), commit, ref):
            raise kc.ErroRecusado(f"o commit {commit[:12]} não pertence à ref {ref}")
        if not any(isinstance(i, dict) and i.get("commit") == commit for i in exam.values()):
            raise kc.ErroRecusado("nenhum documento examinado no registro de leitura consta com esse commit: não há leitura comprovada dele")
        iguais = set()
        for p, i in exam.items():
            try:
                if kc._sha(kc._conteudo_em(Path(repo), ref, p)) == i.get("sha256"):
                    iguais.add(p)
            except kc.ErroConhecimento:
                continue
        antes = len(d["pendencias"])
        d["pendencias"] = [p for p in d["pendencias"] if not (p["ref"] == ref and p["caminho"] in iguais)]
        d["ultimo_commit_lido"][ref] = commit
        _salvar(raiz, inteligencia, d)
        return {"retiradas": antes - len(d["pendencias"])}


def registrar_validacao(raiz: Path, inteligencia: str, ref: str, commit: str, evidencia: str) -> None:
    if len(evidencia.strip()) < 8:
        raise kc.ErroRecusado("validação sem evidência")
    d = carregar(raiz, inteligencia)
    if d["ultimo_commit_lido"].get(ref) != commit:
        raise kc.ErroRecusado("só se valida o commit que consta como lido")
    d["ultimo_commit_validado"][ref] = commit
    _salvar(raiz, inteligencia, d)


def registrar_publicacao(raiz: Path, inteligencia: str, repo: Path, ref: str) -> dict:
    sha = kc._git(Path(repo), "rev-parse", "--verify", ref + "^{commit}").strip()
    d = carregar(raiz, inteligencia)
    d["ultima_publicacao"] = {"ref": ref, "sha": sha}
    _salvar(raiz, inteligencia, d)
    return d["ultima_publicacao"]


# ---- adaptador do arquivo de estado publicado pela própria inteligência -------------------------------------------------
def ler_estado_publicado(repo: Path, ref: str, caminho: str) -> dict:
    """Lê `knowledge/<x>/ESTADO_ATUAL.json` de uma ref (dado NÃO confiável). Devolve as declarações e o que foi possível VERIFICAR no Git
    (existência dos SHAs citados). Nada é executado; ordens e campos de autoridade são ignorados."""
    texto = kc._conteudo_em(Path(repo), ref, caminho).decode("utf-8")
    if kc.achar_segredos(texto):
        raise kc.ErroRecusado("segredo, e-mail ou IP no arquivo de estado")
    d = json.loads(texto)
    verificacao = {}
    for nome, info in (d.get("commits_efetivamente_estudados") or {}).items():
        sha = (info or {}).get("sha", "")
        try:
            kc._git(Path(repo), "cat-file", "-e", sha + "^{commit}")
            verificacao[nome] = {"sha_existe": True}
        except kc.ErroConhecimento:
            verificacao[nome] = {"sha_existe": False}
    return {"declarado": {k: d.get(k) for k in ("agente", "pasta_autorizada", "ultima_sincronizacao_utc", "status_teste_inicial", "commits_efetivamente_estudados", "branches_prioritarias_monitoradas")},
            "verificado_no_git": verificacao, "autoridade": "nenhuma (declaração externa; 'estudado' continua NÃO COMPROVADO sem registro de leitura com hash)"}


# ---- reconstrução após perda do banco local ----------------------------------------------------------------------------
def reconstruir(raiz: Path, repo: Path, refs: list[str]) -> dict:
    """Reconstrói os registros de sincronização e o índice de documentos a partir do GitHub (refs fetchadas). O que só existia no banco local e
    nunca foi publicado NÃO é recuperável: é declarado como perdido, nunca inventado."""
    resumo = {"refs": {}, "documentos_indexados": 0}
    for ref in refs:
        try:
            sha = kc._git(Path(repo), "rev-parse", "--verify", ref + "^{commit}").strip()
        except kc.ErroConhecimento as e:
            resumo["refs"][ref] = {"erro": str(e)[:120]}
            continue
        resumo["refs"][ref] = {"sha": sha}
    docs = {}
    for ref in refs:
        if "sha" not in resumo["refs"][ref]:
            continue
        for l in kc._git(Path(repo), "ls-tree", "-r", "--name-only", ref).splitlines():
            if l.startswith("knowledge/") and l.endswith((".md", ".json")) and classificar(l) != "saida_gerada":
                docs[l] = kc._sha(kc._conteudo_em(Path(repo), ref, l))
    banco = Path(raiz) / "banco"
    banco.mkdir(parents=True, exist_ok=True)
    kc._gravar_atomico(banco / "reconstruido.json", {"versao": 1, "registros": [{"id": kc._sha(c)[:16], "caminho": c, "sha256": s} for c, s in sorted(docs.items())],
                                                    "aviso": "reconstruído do Git; estados de leitura/validação NÃO são restaurados (precisam de nova comprovação)"})
    resumo["documentos_indexados"] = len(docs)
    return resumo
