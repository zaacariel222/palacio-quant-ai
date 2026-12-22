"""Gera o inventário de branches e os arquivos de estado da Central a partir do Git (sem e-mails, sem autor pessoal).
Idempotente: dados iguais => arquivos iguais (sem ciclo de commits). Execute depois de `git fetch origin`."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402

FAMILIAS = (("claude/", "claude"), ("grok/", "grok"), ("manu/", "manu"), ("muse/", "outro (Muse)"), ("integration/", "integração"), ("research/", "pesquisa histórica"),
            ("feat/", "base"), ("main", "produção/oficial"))


def inventario(repo: Path) -> list[dict]:
    refs = kc._git(repo, "for-each-ref", "--format=%(refname:short)|%(objectname)|%(committerdate:format:%Y-%m-%dT%H:%M:%SZ)|%(subject)", "refs/remotes/origin").splitlines()
    out = []
    for l in refs:
        nome, sha, data, assunto = (l.split("|", 3) + ["", "", ""])[:4]
        if nome in ("origin", "origin/HEAD"):
            continue
        nome = nome.removeprefix("origin/")
        fam = next((f for p, f in FAMILIAS if nome.startswith(p)), "outro")
        out.append({"branch": nome, "familia": fam, "sha": sha, "data_utc": data, "assunto": assunto[:110]})
    return sorted(out, key=lambda x: x["branch"])


def main(raiz="knowledge", repo="."):
    repo, raiz = Path(repo), Path(raiz)
    inv = inventario(repo)
    cab = {r["branch"]: r["sha"] for r in inv}
    base = {"gerado_de": {"origin/main": cab.get("main")}, "aviso": "Código experimental NÃO é produção: a produção é o que está na VPS, não o que está em qualquer branch.",
            "branches": inv}
    (raiz / "integracoes").mkdir(parents=True, exist_ok=True)
    kc._gravar_atomico(raiz / "historico" / "inventario_branches.json", base) if (raiz / "historico").mkdir(parents=True, exist_ok=True) is None else None
    return {"branches": len(inv), "familias": sorted({r["familia"] for r in inv})}


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), ensure_ascii=False))
