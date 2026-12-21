"""Mede complexidade LOCAL do código (sem rede, sem IA): tamanho por pacote, funções duplicadas (AST normalizada),
nomes de função repetidos em vários módulos e tempo de importação. Grava docs/homologacao/dados/complexidade.json.
Uso: PYTHONPATH=src python research/homologacao/medir_complexidade.py"""
import ast
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SRC = RAIZ / "src" / "palacio"
MIN_NOS = 25          # função com menos nós AST é ignorada (getters triviais)


def _corpo_normalizado(fn: ast.AST) -> str:
    c = ast.parse(ast.unparse(fn)).body[0]
    if c.body and isinstance(c.body[0], ast.Expr) and isinstance(getattr(c.body[0], "value", None), ast.Constant) and isinstance(c.body[0].value.value, str):
        c.body = c.body[1:] or [ast.Pass()]
    c.name = "_"
    c.decorator_list = []
    for n in ast.walk(c):
        if isinstance(n, ast.arg):
            n.annotation = None
    c.returns = None
    return ast.dump(c, annotate_fields=False)


def funcoes():
    for f in sorted(SRC.rglob("*.py")):
        try:
            arv = ast.parse(f.read_text("utf-8"))
        except SyntaxError:
            continue
        for n in ast.walk(arv):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                tam = sum(1 for _ in ast.walk(n))
                yield f.relative_to(SRC).as_posix(), n, tam


RAIZES_EXEC = ("palacio.service", "palacio.api.app", "palacio.orchestrator.pipeline", "palacio.telegram_bot", "palacio.__main__",
               "palacio.vigia_trabalhador", "palacio.backup_contas", "palacio.exchange.cli", "palacio.relatorio_diario",
               "palacio.relatorio_manha", "palacio.sombra.cli")


def alcance():
    """Módulos alcançáveis por import estático (inclusive imports dentro de funções) a partir dos pontos de execução conhecidos
    (Dockerfile, infra/, __main__). Import dinâmico (importlib) NÃO é seguido: 'inalcançável' é indício, não prova."""
    mods = {}
    for f in SRC.rglob("*.py"):
        m = "palacio." + ".".join(f.relative_to(SRC).with_suffix("").parts)
        mods[m[:-9] if m.endswith(".__init__") else m] = f
    g = {}
    for m, f in mods.items():
        pkg = m if f.name == "__init__.py" else m.rsplit(".", 1)[0]
        out = set()
        for n in ast.walk(ast.parse(f.read_text("utf-8"))):
            if isinstance(n, ast.ImportFrom):
                base = n.module or ""
                if n.level:
                    partes = pkg.split(".")[: len(pkg.split(".")) - (n.level - 1)]
                    base = ".".join(partes + ([base] if base else []))
                out.add(base)
                out.update(base + "." + a.name for a in n.names)
            elif isinstance(n, ast.Import):
                out.update(a.name for a in n.names)
        g[m] = {i for i in out if i in mods}
    vistos = {r for r in RAIZES_EXEC if r in mods}
    pilha = list(vistos)
    while pilha:
        for y in g[pilha.pop()]:
            p = y
            while p in mods and p not in vistos:
                vistos.add(p)
                pilha.append(p)
                p = p.rsplit(".", 1)[0]
    nao = sorted(m for m in mods if m not in vistos and not mods[m].name == "__init__.py")
    por = defaultdict(lambda: [0, 0])
    for m in nao:
        k = m.split(".")[1] if m.count(".") > 1 else "(raiz)"
        por[k][0] += 1
        por[k][1] += len(mods[m].read_text("utf-8").splitlines())
    return {"raizes": sorted(r for r in RAIZES_EXEC if r in mods), "modulos": len(mods), "nao_alcancados": len(nao),
            "linhas_nao_alcancadas": sum(v[1] for v in por.values()), "por_pacote": {k: {"modulos": v[0], "linhas": v[1]} for k, v in sorted(por.items(), key=lambda x: -x[1][1])}}


def main():
    pacotes = defaultdict(lambda: [0, 0])
    maiores = []
    for f in SRC.rglob("*.py"):
        linhas = len(f.read_text("utf-8").splitlines())
        pk = f.relative_to(SRC).parts[0] if len(f.relative_to(SRC).parts) > 1 else "(raiz)"
        pacotes[pk][0] += 1
        pacotes[pk][1] += linhas
        maiores.append((linhas, f.relative_to(SRC).as_posix()))
    maiores.sort(reverse=True)
    grupos, nomes = defaultdict(list), defaultdict(list)
    total_fn = 0
    for rel, fn, tam in funcoes():
        total_fn += 1
        if tam >= MIN_NOS:
            h = hashlib.sha1(_corpo_normalizado(fn).encode()).hexdigest()
            grupos[h].append((rel, fn.name, fn.lineno, tam))
        nomes[fn.name].append(rel)
    dup = [sorted(g) for g in grupos.values() if len({x[0] for x in g}) > 1 or len(g) > 1]
    dup.sort(key=lambda g: -g[0][3] * (len(g) - 1))
    rep_nome = {k: sorted(set(v)) for k, v in nomes.items() if len(set(v)) >= 3 and not k.startswith("__") and not k.startswith("test") and k not in ("main", "get", "post", "run")}
    t = {}
    for mod in ("palacio.coletivo.fichas", "palacio.service", "palacio.api.app", "palacio.orchestrator.pipeline", "palacio.coletivo.ciclo_aprendizado"):
        r = subprocess.run([sys.executable, "-X", "importtime", "-c", f"import {mod}"], capture_output=True, text=True, env={**__import__("os").environ, "PYTHONPATH": str(RAIZ / "src")})
        ult = [l for l in r.stderr.splitlines() if l.rstrip().endswith(mod)]
        t[mod] = round(int(ult[-1].split("|")[1]) / 1000, 1) if ult else None   # cumulativo em ms
    out = {"arquivos": sum(v[0] for v in pacotes.values()), "linhas": sum(v[1] for v in pacotes.values()), "funcoes": total_fn,
           "por_pacote": {k: {"arquivos": v[0], "linhas": v[1]} for k, v in sorted(pacotes.items(), key=lambda x: -x[1][1])},
           "maiores_modulos": [{"linhas": l, "arquivo": a} for l, a in maiores[:10]],
           "grupos_de_funcoes_duplicadas": [[{"arquivo": a, "funcao": n, "linha": l, "nos_ast": s} for a, n, l, s in g] for g in dup[:25]],
           "n_grupos_duplicados": len(dup),
           "nomes_repetidos_em_3_ou_mais_modulos": rep_nome,
           "tempo_importacao_ms_cumulativo": t, "alcance_estatico": alcance()}
    destino = RAIZ / "docs" / "homologacao" / "dados" / "complexidade.json"
    destino.write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({k: out[k] for k in ("arquivos", "linhas", "funcoes", "n_grupos_duplicados", "tempo_importacao_ms_cumulativo", "alcance_estatico")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
