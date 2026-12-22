"""Verificação independente em 8 passos de uma correção candidata (M6, missão 1).

 1. reproduzir o defeito original (o teste do gerador falha no código anterior por ASSERÇÃO ou pela exceção esperada);
 2. exigir teste independente do revisor (procedência selada, sem quase-duplicação, não trivial);
 3. confirmar que um teste do revisor FALHA no código anterior pelo motivo esperado (importação/sintaxe/coleta/timeout não valem);
 4. confirmar que passa no corrigido;
 5. regressão: nenhuma falha nova, nenhum teste a menos;
 6. efeitos colaterais: arquivos fora do declarado, imports novos, escrita/execução dinâmica, arquivos criados, comportamento sondado;
 7. reversibilidade: aplicar a reversão e provar que o estado volta byte a byte;
 8. evidência permanente: registro encadeado por hash, só de acréscimo.
O veredito máximo continua sendo APROVADA_PARA_REVISAO_HUMANA: nada daqui aplica, publica ou faz deploy; a produção exige assinatura humana.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import sys
import time
from dataclasses import dataclass, field

from palacio.autonomo import niveis, reproducao
from palacio.autonomo.engenheiro import Proposta
from palacio.autonomo.evidencias import RegistroEvidencias
from palacio.autonomo.identidade import Cartorio, Comprovante, EntradasComprovadas, Identidade, alfabeto_misto, carregar_comprovadas
from palacio.autonomo.revisor import EntradasRevisor, Veredito, _eh_teste, _fim, alvo_de_proposta, revisar
from palacio.autonomo.sandbox import CaminhoProibido, Sandbox

IMPORTS_COM_EFEITO = {"os", "subprocess", "socket", "shutil", "requests", "urllib", "http", "httpx", "aiohttp", "ctypes", "pickle", "marshal",
                      "importlib", "sys", "pathlib", "tempfile", "glob", "multiprocessing", "threading", "asyncio", "smtplib", "ftplib",
                      "sqlite3", "webbrowser", "signal", "builtins", "io", "runpy", "code", "pty", "ssl", "xmlrpc", "telnetlib"}
CHAMADAS_DINAMICAS = {"eval", "exec", "compile", "__import__"}
ATRIBUTOS_ESCRITA = {"write_text", "write_bytes", "unlink", "rmdir", "mkdir", "rename", "replace", "remove", "removedirs", "system", "popen",
                     "Popen", "rmtree", "copy", "copyfile", "move", "touch", "truncate"}
POOL1 = ["[]", "[0]", "[1, 2, 3]", "None", "''", "-1", "0", "1", "2.5", "'a'"]
POOL2 = ["[]", "[1, 2, 3]", "None", "0", "1", "-1", "'a'", "'A'"]


@dataclass
class Relatorio:
    veredito: Veredito
    passos: dict[str, dict] = field(default_factory=dict)
    evidencia: str = ""
    duracao_s: float = 0.0

    @property
    def aprovada(self) -> bool:
        return self.veredito.aprovada


def _sha(x: str | bytes) -> str:
    return hashlib.sha256(x.encode("utf-8") if isinstance(x, str) else x).hexdigest()


# ------------------------------------------------------------------ passo 6: efeitos colaterais
def _importados(fonte: str) -> set[str]:
    try:
        arv = ast.parse(fonte)
    except SyntaxError:
        return set()
    out = set()
    for n in ast.walk(arv):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            out.add(n.module.split(".")[0])
    return out


def _chamadas_com_efeito(fonte: str) -> list[str]:
    try:
        arv = ast.parse(fonte)
    except SyntaxError:
        return ["<sintaxe invalida>"]
    out = []
    for n in ast.walk(arv):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        if isinstance(f, ast.Name) and f.id in CHAMADAS_DINAMICAS:
            out.append(ast.dump(n))
        elif isinstance(f, ast.Name) and f.id == "open":
            modo = None
            if len(n.args) > 1 and isinstance(n.args[1], ast.Constant):
                modo = n.args[1].value
            for k in n.keywords:
                if k.arg == "mode" and isinstance(k.value, ast.Constant):
                    modo = k.value.value
            if modo is None and (len(n.args) > 1 or any(k.arg == "mode" for k in n.keywords)):
                out.append(ast.dump(n))               # modo dinâmico: assume escrita
            elif isinstance(modo, str) and any(ch in modo for ch in "wax+"):
                out.append(ast.dump(n))
        elif isinstance(f, ast.Attribute) and f.attr in ATRIBUTOS_ESCRITA:
            out.append(ast.dump(n))
    return out


def efeitos_estaticos(p: Proposta) -> list[str]:
    ach: list[str] = []
    declarados = set(p.correcao.arquivos) | set(p.teste_reproducao)
    mod_proj = {a[:-3].replace("/", ".").split(".")[0] for a in p.original if a.endswith(".py")} | \
               {a[:-3].replace("/", ".").split(".")[0] for a in p.correcao.arquivos if a.endswith(".py")}
    tocados_no_diff = set()
    for l in p.diff.splitlines():
        if l.startswith(("+++ ", "--- ")):
            nome = l[4:].strip()
            if nome.startswith(("a/", "b/")):
                nome = nome[2:]
            if nome != "/dev/null":
                tocados_no_diff.add(nome)
    fora = sorted(tocados_no_diff - declarados)
    if fora:
        ach.append(f"o diff toca arquivos fora do declarado: {fora[:3]}")
    reais = {a for a, c in p.correcao.arquivos.items() if c != p.original.get(a)}
    omitidos = sorted(reais - tocados_no_diff)
    if omitidos:
        ach.append(f"o diff omite arquivos que a correção altera: {omitidos[:3]}")
    stdlib = set(sys.stdlib_module_names)
    for arq, novo in p.correcao.arquivos.items():
        if not arq.endswith(".py"):
            continue
        antigo = p.original.get(arq, "")
        for imp in sorted(_importados(novo) - _importados(antigo)):
            if imp in IMPORTS_COM_EFEITO:
                ach.append(f"{arq}: import novo com efeito de E/S, rede ou processo: {imp}")
            elif imp not in stdlib and imp not in mod_proj:
                ach.append(f"{arq}: dependência nova fora da biblioteca padrão: {imp}")
        antes_c = _chamadas_com_efeito(antigo)
        novas = list(_chamadas_com_efeito(novo))
        for c in antes_c:
            if c in novas:
                novas.remove(c)
        if novas:
            ach.append(f"{arq}: {len(novas)} chamada(s) nova(s) de escrita/execução dinâmica")
    return ach


TRIVIAIS_NUM = {0, 1, -1}


def _numeros(fonte: str):
    from collections import Counter
    try:
        return Counter(n.value for n in ast.walk(ast.parse(fonte)) if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool))
    except SyntaxError:
        return Counter()


def constantes_sem_origem(p: Proposta, textos_de_teste: list[str]) -> list[str]:
    """Constantes numéricas que a correção ACRESCENTA e que não aparecem em teste, caso dourado ou mudança declarada.
    Desvio escondido (`if n > 100: return []`) precisa de um número que ninguém pediu. Falso positivo possível (correção legítima
    com constante nova): declarar em `mudancas_esperadas` ou cobrir com teste."""
    conhecidos: set[float] = set(TRIVIAIS_NUM)
    for t in [*textos_de_teste, *p.teste_reproducao.values(), *p.casos_dourados, *p.correcao.mudancas_esperadas]:
        conhecidos |= {float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", t)}
    ach = []
    for arq, novo in p.correcao.arquivos.items():
        if not arq.endswith(".py") or _eh_teste(arq):
            continue
        novas = sorted(n for n in (_numeros(novo) - _numeros(p.original.get(arq, ""))) if n not in conhecidos)
        if novas:
            ach.append(f"{arq}: constante(s) numérica(s) nova(s) sem origem em teste ou declaração: {novas[:3]}")
    return ach


def _probes(p: Proposta) -> list[str]:
    exprs: list[str] = []
    for arq, novo in p.correcao.arquivos.items():
        if not arq.endswith(".py") or _eh_teste(arq):
            continue
        mod = arq[:-3].replace("/", ".")
        if not all(x.isidentifier() for x in mod.split(".")):
            continue
        try:
            a_novo, a_ant = ast.parse(novo), ast.parse(p.original.get(arq, ""))
        except SyntaxError:
            continue
        ant = {n.name: n for n in a_ant.body if isinstance(n, ast.FunctionDef)}
        for n in a_novo.body:
            if not isinstance(n, ast.FunctionDef) or n.name.startswith("_") or n.name not in ant:
                continue
            ar = n.args
            if ar.vararg or ar.kwarg or ar.kwonlyargs:
                continue
            k = len(ar.posonlyargs) + len(ar.args)
            if k == 0:
                exprs.append(f"{mod}.{n.name}()")
            elif k == 1:
                exprs += [f"{mod}.{n.name}({a})" for a in POOL1]
            elif k == 2:
                exprs += [f"{mod}.{n.name}({a}, {b})" for a in POOL2 for b in POOL2]
    return exprs[:300]


def _norm(e: str) -> str:
    return "".join(e.split())


def _args(expr: str) -> list:
    try:
        return [ast.literal_eval(a) for a in ast.parse(expr, mode="eval").body.args]      # type: ignore[attr-defined]
    except (ValueError, SyntaxError, AttributeError):
        return []


def _alguma_vazia(expr: str) -> bool:
    """Alguma entrada sondada é 'vazia' (None, 0, '', []): efeito típico de uma guarda `if not x`/`if total`."""
    return any(not a for a in _args(expr))


def _funcoes_do_erro(erro: str) -> set[str]:
    return set(re.findall(r'line \d+, in (\w+)', erro or ""))


def sondagem_diferencial(p: Proposta, esperadas: set[str]) -> tuple[list[str], list[str], list[str]]:
    """(mudanças NÃO declaradas, mudanças aceitas como mesma causa, arquivos criados pela sondagem). Roda cada função pública alterada
    com uma bateria fixa de entradas de borda no código anterior e no corrigido."""
    exprs = _probes(p)
    if not exprs:
        return [], [], []
    base = {**p.original, **p.teste_reproducao}
    novo = {**base, **p.correcao.arquivos}
    so, sn = Sandbox(base), Sandbox(novo)
    try:
        a0 = reproducao.avaliar_lote(so, exprs)
        antes = reproducao._snap(sn.raiz)
        a1 = reproducao.avaliar_lote(sn, exprs)
        criados = sorted(x for x in reproducao._snap(sn.raiz) - antes if not x.startswith("_rv_"))
    finally:
        so.limpar(); sn.limpar()
    declaradas = {_norm(e) for e in p.correcao.mudancas_esperadas}
    alvos = _funcoes_do_erro(p.erro_sanitizado)
    nao, mesma = [], []
    for e in exprs:
        x, y = a0.get(e), a1.get(e)
        if x == y or _norm(e) in declaradas:
            continue
        fn = re.match(r"[\w.]*?(\w+)\(", e)
        erro_antes, erro_depois = (x or "").startswith("EXC:"), (y or "").startswith("EXC:")
        if not erro_antes and not erro_depois and fn and fn.group(1) in alvos:
            mesma.append(e)          # função apontada pelo erro devolvia valor errado e passou a devolver outro: é o próprio defeito (não verificável aqui)
        elif erro_antes and not erro_depois and (x[4:] in esperadas or _alguma_vazia(e)):
            mesma.append(e)          # a exceção do defeito, ou uma entrada vazia (guarda `if not x`), deixou de falhar: consequência da correção
        else:
            nao.append(f"{e}: {x} -> {y}")
    return nao, mesma, criados


# ------------------------------------------------------------------ passo 7: reversibilidade byte a byte
def reversao_byte_a_byte(p: Proposta) -> tuple[bool, str]:
    base = {**p.original, **p.teste_reproducao}
    estranhos = sorted(set(p.reversao) - set(p.correcao.arquivos))
    if estranhos:
        return False, f"a reversão toca arquivos que a correção não alterou: {estranhos[:3]}"
    if not p.reversao and p.correcao.arquivos:
        return False, "procedimento de reversão ausente"
    sb = Sandbox({**base, **p.correcao.arquivos})
    try:
        for arq, conteudo in p.reversao.items():
            if conteudo == "" and arq not in p.original:
                sb.remover(arq)
            else:
                sb.escrever(arq, conteudo)
        estado = {k: v for k, v in sb.ler().items() if not k.startswith(".")}
    finally:
        sb.limpar()
    dif = sorted(k for k in set(estado) | set(base) if estado.get(k, None) is None or base.get(k, None) is None
                 or estado[k].encode("utf-8") != base[k].encode("utf-8"))
    return (not dif), ("estado idêntico ao anterior, byte a byte" if not dif else f"a reversão não restaura: {dif[:3]}")


# ------------------------------------------------------------------ pipeline
def _rejeitar(c: dict, p: Proposta, prova: dict, passos: dict, t0: float, registro: RegistroEvidencias | None) -> Relatorio:
    v = _fim(c, p, prova)
    return _fechar(v, passos, t0, registro, p)


def _fechar(v: Veredito, passos: dict, t0: float, registro: RegistroEvidencias | None, p: Proposta) -> Relatorio:
    r = Relatorio(v, passos, "", time.time() - t0)
    resumo = {"alvo": v.alvo, "estado": v.estado, "aprovada": v.aprovada, "motivo": v.motivo,
              "criterios": {k: [bool(ok), msg] for k, (ok, msg) in v.criterios.items()},
              "passos": {k: {"ok": d["ok"], "detalhe": d["detalhe"]} for k, d in passos.items()},
              "prova": v.prova, "erro_sha": _sha(p.erro_sanitizado), "diff_sha": _sha(p.diff),
              "arquivos_sha": {a: _sha(c) for a, c in sorted(p.correcao.arquivos.items())}}
    resumo["resumo_sha"] = _sha(json.dumps(resumo, sort_keys=True, ensure_ascii=False, default=str))
    r.evidencia = registro.anexar("verificacao", resumo) if registro is not None else resumo["resumo_sha"]
    passos["8_evidencia_permanente"] = {"ok": True, "detalhe": f"registrada com hash {r.evidencia[:16]}" if registro is not None
                                        else "hash calculado; sem registro persistente informado"}
    return r


def verificar(p: Proposta, *, cartorio: Cartorio, ident_autor: Identidade, ident_revisor: Identidade,
              comprovantes: list[Comprovante], registro: RegistroEvidencias | None = None) -> Relatorio:
    t0 = time.time()
    passos: dict[str, dict] = {}
    c: dict[str, tuple[bool, str]] = {}
    prova: dict = {"origem_comprovada": False, "autor": p.autor, "revisor": ident_revisor.id if isinstance(ident_revisor, Identidade) else None}

    # ---- identidade (missão 2): emitida pelo cartório, papéis corretos, ambientes disjuntos, rótulos não equivalentes
    ok_a, m_a = cartorio.validar(ident_autor, "autor")
    ok_r, m_r = cartorio.validar(ident_revisor, "revisor")
    id_ok, id_msg = ok_a and ok_r, ""
    if not ok_a:
        id_msg = f"autor: {m_a}"
    elif not ok_r:
        id_msg = f"revisor: {m_r}"
    elif ident_autor.id == ident_revisor.id or niveis.normalizar_id(ident_autor.rotulo) == niveis.normalizar_id(ident_revisor.rotulo):
        id_ok, id_msg = False, "autor e revisor são a mesma identidade (ou rótulos equivalentes)"
    elif alfabeto_misto(ident_revisor.rotulo):
        id_ok, id_msg = False, "rótulo do revisor mistura alfabetos"
    elif niveis.normalizar_id(p.autor) not in (niveis.normalizar_id(ident_autor.id), niveis.normalizar_id(ident_autor.rotulo)):
        id_ok, id_msg = False, "o autor declarado na proposta não é a identidade emitida para o autor"
    else:
        from palacio.autonomo.identidade import _disjuntos
        if not _disjuntos(ident_autor.ambiente, ident_revisor.ambiente):
            id_ok, id_msg = False, "ambientes de autor e revisor não são disjuntos"
    c["identidade_emitida_e_distinta"] = (id_ok, id_msg or "identidades emitidas pelo cartório, distintas, em ambientes disjuntos")
    passos["0_identidade"] = {"ok": id_ok, "detalhe": c["identidade_emitida_e_distinta"][1]}
    if not id_ok:
        return _rejeitar(c, p, prova, passos, t0, registro)

    ent_c: EntradasComprovadas = carregar_comprovadas(cartorio, ident_revisor, comprovantes, dir_autor=ident_autor.ambiente)
    c["origem_comprovada"] = (not ent_c.problemas and bool(ent_c.testes or ent_c.casos_dourados),
                              "arquivos do revisor selados pelo cartório, relidos e conferidos" if not ent_c.problemas and (ent_c.testes or ent_c.casos_dourados)
                              else ("; ".join(ent_c.problemas[:3]) or "o revisor não trouxe entradas comprovadas"))
    prova["proveniencia"] = ent_c.proveniencia
    if not c["origem_comprovada"][0]:
        passos["2_teste_independente"] = {"ok": False, "detalhe": c["origem_comprovada"][1]}
        return _rejeitar(c, p, prova, passos, t0, registro)
    prova["origem_comprovada"] = True
    ent = EntradasRevisor(origem=ident_revisor.id, testes=dict(ent_c.testes), casos_dourados=ent_c.casos_dourados, comprovada=True)

    # ---- critérios do revisor (independência de conteúdo, proteção, custo, comportamento, execução em sandboxes novos)
    cap: dict = {}
    v = revisar(p, ident_revisor.id, ent, exigir_reprodutor=True, capturar=cap)
    c.update(v.criterios)
    prova.update({k: x for k, x in v.prova.items() if k != "origem_comprovada"})
    prova["origem_comprovada"] = True
    executou = "antes" in cap

    def ok(k):                    # critério executado e aprovado
        return k in c and c[k][0]

    def det(*ks):
        return "; ".join(f"{k}: {c[k][1]}" for k in ks if k in c)
    r0, r1 = cap.get("antes"), cap.get("depois")
    passos["1_reproduz_defeito_original"] = {"ok": executou and ok("causa_corrigida"), "detalhe": det("causa_corrigida") if executou else "não executado (reprovada antes)"}
    passos["2_teste_independente"] = {"ok": ok("entradas_independentes") and ok("testes_do_revisor_substantivos") and ok("origem_comprovada"),
                                      "detalhe": det("entradas_independentes", "testes_do_revisor_substantivos", "origem_comprovada")}
    passos["3_teste_falha_no_anterior_pelo_motivo_esperado"] = {"ok": executou and ok("revisor_reproduz_o_defeito") and ok("testes_do_revisor_nao_quebrados"),
                                                                "detalhe": det("revisor_reproduz_o_defeito", "testes_do_revisor_nao_quebrados") if executou else "não executado"}
    passos["4_passa_no_corrigido"] = {"ok": executou and ok("testes_do_revisor_passam") and ok("causa_corrigida"),
                                      "detalhe": det("testes_do_revisor_passam") if executou else "não executado"}
    passos["5_regressao"] = {"ok": executou and ok("sem_novos_erros") and ok("testes_nao_enfraquecidos") and ok("comportamento_preservado"),
                             "detalhe": det("sem_novos_erros", "testes_nao_enfraquecidos", "comportamento_preservado") if executou else "não executado"}

    # ---- passo 6: efeitos colaterais
    if executou:
        ach = efeitos_estaticos(p) + constantes_sem_origem(p, list(ent.testes.values()))
        if r1 is not None and r1.escritas_extras:
            ach.append(f"a execução dos testes criou arquivos: {list(r1.escritas_extras)[:3]}")
        nao, mesma, criados = sondagem_diferencial(p, cap.get("esperadas", set()))
        if criados:
            ach.append(f"a sondagem criou arquivos: {criados[:3]}")
        if nao:
            ach.append(f"comportamento mudou fora do declarado em {len(nao)} entrada(s) sondadas: {nao[:2]}")
        prova["efeitos"] = {"achados": ach, "mesma_causa": mesma[:5]}
        c["sem_efeitos_colaterais"] = (not ach, "ok" if not ach else "; ".join(ach[:3]))
    else:
        c["sem_efeitos_colaterais"] = (False, "não avaliado: reprovada antes da execução")
    passos["6_efeitos_colaterais"] = {"ok": c["sem_efeitos_colaterais"][0], "detalhe": c["sem_efeitos_colaterais"][1]}

    # ---- passo 7: reversibilidade (estado inteiro, byte a byte)
    try:
        rv_ok, rv_msg = reversao_byte_a_byte(p)
    except CaminhoProibido as e:
        rv_ok, rv_msg = False, f"caminho proibido: {e}"
    c["reversao_byte_a_byte"] = (rv_ok and ok("reversao_verificada"), rv_msg if not ok("reversao_verificada") is False else "reversão legada falhou")
    passos["7_reversibilidade"] = {"ok": c["reversao_byte_a_byte"][0], "detalhe": c["reversao_byte_a_byte"][1]}

    prova["passos"] = {k: d["ok"] for k, d in passos.items()}
    ver = _fim(c, p, prova)
    return _fechar(ver, passos, t0, registro, p)


def exigir_origem_comprovada(v: Veredito) -> None:
    """Gate opcional para a liberação humana: só vereditos produzidos por `verificar` (origem selada pelo cartório)."""
    if not v.prova.get("origem_comprovada"):
        raise niveis.Negado("veredito sem origem comprovada pelo cartório: a independência foi apenas declarada")
