"""Qualidade de teste (M6): rejeita testes triviais por análise de AST e mede quase-duplicação entre testes.

Um teste só vale como evidência se (1) tem afirmação (assert / pytest.raises / self.assert*), (2) a afirmação não é tautologia
nem constante, (3) o corpo realmente usa o módulo corrigido (importado e referenciado, direto ou por variável derivada), (4) não
está desativado (skip/xfail) e (5) a afirmação não está dentro de try/except que engole o erro.
Não executa nada; a verificação dinâmica (o teste precisa FALHAR no código anterior) está em reproducao.py.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field


@dataclass
class AnaliseFuncao:
    nome: str
    asserts: int = 0
    substantivos: int = 0
    problemas: list[str] = field(default_factory=list)

    @property
    def substantivo(self) -> bool:
        return self.substantivos > 0 and not self.problemas


@dataclass
class AnaliseTeste:
    sintaxe_ok: bool
    funcoes: list[AnaliseFuncao] = field(default_factory=list)
    problemas: list[str] = field(default_factory=list)

    @property
    def valido(self) -> bool:
        return self.sintaxe_ok and bool(self.funcoes) and all(f.substantivo for f in self.funcoes) and not self.problemas


def modulos_de_arquivos(arquivos) -> set[str]:
    """'pkg/calc.py' -> {'pkg.calc', 'calc'}; 'pkg/__init__.py' -> {'pkg'}."""
    out: set[str] = set()
    for a in arquivos:
        a = a.replace("\\", "/")
        if not a.endswith(".py"):
            continue
        base = a[:-3]
        if base.endswith("/__init__"):
            base = base[: -len("/__init__")]
        if not base:
            continue
        pontos = base.replace("/", ".")
        out.add(pontos)
        out.add(pontos.rsplit(".", 1)[-1])
    return out


def _importados(arvore: ast.AST, alvo: set[str]) -> set[str]:
    """Nomes locais ligados a módulos/símbolos dos módulos corrigidos."""
    nomes: set[str] = set()
    for n in ast.walk(arvore):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name in alvo or a.name.rsplit(".", 1)[-1] in alvo:
                    nomes.add((a.asname or a.name.split(".")[0]))
        elif isinstance(n, ast.ImportFrom) and n.module:
            for a in n.names:
                if n.module in alvo or n.module.rsplit(".", 1)[-1] in alvo or f"{n.module}.{a.name}" in alvo:
                    nomes.add(a.asname or a.name)
    return nomes


def _nomes(no: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(no) if isinstance(n, ast.Name)}


def _sem_referencia(no: ast.AST) -> bool:
    return not any(isinstance(n, (ast.Name, ast.Attribute, ast.Call, ast.Subscript)) for n in ast.walk(no))


def _tautologia(no: ast.AST) -> bool:
    if _sem_referencia(no):
        return True
    if isinstance(no, ast.BoolOp) and isinstance(no.op, ast.Or):
        if any(isinstance(v, ast.Constant) and bool(v.value) for v in no.values):
            return True
    if isinstance(no, ast.Compare) and len(no.ops) == 1 and isinstance(no.ops[0], (ast.Eq, ast.Is, ast.LtE, ast.GtE)):
        if ast.dump(no.left) == ast.dump(no.comparators[0]):
            return True
    if isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id == "isinstance" and len(no.args) == 2:
        a = no.args[1]
        if isinstance(a, ast.Name) and a.id == "object":
            return True
    return False


def _propagar(corpo: list[ast.stmt], base: set[str]) -> set[str]:
    contaminados = set(base)
    mudou = True
    while mudou:
        mudou = False
        for no in (n for st in corpo for n in ast.walk(st)):
            alvos: list[ast.AST] = []
            fonte: ast.AST | None = None
            if isinstance(no, ast.Assign):
                alvos, fonte = list(no.targets), no.value
            elif isinstance(no, (ast.AnnAssign, ast.AugAssign)) and no.value is not None:
                alvos, fonte = [no.target], no.value
            elif isinstance(no, ast.For):
                alvos, fonte = [no.target], no.iter
            elif isinstance(no, ast.With):
                for it in no.items:
                    if it.optional_vars is not None and _nomes(it.context_expr) & contaminados:
                        novos = _nomes(it.optional_vars) - contaminados
                        if novos:
                            contaminados |= novos
                            mudou = True
            if fonte is not None and _nomes(fonte) & contaminados:
                novos = set().union(*[_nomes(t) for t in alvos]) - contaminados if alvos else set()
                if novos:
                    contaminados |= novos
                    mudou = True
    return contaminados


def _eh_raises(no: ast.With) -> bool:
    for it in no.items:
        c = it.context_expr
        if isinstance(c, ast.Call):
            f = ast.unparse(c.func)
            if f.endswith("raises") or f.endswith("warns"):
                return True
    return False


def _desativado(f: ast.FunctionDef) -> bool:
    return any(re.search(r"skip|xfail", ast.unparse(d)) for d in f.decorator_list)


def _analisar_funcao(f: ast.FunctionDef, base: set[str]) -> AnaliseFuncao:
    a = AnaliseFuncao(f.name)
    if _desativado(f):
        a.problemas.append("teste desativado por skip/xfail")
    cont = _propagar(f.body, base)
    corpo_real = [s for s in f.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)) and not isinstance(s, ast.Pass)]
    if not corpo_real:
        a.problemas.append("teste vazio")
        return a
    # asserts dentro de try/except que engole o erro não contam
    engolidos: set[int] = set()
    for t in (n for st in f.body for n in ast.walk(st) if isinstance(n, ast.Try)):
        if any(len(h.body) == 1 and isinstance(h.body[0], (ast.Pass, ast.Continue)) or
               (h.type is None or ast.unparse(h.type) in ("Exception", "BaseException", "AssertionError"))
               for h in t.handlers):
            for n in ast.walk(t):
                engolidos.add(id(n))
    for n in (m for st in f.body for m in ast.walk(st)):
        expr: ast.AST | None = None
        if isinstance(n, ast.Assert):
            expr = n.test
        elif isinstance(n, ast.With) and _eh_raises(n):
            a.asserts += 1
            if any(_nomes(s) & cont for s in n.body):
                a.substantivos += 1
            else:
                a.problemas.append("pytest.raises sem usar o módulo corrigido")
            continue
        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr.startswith("assert")
              and isinstance(n.func.value, ast.Name) and n.func.value.id == "self"):
            expr = ast.Tuple(elts=list(n.args), ctx=ast.Load())
        if expr is None:
            continue
        a.asserts += 1
        if id(n) in engolidos:
            a.problemas.append("afirmação dentro de try/except que engole o erro")
        elif _tautologia(expr):
            a.problemas.append("afirmação trivial (constante ou tautologia)")
        elif not (_nomes(expr) & cont):
            a.problemas.append("afirmação não exercita o módulo corrigido")
        else:
            a.substantivos += 1
    if a.asserts == 0:
        a.problemas.append("teste sem nenhuma afirmação")
    return a


def analisar(fonte: str, modulos_corrigidos: set[str]) -> AnaliseTeste:
    try:
        arvore = ast.parse(fonte)
    except SyntaxError as e:
        return AnaliseTeste(False, problemas=[f"erro de sintaxe: {e.msg}"])
    base = _importados(arvore, modulos_corrigidos)
    r = AnaliseTeste(True)
    if not base:
        r.problemas.append("o teste não importa nenhum módulo corrigido")
    funcoes = [n for n in ast.walk(arvore) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test")]
    if not funcoes:
        r.problemas.append("nenhuma função de teste")
    for f in funcoes:
        r.funcoes.append(_analisar_funcao(f, base))
    for f in r.funcoes:
        r.problemas += [f"{f.nome}: {p}" for p in f.problemas]
    return r


# ------------------------------------------------------------------ quase-duplicação
class _Normaliza(ast.NodeTransformer):
    def visit_Name(self, n):
        return ast.copy_location(ast.Name(id="N", ctx=n.ctx), n)

    def visit_arg(self, n):
        return ast.copy_location(ast.arg(arg="N"), n)

    def visit_FunctionDef(self, n):
        self.generic_visit(n)
        n.name = "F"
        if n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str):
            n.body = n.body[1:] or [ast.Pass()]
        return n


def _tokens(fonte: str) -> list[str]:
    try:
        arv = _Normaliza().visit(ast.parse(fonte))
    except SyntaxError:
        return re.findall(r"\w+|\S", re.sub(r"#.*", "", fonte))        # sem AST: ao menos tira comentários
    return re.findall(r"[A-Za-z_]+|\d+(?:\.\d+)?|'[^']*'|\S", ast.dump(arv, annotate_fields=False))


def _shingles(tok: list[str], k: int = 4) -> set[tuple[str, ...]]:
    return {tuple(tok[i:i + k]) for i in range(max(1, len(tok) - k + 1))}


def _funcoes_norm(fonte: str) -> dict[str, str]:
    """nome da função de teste -> AST normalizada (nomes, comentários e docstrings não distinguem; literais distinguem)."""
    try:
        arv = ast.parse(fonte)
    except SyntaxError:
        return {}
    out = {}
    for n in ast.walk(arv):
        if isinstance(n, ast.FunctionDef) and n.name.startswith("test"):
            out[n.name] = ast.dump(_Normaliza().visit(ast.parse(ast.unparse(n))), annotate_fields=False)
    return out


def similaridade(a: str, b: str) -> float:
    """Jaccard de n-gramas da AST normalizada. 1.0 = mesma estrutura e literais. Informativo: arquivos pequenos têm muito
    arcabouço em comum, por isso a decisão de cópia usa funções inteiras (ver funcoes_copiadas)."""
    sa, sb = _shingles(_tokens(a)), _shingles(_tokens(b))
    return len(sa & sb) / len(sa | sb) if (sa | sb) else 1.0


def funcoes_copiadas(novo: str, referencias: dict[str, str]) -> set[str]:
    """Funções de teste de `novo` que existem, depois de normalizadas, em alguma referência (cópia com outro nome/comentário)."""
    ref = set()
    for r in referencias.values():
        ref |= set(_funcoes_norm(r).values())
    return {nome for nome, dump in _funcoes_norm(novo).items() if dump in ref}


def quase_duplicado(novo: str, referencias: dict[str, str]) -> list[str]:
    """Referências de que `novo` é cópia ou quase-cópia: TODAS as suas funções de teste já existem (normalizadas) na referência,
    ou o arquivo inteiro tem a mesma estrutura (similaridade 1.0)."""
    achados: list[str] = []
    fn_novo = set(_funcoes_norm(novo).values())
    for nome, ref in referencias.items():
        fn_ref = set(_funcoes_norm(ref).values())
        if (fn_novo and fn_novo <= fn_ref) or similaridade(novo, ref) >= 0.999:
            achados.append(nome)
    return achados
