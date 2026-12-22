"""Execução instrumentada de testes e CLASSIFICAÇÃO DA CAUSA da falha (M6).

Reproduzir um defeito só vale se o teste falha por AsserçãoError (ou pela exceção esperada, declarada, levantada de dentro do
código corrigido). Falha por ImportError, ModuleNotFoundError, SyntaxError, NameError, erro de coleta/fixture, teste pulado ou
timeout NÃO é reprodução: é teste quebrado, e é registrada com a causa.
Uma única execução do pytest por estado do código produz tudo (junit XML), para custo baixo.
"""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from palacio.autonomo.limites import executar
from palacio.autonomo.sandbox import Sandbox, _env

INVALIDAS = {"ImportError", "ModuleNotFoundError", "SyntaxError", "IndentationError", "TabError", "NameError", "UnboundLocalError",
             "FixtureLookupError"}
JUNIT = "_rv_junit.xml"
TMP_DIR = "_rv_tmp"
IGNORAR = ("__pycache__", ".pytest_cache", JUNIT, TMP_DIR)


@dataclass
class CasoExec:
    arquivo: str
    nome: str
    resultado: str                      # passou | falhou | erro | pulado
    causa: str = ""                     # ASSERCAO | EXCECAO_ESPERADA | ... (ver classificar)
    valida: bool = False                # a falha é uma reprodução válida?
    mensagem: str = ""

    @property
    def id(self) -> str:
        return f"{self.arquivo}::{self.nome}"


@dataclass
class ResultadoExec:
    casos: list[CasoExec] = field(default_factory=list)
    timeout: bool = False
    sem_execucao: bool = False
    saida: str = ""
    escritas_extras: tuple[str, ...] = ()       # arquivos criados pela execução (no sandbox e no TEMP isolado)

    @property
    def falhas(self) -> tuple[str, ...]:
        if self.timeout or self.sem_execucao:
            return ("TIMEOUT" if self.timeout else "SEM_EXECUCAO",)
        return tuple(sorted(c.id for c in self.casos if c.resultado in ("falhou", "erro")))

    @property
    def n_passou(self) -> int:
        return sum(1 for c in self.casos if c.resultado == "passou")

    def por_arquivo(self, arquivos) -> list[CasoExec]:
        return [c for c in self.casos if c.arquivo in set(arquivos)]


def excecoes_do_erro(erro: str) -> set[str]:
    """Tipos de exceção citados no erro original (a exceção 'esperada' do defeito)."""
    return set(re.findall(r"^\s*([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception|Exit|Warning|Interrupt))\b", erro or "", re.M))


def classificar(tag: str, mensagem: str, texto: str, esperadas: set[str], arquivos_corrigidos: set[str]) -> tuple[str, bool]:
    m = (mensagem or "").strip()
    if tag == "skipped":
        return "TESTE_PULADO", False
    if tag == "error":
        if re.search(r"ModuleNotFoundError|ImportError|SyntaxError|IndentationError|NameError", texto or ""):
            return "ERRO_DE_COLETA_IMPORTACAO_OU_SINTAXE", False
        return "ERRO_DE_COLETA_OU_FIXTURE", False
    if m.startswith("assert") or m.startswith("AssertionError"):
        return "ASSERCAO", True
    if "DID NOT RAISE" in m:
        return "NAO_LEVANTOU_EXCECAO_ESPERADA", True
    tipo = m.split(":", 1)[0].strip()
    if tipo in INVALIDAS or tipo.endswith("FixtureLookupError") or "fixture '" in m:
        return f"INVALIDA:{tipo}", False
    base = {Path(a).name for a in arquivos_corrigidos}
    if tipo in esperadas and any(re.search(rf"{re.escape(b)}:\d+", texto or "") for b in base):
        return f"EXCECAO_ESPERADA:{tipo}", True
    return f"EXCECAO_INESPERADA:{tipo}", False


def _snap(raiz: Path) -> set[str]:
    return {str(p.relative_to(raiz)).replace("\\", "/") for p in raiz.rglob("*")
            if p.is_file() and not any(i in p.parts for i in IGNORAR) and not p.name.endswith(".pyc")}


