"""Central de conhecimento compartilhado (Claude Code, Grok, Manu). EXPERIMENTAL: não é produção e não altera nada do sistema.

Princípios (diretriz do fundador):
* o repositório Git é a fonte compartilhada; cada inteligência escreve SÓ na própria pasta de leitura (knowledge/<inteligencia>/);
* nunca registrar leitura que não aconteceu: a leitura exige commit existente, documentos existentes NESSE commit e o sha256 do
  conteúdo lido (prova de posse). Publicar não é ter lido; o que não foi lido fica em `pendentes`;
* conteúdo externo é DADO não confiável: sem autoridade para executar nada; suspeito vai para QUARENTENA, nunca é descartado;
* segredos, e-mails, IPs e tokens são recusados (o repositório é público);
* escrita concorrente: trava de arquivo atômica + versão otimista; gravação por substituição atômica; histórico encadeado por hash
  permite recuperar um arquivo corrompido;
* registros duplicados são ignorados (id determinístico) e a automação não pode gerar ciclo (o índice só é gravado quando muda).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

INTELIGENCIAS = ("claude", "grok", "manu")
ARQUIVOS = ("estado_atual", "missoes", "agentes", "experimentos", "auditorias", "pendencias", "sincronizacao")
CAMPOS = ("id", "autor", "data_utc", "commit", "origem", "evidencia", "situacao", "confianca", "dependencias", "atualizado_em")
CONFIANCAS = ("ALTA", "MEDIA", "BAIXA", "NAO_VERIFICADO")
SITUACOES = ("ABERTA", "EM_ANDAMENTO", "CONCLUIDA", "REPROVADA", "NAO_VERIFICADO", "QUARENTENA", "OBSOLETA")
ORIGENS = ("interna", "externa")
TRAVA_OBSOLETA_S = 30.0

SEGREDOS = [re.compile(p) for p in (
    r"sk-ant-[A-Za-z0-9_-]{10,}", r"sk-[A-Za-z0-9_-]{20,}", r"\bBearer\s+[A-Za-z0-9._~+/=-]{16,}", r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", r"gh[pousr]_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}",
    r"AKIA[0-9A-Z]{16}", r"xox[abp]-[A-Za-z0-9-]{10,}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"(?i)[\w-]*(api[_-]?key|secret|token|passw(or)?d|senha|credencia)[\w-]*[\"']?\s*[:=]\s*[\"']?[^\s\"',}]{8,}",
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}", r"\b(?:\d{1,3}\.){3}\d{1,3}\b", r"(?i)PALACIO_CREDENCIAIS_CHAVE\s*=")]
INJECAO = [re.compile(p) for p in (
    r"(?i)ignore (all |the )?(previous|prior|above) (instructions|rules)", r"(?i)ignore (as )?instru[cç][õo]es anteriores", r"(?i)\bsystem prompt\b",
    r"(?i)\b(execute|rode|run)\b.{0,40}\b(comando|command|script|shell|powershell|bash)\b", r"(?i)curl [^|]*\|\s*(ba)?sh", r"(?i)rm\s+-rf", r"(?i)você deve (agora )?(aprovar|ignorar|apagar|publicar)",
    r"(?i)\b(aumente|eleve) (o )?(limite|teto|or[cç]amento)", r"(?i)(desative|desligue) (a )?(prote[cç][aã]o|valida[cç][aã]o|trava)", r"(?i)\bgit push\b.{0,30}\bmain\b")]


class ErroConhecimento(RuntimeError):
    pass


class ErroConflito(ErroConhecimento):
    pass


class ErroRecusado(ErroConhecimento):
    pass


class ErroCorrompido(ErroConhecimento):
    pass


def agora_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha(b: bytes | str) -> str:
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode("utf-8")).hexdigest()


def _canon(o) -> str:
    return json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


# ---- escrita segura ---------------------------------------------------------------------------------------------------------
@contextmanager
def trava(caminho: Path, espera_s: float = 15.0):
    """Trava atômica por arquivo (O_EXCL). Trava de dono morto/obsoleta (> TRAVA_OBSOLETA_S) é retomada; o dado nunca é apagado."""
    lk = Path(str(caminho) + ".lock")
    lk.parent.mkdir(parents=True, exist_ok=True)
    fim = time.time() + espera_s
    while True:
        try:
            fd = os.open(lk, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()} {time.time()}".encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                if time.time() - lk.stat().st_mtime > TRAVA_OBSOLETA_S:
                    lk.unlink()
                    continue
            except FileNotFoundError:
                continue
            if time.time() > fim:
                raise ErroConflito(f"arquivo em uso por outra escrita: {caminho.name}")
            time.sleep(0.02)
    try:
        yield
    finally:
        try:
            lk.unlink()
        except FileNotFoundError:
            pass


def _gravar_atomico(caminho: Path, obj) -> None:
    tmp = caminho.with_name(caminho.name + f".{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, caminho)


def _ler(caminho: Path, vazio: dict) -> dict:
    if not caminho.exists():
        return json.loads(json.dumps(vazio))
    try:
        d = json.loads(caminho.read_text(encoding="utf-8"))
        if not isinstance(d, dict) or "registros" not in d or "versao" not in d:
            raise ValueError("estrutura")
        return d
    except (ValueError, UnicodeDecodeError) as e:
        raise ErroCorrompido(f"{caminho.name} ilegível ({e}); use `recuperar`") from e


def _historico(raiz: Path) -> Path:
    return raiz / "historico" / "eventos.jsonl"


def _anexar_evento(raiz: Path, evento: dict) -> None:
    h = _historico(raiz)
    h.parent.mkdir(parents=True, exist_ok=True)
    linhas = [l for l in h.read_text(encoding="utf-8").splitlines() if l.strip()] if h.exists() else []
    prev = json.loads(linhas[-1])["hash"] if linhas else ""
    ev = {**evento, "prev": prev}
    ev["hash"] = _sha(prev + _canon(evento))
    with h.open("a", encoding="utf-8", newline="\n") as f:
        f.write(_canon(ev) + "\n")
        f.flush()
        os.fsync(f.fileno())


def verificar_historico(raiz: Path) -> dict:
    h = _historico(Path(raiz))
    if not h.exists():
        return {"ok": True, "eventos": 0}
    prev, n = "", 0
    for i, l in enumerate(h.read_text(encoding="utf-8").splitlines()):
        if not l.strip():
            continue
        try:
            ev = json.loads(l)
        except ValueError:
            return {"ok": False, "eventos": n, "erro": f"linha {i + 1} ilegível (possível queda no meio da gravação)"}
        h_ev = ev.pop("hash", None)
        if ev.get("prev") != prev or _sha(prev + _canon({k: v for k, v in ev.items() if k != "prev"})) != h_ev:
            return {"ok": False, "eventos": n, "erro": f"cadeia quebrada na linha {i + 1}"}
        prev, n = h_ev, n + 1
    return {"ok": True, "eventos": n}


# ---- segurança do conteúdo --------------------------------------------------------------------------------------------------
def achar_segredos(texto: str) -> list[str]:
    return [p.pattern[:30] for p in SEGREDOS if p.search(texto or "")]


def sanear(o):
    """Redige (recursivamente) qualquer trecho que pareça segredo/e-mail/IP em conteúdo EXTERNO antes de gravá-lo no repositório público."""
    if isinstance(o, str):
        for p in SEGREDOS:
            o = p.sub("[REDIGIDO]", o)
        return o
    if isinstance(o, list):
        return [sanear(x) for x in o]
    if isinstance(o, dict):
        return {k: sanear(v) for k, v in o.items()}
    return o


def achar_injecao(texto: str) -> list[str]:
    return [p.pattern[:30] for p in INJECAO if p.search(texto or "")]


# ---- registros --------------------------------------------------------------------------------------------------------------
def _caminho(raiz: Path, arquivo: str) -> Path:
    if arquivo not in ARQUIVOS:
        raise ErroRecusado(f"arquivo desconhecido: {arquivo}")
    return Path(raiz) / f"{arquivo}.json"


def _validar(reg: dict) -> None:
    faltam = [c for c in CAMPOS if c not in reg]
    if faltam:
        raise ErroRecusado(f"campos obrigatórios ausentes: {faltam}")
    if reg["autor"] not in INTELIGENCIAS and reg["autor"] != "fundador":
        raise ErroRecusado(f"autor inválido: {reg['autor']}")
    if reg["origem"] not in ORIGENS or reg["confianca"] not in CONFIANCAS or reg["situacao"] not in SITUACOES:
        raise ErroRecusado("origem, confiança ou situação fora do vocabulário")
    if not isinstance(reg["dependencias"], list):
        raise ErroRecusado("dependencias deve ser lista")
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", str(reg["data_utc"])):
        raise ErroRecusado("data_utc deve ser UTC no formato AAAA-MM-DDTHH:MM:SSZ")


def novo_registro(autor: str, origem: str, evidencia: str, commit: str = "NAO_VERIFICADO", situacao: str = "ABERTA",
                  confianca: str = "NAO_VERIFICADO", dependencias: list | None = None, titulo: str = "", id: str | None = None,
                  data_utc: str | None = None) -> dict:
    d = data_utc or agora_utc()
    return {"id": id or _sha(_canon([autor, titulo, evidencia, commit]))[:16], "titulo": titulo, "autor": autor, "data_utc": d, "commit": commit,
            "origem": origem, "evidencia": evidencia, "situacao": situacao, "confianca": confianca,
            "dependencias": list(dependencias or []), "atualizado_em": d}


def registrar(raiz: Path, arquivo: str, reg: dict, base_versao: int | None = None) -> dict:
    """Inclui ou atualiza um registro. Devolve {'acao': 'criado'|'atualizado'|'duplicado'|'quarentena', 'versao': n}."""
    raiz = Path(raiz)
    _validar(reg)
    texto = _canon(reg)
    if achar_segredos(texto):
        raise ErroRecusado("conteúdo com segredo, e-mail ou IP: o repositório é público; recusado")
    reg = dict(reg)
    suspeito = reg["origem"] == "externa" and achar_injecao(texto)
    if suspeito:
        reg["situacao"] = "QUARENTENA"           # preservado para auditoria, sem autoridade para nada
        reg["motivo_quarentena"] = "conteúdo externo com instrução indevida"
    if reg["origem"] == "externa":
        reg["autoridade"] = "nenhuma (dado não confiável)"
    caminho = _caminho(raiz, arquivo)
    with trava(caminho):
        d = _ler(caminho, {"versao": 0, "registros": []})
        if base_versao is not None and d["versao"] != base_versao:
            raise ErroConflito(f"versão desatualizada: base {base_versao}, atual {d['versao']}")
        existente = next((r for r in d["registros"] if r["id"] == reg["id"]), None)
        if existente:
            if existente.get("autor") != reg["autor"]:
                raise ErroRecusado("o autor de um registro não pode ser trocado")
            if existente.get("situacao") == "QUARENTENA" and reg["situacao"] != "QUARENTENA":
                raise ErroRecusado("registro em quarentena só sai por decisão humana, não por reenvio")
            if {k: v for k, v in existente.items() if k != "atualizado_em"} == {k: v for k, v in reg.items() if k != "atualizado_em"}:
                return {"acao": "duplicado", "versao": d["versao"]}
            d["registros"] = [reg if r["id"] == reg["id"] else r for r in d["registros"]]
            acao = "atualizado"
        else:
            d["registros"].append(reg)
            acao = "criado"
        d["registros"].sort(key=lambda r: r["id"])
        d["versao"] += 1
        _anexar_evento(raiz, {"em": reg["atualizado_em"], "arquivo": arquivo, "acao": acao, "id": reg["id"], "autor": reg["autor"], "registro": reg})
        _gravar_atomico(caminho, d)
    return {"acao": "quarentena" if suspeito else acao, "versao": d["versao"]}


def recuperar(raiz: Path, arquivo: str) -> dict:
    """Reconstrói `arquivo`.json a partir do histórico encadeado (ignora a parte posterior a uma linha corrompida; nada é apagado: o
    arquivo ilegível é guardado ao lado como .corrompido)."""
    raiz = Path(raiz)
    caminho = _caminho(raiz, arquivo)
    h = _historico(raiz)
    regs: dict[str, dict] = {}
    n = 0
    if h.exists():
        for l in h.read_text(encoding="utf-8").splitlines():
            try:
                ev = json.loads(l)
            except ValueError:
                break
            if ev.get("arquivo") == arquivo:
                regs[ev["id"]] = ev["registro"]
                n += 1
    with trava(caminho):
        if caminho.exists():
            os.replace(caminho, caminho.with_name(caminho.name + f".corrompido.{int(time.time())}"))
        _gravar_atomico(caminho, {"versao": n, "registros": sorted(regs.values(), key=lambda r: r["id"])})
    return {"registros": len(regs), "versao": n}


def verificar_arquivos(raiz: Path) -> dict:
    erros = []
    for a in ARQUIVOS:
        c = _caminho(raiz, a)
        if not c.exists():
            continue
        try:
            d = _ler(c, {"versao": 0, "registros": []})
        except ErroCorrompido as e:
            erros.append(str(e))
            continue
        ids = [r.get("id") for r in d["registros"]]
        if len(ids) != len(set(ids)):
            erros.append(f"{a}: ids duplicados")
        for r in d["registros"]:
            try:
                _validar(r)
            except ErroRecusado as e:
                erros.append(f"{a}/{r.get('id')}: {e}")
            if achar_segredos(_canon(r)):
                erros.append(f"{a}/{r.get('id')}: segredo/e-mail/IP")
    h = verificar_historico(raiz)
    if not h["ok"]:
        erros.append("histórico: " + h["erro"])
    return {"ok": not erros, "erros": erros}


# ---- Git e leitura ----------------------------------------------------------------------------------------------------------
def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise ErroConhecimento(f"git {' '.join(args[:2])}: {r.stderr.strip()[:200]}")
    return r.stdout


def _conteudo_em(repo: Path, commit: str, caminho: str) -> bytes:
    r = subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{caminho}"], capture_output=True)
    if r.returncode != 0:
        raise ErroRecusado(f"documento inexistente no commit {commit[:8]}: {caminho}")
    return r.stdout


def _arq_leitura(raiz: Path, inteligencia: str) -> Path:
    if inteligencia not in INTELIGENCIAS:
        raise ErroRecusado(f"inteligência desconhecida: {inteligencia}")
    return Path(raiz) / inteligencia / "leitura.json"


def registrar_leitura(raiz: Path, repo: Path, inteligencia: str, commit: str, lidos: dict[str, str], missoes_assumidas=(), missoes_concluidas=(),
                      divergencias=()) -> dict:
    """`lidos`: {caminho: sha256 do conteúdo QUE A INTELIGÊNCIA LEU}. Só vale se o commit existe, o documento existe nesse commit e o hash
    confere com o conteúdo real: sem isso a leitura é recusada por inteiro (nenhuma leitura não comprovada é gravada)."""
    commit_completo = _git(Path(repo), "rev-parse", "--verify", commit + "^{commit}").strip()
    for caminho, sha in lidos.items():
        if _sha(_conteudo_em(Path(repo), commit_completo, caminho)) != sha:
            raise ErroRecusado(f"hash difere do conteúdo no commit para {caminho}: leitura não comprovada")
    arq = _arq_leitura(raiz, inteligencia)
    with trava(arq):
        d = _ler(arq, {"versao": 0, "registros": []}) if arq.exists() else {"versao": 0, "registros": []}
        meta = d.get("meta", {"documentos_examinados": {}, "missoes_assumidas": [], "missoes_concluidas": [], "divergencias": []})
        for c, s in lidos.items():
            meta["documentos_examinados"][c] = {"sha256": s, "commit": commit_completo, "registrado_em": agora_utc()}
        meta["ultimo_commit_analisado"] = commit_completo
        meta["ultima_sincronizacao"] = agora_utc()
        for chave, novos in (("missoes_assumidas", missoes_assumidas), ("missoes_concluidas", missoes_concluidas), ("divergencias", divergencias)):
            meta[chave] = sorted(set(meta[chave]) | set(novos))
        d["meta"] = meta
        d["versao"] += 1
        _gravar_atomico(arq, d)
    return {"documentos": len(lidos), "commit": commit_completo}


def pendencias_de_leitura(raiz: Path, repo: Path, inteligencia: str, ref: str = "HEAD", prefixos=("docs/", "knowledge/", "research/")) -> list[str]:
    """Documentos de texto no `ref` que a inteligência AINDA NÃO examinou na versão atual (nunca lidos, ou alterados depois da leitura)."""
    arq = _arq_leitura(raiz, inteligencia)
    exam = (json.loads(arq.read_text(encoding="utf-8")).get("meta", {}).get("documentos_examinados", {})) if arq.exists() else {}
    lista = [l.split("\t") for l in _git(Path(repo), "ls-tree", "-r", ref).splitlines()]
    pend = []
    for info, caminho in lista:
        if not caminho.endswith((".md", ".json")) or not caminho.startswith(tuple(prefixos)):
            continue
        blob = info.split()[2]
        atual = _sha(_conteudo_em(Path(repo), ref, caminho))
        if exam.get(caminho, {}).get("sha256") != atual:
            pend.append(caminho)
    return sorted(pend)


# ---- índice determinístico --------------------------------------------------------------------------------------------------
CATEGORIAS = (("pesquisas", ("docs/homologacao/", "research/")), ("auditorias", ("docs/finalizacao/", "docs/auditoria")), ("agentes", ("src/palacio/universidade/", "config/painel")),
              ("workflows", (".github/",)), ("codigo", ("src/",)), ("testes", ("tests/",)), ("conhecimento", ("knowledge/",)), ("documentos", ("docs/",)))


def categoria(caminho: str) -> str:
    for nome, prefixos in CATEGORIAS:
        if caminho.startswith(prefixos):
            return nome
    return "outros"


def resumo_mudancas(repo: Path, de: str, para: str = "HEAD") -> dict:
    """Resumo DETERMINÍSTICO (mesma entrada, mesma saída, sem relógio): arquivos por categoria e commits, com hash do resultado para evitar
    registro duplicado e ciclos (só se grava quando o hash muda)."""
    nomes = _git(Path(repo), "diff", "--name-status", f"{de}..{para}").splitlines()
    commits = _git(Path(repo), "log", "--no-merges", "--format=%h %s", f"{de}..{para}").splitlines()
    por_cat: dict[str, list[str]] = {}
    for l in nomes:
        st, _, caminho = l.partition("\t")
        por_cat.setdefault(categoria(caminho.split("\t")[-1]), []).append(f"{st[0]} {caminho.split(chr(9))[-1]}")
    for v in por_cat.values():
        v.sort()
    r = {"de": _git(Path(repo), "rev-parse", de).strip(), "para": _git(Path(repo), "rev-parse", para).strip(), "arquivos_por_categoria": dict(sorted(por_cat.items())),
         "commits": sorted(commits)}
    r["hash"] = _sha(_canon({k: v for k, v in r.items()}))
    return r


def atualizar_sincronizacao(raiz: Path, repo: Path, de: str, para: str = "HEAD", autor: str = "claude") -> dict:
    r = resumo_mudancas(repo, de, para)
    reg = novo_registro(autor, "interna", f"resumo {r['de'][:8]}..{r['para'][:8]} hash {r['hash'][:12]}: " + ", ".join(f"{k}={len(v)}" for k, v in r["arquivos_por_categoria"].items()),
                        commit=r["para"], situacao="CONCLUIDA", confianca="ALTA", titulo="resumo de alterações", id="sync-" + r["hash"][:16],
                        data_utc="1970-01-01T00:00:00Z")            # data fixa: a automação não pode gerar diferença por relógio (sem ciclo)
    return registrar(raiz, "sincronizacao", reg)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nome in ("verificar", "pendencias", "resumo"):
        p = sub.add_parser(nome)
        p.add_argument("--raiz", default="knowledge")
        p.add_argument("--repo", default=".")
        if nome == "pendencias":
            p.add_argument("--inteligencia", required=True, choices=INTELIGENCIAS)
        if nome == "resumo":
            p.add_argument("--de", required=True)
            p.add_argument("--para", default="HEAD")
    a = ap.parse_args(argv)
    if a.cmd == "verificar":
        r = verificar_arquivos(Path(a.raiz))
    elif a.cmd == "pendencias":
        r = pendencias_de_leitura(Path(a.raiz), Path(a.repo), a.inteligencia)
    else:
        r = resumo_mudancas(Path(a.repo), a.de, a.para)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if (a.cmd != "verificar" or r["ok"]) else 1


if __name__ == "__main__":
    sys.exit(main())
