"""Decisão do gatilho de sincronização: olha os ARQUIVOS efetivamente alterados no push, nunca só a mensagem do último commit.

Regras (correção do workflow ignorado em aa0c742 e f8b14c6, cuja mensagem tinha [skip-sync] mas alterava um teste):
* o conjunto avaliado é a união de TODOS os commits do push (antes..depois), não só o `head_commit`;
* `[skip-sync]` só dispensa o processamento quando NENHUM arquivo relevante foi alterado (a marca vale para saída gerada/rotina);
* o que a própria inteligência publica em `knowledge/<ela>/` não a dispara (anti-laço); o mesmo conteúdo em outra branch dispara;
* criação de branch (antes = 000...0), SHA anterior ausente ou histórico reescrito: compara com a linha de base (origin/main) e sinaliza;
* nada é executado a partir dos documentos; só `git diff --name-only` e `git log --format=%s`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402
import kc_sync  # noqa: E402

ZEROS = "0" * 40


def _arquivos(repo: Path, args: list[str]) -> list[str]:
    return [l for l in kc._git(repo, "-c", "core.quotepath=off", "diff", "--name-only", *args).splitlines() if l]


def _base(repo: Path, depois: str) -> str | None:
    for b in ("origin/main", "main"):
        try:
            kc._git(repo, "rev-parse", "--verify", b + "^{commit}")
            return b
        except kc.ErroConhecimento:
            continue
    return None


def decidir(repo: Path, antes: str | None, depois: str, inteligencia: str = "claude", branch: str | None = None) -> dict:
    """Devolve {processar, motivo, tipo, relevantes, rotina, geradas, proprias, commits, skip_sync_em_todos}."""
    repo = Path(repo)
    depois = kc._git(repo, "rev-parse", "--verify", depois + "^{commit}").strip()
    tipo = "avanco"
    if not antes or antes == ZEROS:
        tipo = "branch_nova"
        base = _base(repo, depois)
        arquivos = _arquivos(repo, [f"{base}...{depois}"]) if base else [l for l in kc._git(repo, "ls-tree", "-r", "--name-only", depois).splitlines()]
        msgs = kc._git(repo, "log", "--format=%s", f"{base}..{depois}").splitlines() if base else []
    else:
        try:
            kc._git(repo, "cat-file", "-e", antes + "^{commit}")
            ok_antes = kc_sync._e_ancestral(repo, antes, depois)
        except kc.ErroConhecimento:
            ok_antes = False
        if ok_antes:
            arquivos = _arquivos(repo, [f"{antes}..{depois}"])
            msgs = kc._git(repo, "log", "--format=%s", f"{antes}..{depois}").splitlines()
        else:                                                   # force-push / SHA anterior ausente: não dá para confiar no intervalo
            tipo = "historia_reescrita_ou_antes_ausente"
            base = _base(repo, depois)
            arquivos = _arquivos(repo, [f"{base}...{depois}"]) if base else [l for l in kc._git(repo, "ls-tree", "-r", "--name-only", depois).splitlines()]
            msgs = kc._git(repo, "log", "--format=%s", f"{base}..{depois}").splitlines() if base else []
    msgs = [m for m in msgs if m]
    dono = (branch or "").replace("refs/heads/", "").split("/")[0]
    # "própria" = publicada pela PRÓPRIA branch da inteligência (anti-laço). A mesma pasta alterada por branch de outra inteligência é escrita alheia e dispara.
    proprias = [a for a in arquivos if a.startswith(f"knowledge/{inteligencia}/")] if (dono == inteligencia or dono not in kc.INTELIGENCIAS) else []
    alheias = [a for a in arquivos if a.startswith("knowledge/") and len(a.split("/")) > 2 and a.split("/")[1] in kc.INTELIGENCIAS and dono in kc.INTELIGENCIAS and a.split("/")[1] != dono]
    externos = [a for a in arquivos if a not in proprias]
    cls = {c: sorted(a for a in externos if kc_sync.classificar(a) == c) for c in ("relevante", "documentacao_rotina", "saida_gerada")}
    skip_todos = bool(msgs) and all(kc_sync.MARCADOR_SKIP in m for m in msgs)
    processar = bool(cls["relevante"]) or bool(alheias) or tipo == "historia_reescrita_ou_antes_ausente"
    if alheias and not cls["relevante"]:
        motivo = f"escrita em pasta de outra inteligência ({len(alheias)} arquivo(s)): divergência a registrar"
    elif cls["relevante"]:
        motivo = ("[skip-sync] ignorado: há arquivo relevante" if skip_todos else "arquivo relevante alterado") + f" ({len(cls['relevante'])})"
    elif tipo == "historia_reescrita_ou_antes_ausente":
        motivo = "histórico reescrito ou SHA anterior ausente: reprocessar a partir da linha de base"
    elif not arquivos:
        motivo = "nenhum arquivo alterado"
    elif not externos:
        motivo = "somente publicações da própria inteligência (anti-laço)"
    elif skip_todos:
        motivo = "[skip-sync] e nenhum arquivo relevante"
    else:
        motivo = "somente rotina/saída gerada"
    return {"processar": processar, "motivo": motivo, "tipo": tipo, "depois": depois, "commits": len(msgs), "skip_sync_em_todos": skip_todos,
            "escrita_alheia": sorted(alheias), "relevantes": cls["relevante"], "rotina": len(cls["documentacao_rotina"]), "geradas": len(cls["saida_gerada"]), "proprias": len(proprias)}


def main(argv: list[str]) -> int:
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default=".")
    p.add_argument("--antes", default="")
    p.add_argument("--depois", required=True)
    p.add_argument("--inteligencia", default="claude")
    p.add_argument("--branch", default="")
    a = p.parse_args(argv)
    r = decidir(Path(a.repo), a.antes, a.depois, a.inteligencia, a.branch or None)
    print(json.dumps(r, ensure_ascii=False, indent=1, sort_keys=True))
    out = __import__("os").environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"processar={'true' if r['processar'] else 'false'}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