def executar_junit(sb: Sandbox, esperadas: set[str] = frozenset(), arquivos_corrigidos: set[str] = frozenset(),
                   timeout_s: float = 90.0) -> ResultadoExec:
    antes = _snap(sb.raiz)
    (sb.raiz / TMP_DIR).mkdir(exist_ok=True)
    env = _env(sb.raiz)
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"          # só o pytest puro: o sandbox não herda plugins do ambiente do desenvolvedor
    env["TEMP"] = env["TMP"] = env["TMPDIR"] = str((sb.raiz / TMP_DIR))
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--no-header", "--tb=short", f"--junitxml={JUNIT}"]
    rc, saida, motivo = executar(cmd, cwd=sb.raiz, env=env, timeout_s=timeout_s, lim=sb.limites)
    r = ResultadoExec(saida=(saida or "")[-1500:])
    if motivo == "timeout":
        r.timeout = True
        return r
    x = sb.raiz / JUNIT
    if not x.exists():
        r.sem_execucao = True
        return r
    try:
        raiz_xml = ET.parse(x).getroot()
    except ET.ParseError:
        r.sem_execucao = True
        return r
    for tc in raiz_xml.iter("testcase"):
        cn, nome = tc.get("classname", ""), tc.get("name", "")
        arq = (cn.replace(".", "/") + ".py") if cn else (nome.split("::")[0] + ".py" if "::" in nome else nome + ".py")
        el = next((e for e in tc if e.tag in ("failure", "error", "skipped")), None)
        if el is None:
            r.casos.append(CasoExec(arq, nome, "passou"))
            continue
        causa, valida = classificar(el.tag, el.get("message", ""), el.text or "", set(esperadas), set(arquivos_corrigidos))
        res = {"failure": "falhou", "error": "erro", "skipped": "pulado"}[el.tag]
        r.casos.append(CasoExec(arq, nome or cn, res, causa, valida, (el.get("message") or "")[:200]))
    depois = _snap(sb.raiz)
    extras = sorted(depois - antes)
    tmp = sorted(f"{TMP_DIR}/{p.name}" for p in (sb.raiz / TMP_DIR).iterdir()) if (sb.raiz / TMP_DIR).exists() else []
    r.escritas_extras = tuple(extras + tmp)
    return r


# ---------------------------------------------------------------- avaliação em lote e sondagem diferencial
_SCRIPT_LOTE = (
    "import json,sys,importlib\n"
    "exprs=json.load(open(sys.argv[1],encoding='utf-8'))\n"
    "mods={}\n"
    "out={}\n"
    "for e in exprs:\n"
    "    m=e.split('.')[0]\n"
    "    try:\n"
    "        if m not in mods: mods[m]=importlib.import_module(m)\n"
    "        out[e]=repr(eval(e,{m:mods[m]}))\n"
    "    except BaseException as x:\n"
    "        out[e]='EXC:'+type(x).__name__\n"
    "json.dump(out,open(sys.argv[2],'w',encoding='utf-8'))\n")


def avaliar_lote(sb: Sandbox, expressoes: list[str], timeout_s: float = 40.0) -> dict[str, str]:
    """Avalia todas as expressões `modulo.func(args)` em UM subprocesso; erro vira 'EXC:Tipo'. Timeout: tudo vira 'EXC:Timeout'."""
    if not expressoes:
        return {}
    (sb.raiz / "_rv_expr.json").write_text(json.dumps(list(expressoes)), encoding="utf-8")
    (sb.raiz / "_rv_lote.py").write_text(_SCRIPT_LOTE, encoding="utf-8")
    env = _env(sb.raiz)
    rc, saida, motivo = executar([sys.executable, "_rv_lote.py", "_rv_expr.json", "_rv_out.json"], cwd=sb.raiz, env=env,
                                 timeout_s=timeout_s, lim=sb.limites)
    saida_json = sb.raiz / "_rv_out.json"
    try:
        r = json.loads(saida_json.read_text(encoding="utf-8")) if saida_json.exists() else {}
    except ValueError:
        r = {}
    falta = "EXC:Timeout" if motivo == "timeout" else "EXC:SemSaida"
    for p in ("_rv_expr.json", "_rv_lote.py", "_rv_out.json"):
        (sb.raiz / p).unlink(missing_ok=True)
    return {e: r.get(e, falta) for e in expressoes}
