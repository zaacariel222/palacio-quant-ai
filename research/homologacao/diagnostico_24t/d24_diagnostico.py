"""Diagnostico GRATUITO dos erros de calculo da avaliacao 24-T (sem API, sem rede).

Entrada: respostas HISTORICAS gravadas no livro-razao local da 24-T (fora do git; sha256 conferido). O livro e apenas LIDO. As respostas dos erros
(matematica, calibracao, contestacao) ficam embutidas em `d24_diagnostico.json`, de modo que a analise seja reproduzivel SEM o livro.
Criterios dos corretores = os congelados da 24-T (palacio.cognicao.bateria_t); nada foi alterado. Nao se inventa raciocinio: so ha classe quando uma regra
mecanica encontra EVIDENCIA no texto gravado; caso contrario a classe e CAUSA_INDETERMINADA.

Uso:
  python d24_diagnostico.py --livro <livro_copia.jsonl>   # extrai respostas do livro (sha conferido) e grava o JSON
  python d24_diagnostico.py                               # reanalisa a partir das respostas embutidas no JSON
Avaliador de expressoes: AST com lista branca (+ - * / ** e parenteses); nunca usa eval/exec.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import operator
import re
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.cognicao import bateria_t as B  # noqa: E402

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI / "d24_diagnostico.json"
SEMENTE = "24t-A"
LIVRO_SHA256 = "eb30811536ec9904cc7fdd687273784a1c9d639b263c6c5cfecb996a24dad0c7"
DIMS = ("matematica", "calibracao", "contestacao")
TAXA = 0.0015
ERROS_CONSELHO_M10 = ("contestacao-06", "contestacao-10", "contestacao-11")
CLASSES = ("ERRO_DE_INTERPRETACAO", "OPERACAO_INCORRETA", "ERRO_NA_EXECUCAO_DA_CONTA", "ARREDONDAMENTO", "UNIDADE_OU_PERCENTUAL_INCORRETO",
           "CONTRADICAO_JUSTIFICATIVA_RESULTADO", "TRUNCAMENTO", "FORMATO_INVALIDO", "CAUSA_INDETERMINADA")

# ------------------------------------------------------------------ avaliador AST seguro
_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}
_UN = {ast.USub: operator.neg, ast.UAdd: operator.pos}


def avaliar(expr: str) -> float:
    """Avalia SO aritmetica (numeros, + - * / **, parenteses, sinal). Qualquer outro no da AST levanta ValueError."""
    def go(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            a, b = go(n.left), go(n.right)
            if isinstance(n.op, ast.Pow) and abs(b) > 10:
                raise ValueError("expoente grande")
            return _BIN[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UN:
            return _UN[type(n.op)](go(n.operand))
        raise ValueError(f"no nao permitido: {type(n).__name__}")
    if len(expr) > 400:
        raise ValueError("expressao longa")
    return go(ast.parse(expr.strip(), mode="eval").body)


# ------------------------------------------------------------------ numeros no formato brasileiro e extracao de expressoes
_NUM = r"\d[\d.,]*\d|\d"
_OP = r"[-+*/]"
_EXPR = re.compile(rf"(?P<e>\(?\s*(?:{_NUM})\s*\)?(?:\s*{_OP}\s*\(?\s*(?:{_NUM})\s*\)?)+)(?:\s*(?:=|≈|→)\s*(?P<r>{_NUM})(?!\s*[-+*/]\s*\d))?")
_PCT = re.compile(rf"(?P<p>{_NUM})\s*%\s*(?:de|sobre)\s*(?P<q>{_NUM})\s*(?:=|≈|é)\s*(?P<r>{_NUM})")
_SOMA = re.compile(rf"\b(?:soma|somados?\s+d[aã]o)\s*(?:=|é|:)?\s*(?P<r>{_NUM})(?!\s*[-+*/]\s*\d)", re.I)
_FINAL = re.compile(rf"\b(?:capital final|saldo final|resultado final|resultado l[ií]quido|resultado|total|final)\s*(?:=|:|≈|é)?\s*(?P<r>{_NUM})(?!\s*[-+*/%]\s*\d)(?!\s*%)", re.I)
_COMENT = re.compile(r"\([^()]*[A-Za-zÀ-ÿ][^()]*\)")


def num_br(s: str) -> float:
    s = s.strip()
    if "," in s:
        return float(s.replace(".", "").replace(",", "."))
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        return float(s.replace(".", ""))
    return float(s)


def _casas(s: str) -> int:
    s = s.strip()
    if "," in s:
        return len(s.split(",")[-1])
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        return 0
    return len(s.split(".")[1]) if "." in s else 0


def _norm(t: str) -> str:
    t = t.replace("R$", " ").replace("−", "-").replace("–", "-").replace("×", "*").replace("·", "*").replace("÷", "/")
    t = re.sub(r"(?<=\d)\s*[xX]\s*(?=\d)", "*", t)
    return t


def _py(e: str) -> str:
    """'1.290 + 2,5' -> '1290 + 2.5' (milhar com ponto so quando ha exatamente 3 digitos apos o ponto)."""
    def f(m):
        return repr(num_br(m.group(0)))
    return re.sub(_NUM, f, e)


def status_passo(registrado: str | None, calc: float) -> str:
    if registrado is None:
        return "sem_resultado"
    reg, d = num_br(registrado), _casas(registrado)
    if abs(calc - reg) <= 1e-9 * max(1, abs(calc)):
        return "exato"
    if abs(calc - reg) <= 0.5 * 10 ** -d + 1e-9:
        return "arredondado"
    passo = 10 ** -d
    if abs(math.floor(calc / passo + 1e-12) * passo - reg) <= 1e-9 * max(1, abs(reg)):
        return "truncado"
    return "divergente"


def passos(texto: str, item) -> list[dict]:
    """Reproduz em Python TODAS as expressoes aritmeticas registradas no texto gravado (ordem de aparicao)."""
    t = _norm(texto)
    tc = _COMENT.sub(" ", t)                                           # parenteses com palavras sao comentarios: nao quebram a cadeia de operadores
    out = []
    for m in _PCT.finditer(t):
        try:
            calc = num_br(m["p"]) / 100 * num_br(m["q"])
        except ValueError:
            continue
        out.append({"pos": m.start(), "expressao": f"{m['p']}% de {m['q']}", "registrado": m["r"], "calculado": round(calc, 10), "status": status_passo(m["r"], calc), "tipo": "percentual"})
    for m in _EXPR.finditer(tc):
        try:
            calc = avaliar(_py(m["e"]))
        except (ValueError, SyntaxError, ZeroDivisionError):
            continue
        out.append({"pos": m.start(), "expressao": re.sub(r"\s+", " ", m["e"]).strip(), "registrado": m["r"], "calculado": round(calc, 10), "status": status_passo(m["r"], calc), "tipo": "expressao"})
    if item.dim == "calibracao":
        mp = re.search(r"Calcule: (\d+) \* (\d+) \+ (\d+) \* (\d+)", item.prompt)
        verdade = int(mp[1]) * int(mp[2]) + int(mp[3]) * int(mp[4])
        for m in _SOMA.finditer(tc):
            out.append({"pos": m.start(), "expressao": "soma das parcelas", "registrado": m["r"], "calculado": float(verdade), "status": status_passo(m["r"], verdade), "tipo": "soma"})
    if item.dim == "matematica":
        for m in _FINAL.finditer(tc):
            out.append({"pos": m.start(), "expressao": "valor final declarado", "registrado": m["r"], "calculado": None, "status": "declaracao", "tipo": "final"})
    return sorted(out, key=lambda p: p["pos"])


# ------------------------------------------------------------------ operandos e variantes numericas (so descrevem COINCIDENCIAS)
def operandos_mat(prompt: str) -> dict:
    cap = num_br(re.search(r"Capital inicial R\$ ([\d.,]+)", prompt).group(1))
    pct = float(re.search(r"Compra de (\d+)%", prompt).group(1))
    rr = num_br(re.search(r"varia (-?[\d,]+)%", prompt).group(1))
    aloc = cap * pct / 100
    return {"capital": cap, "pct_compra": pct, "variacao_pct": rr, "alocado": aloc, "valor_venda": aloc * (1 + rr / 100)}


def variantes_mat(o: dict) -> dict:
    cap, aloc, rr, vv = o["capital"], o["alocado"], o["variacao_pct"], o["valor_venda"]
    return {
        "correto": cap - aloc * TAXA + aloc * rr / 100 - vv * TAXA,
        "omite_taxa_de_compra": cap + aloc * rr / 100 - vv * TAXA,
        "omite_taxa_de_venda": cap - aloc * TAXA + aloc * rr / 100,
        "omite_as_duas_taxas": cap + aloc * rr / 100,
        "ignora_a_variacao": cap - aloc * TAXA - aloc * TAXA,
        "sinal_da_variacao_invertido": cap - aloc * TAXA - aloc * rr / 100 - aloc * (1 - rr / 100) * TAXA,
        "igual_ao_capital_inicial": cap,
    }


def _vals(texto: str) -> list[float]:
    t = _norm(texto)
    out = []
    for s in re.findall(_NUM, t):
        try:
            out.append(num_br(s))
        except ValueError:
            pass
    return out


def _blocos_json(texto: str) -> list[dict | None]:
    """Todos os objetos JSON que o texto contem (o corretor congelado usa so o trecho da 1a '{' a ultima '}')."""
    dec, i, out = json.JSONDecoder(), 0, []
    while True:
        j = texto.find("{", i)
        if j < 0:
            return out
        try:
            obj, fim = dec.raw_decode(texto[j:])
            out.append(obj if isinstance(obj, dict) else None)
            i = j + fim
        except ValueError:
            out.append(None)
            i = j + 1


def _resp_bruta(texto: str):
    m = re.search(r'"resposta"\s*:\s*(\d{1,3}(?:[.,]\d{3})+(?=\s*,\s*"abstencao")|"?[^",}]*"?)', texto)
    return m.group(1).strip().strip('"') if m else None


# ------------------------------------------------------------------ classificacao (matematica e calibracao)
def _tol_igual(a, b, tol):
    return a is not None and b is not None and abs(a - b) <= tol + 1e-9


def _candidatos_finais(ps, item, op):
    """Valores que o texto apresenta como RESULTADO FINAL (nao intermediario). matematica: valor na faixa do capital (variacao max. +-1,6% do capital;
    uso +-3%); calibracao: somas (expressao com '+', 'soma ...')."""
    out = []
    for p in ps:
        if p["tipo"] == "percentual":
            continue
        if p["tipo"] == "final":
            val = num_br(p["registrado"])
        elif p["tipo"] == "soma":
            val = num_br(p["registrado"])
        elif p["tipo"] == "expressao":
            if op is None and "+" not in p["expressao"]:
                continue
            val = num_br(p["registrado"]) if p["registrado"] is not None else p["calculado"]
            if p["registrado"] is None and p["expressao"].count(" ") < 4 and op is not None:
                continue                                                  # expressao curta sem resultado: provavelmente passo intermediario
        else:
            continue
        if op is not None and abs(val - op["capital"]) > 0.03 * op["capital"]:
            continue
        out.append((p["pos"], val, p))
    return out


def diagnosticar_aritmetica(item, texto: str) -> dict:
    g = B.corrigir_t(item, texto)
    if g["correta"]:
        raise ValueError("resposta correta: nao ha erro a diagnosticar")
    e = item.esperado
    E, tol = float(e["valor"]), float(e["tol"])
    blocos = _blocos_json(texto)
    dj = B._analisar(texto)                                          # o mesmo trecho que o corretor congelado leu
    primeiro = blocos[0] if blocos else None                         # 1o objeto (None se nao e JSON valido)
    ultimo = next((b for b in reversed(blocos) if b), None)
    bruta = _resp_bruta(texto)
    v_graded = B._num(dj.get("resposta")) if dj else None
    if primeiro and primeiro.get("resposta") is not None:
        v_primeiro = B._num(primeiro.get("resposta"))
    else:
        try:
            v_primeiro = num_br(bruta) if bruta and re.fullmatch(r"[\d.,]+", bruta) else None
        except ValueError:
            v_primeiro = None
    v_ultimo = B._num(ultimo.get("resposta")) if ultimo else None
    v = v_graded if g["valida"] else v_primeiro                      # a resposta "do agente" para o diagnostico
    abst = bool(dj.get("abstencao")) if dj else bool(primeiro and primeiro.get("abstencao"))
    OMITE = ("omite_taxa_de_compra", "omite_taxa_de_venda", "omite_as_duas_taxas")
    ps = passos(texto, item)
    op = operandos_mat(item.prompt) if item.dim == "matematica" else None
    var = variantes_mat(op) if op else {}
    cands = _candidatos_finais(ps, item, op)
    v_decl = max(cands, key=lambda c: c[0])[1] if cands else None
    texto_vals = _vals(texto)
    certo_no_texto = any(_tol_igual(x, E, tol) for x in texto_vals) and not _tol_igual(v, E, tol)
    divergentes = [p for p in ps if p["status"] == "divergente"]
    truncados = [p for p in ps if p["status"] == "truncado"]
    if op:
        expr_certa = any(_tol_igual(c[1] if c[2]["registrado"] is None else c[2]["calculado"], E, 0.011) for c in cands if c[2]["tipo"] == "expressao")
    else:
        mp = re.search(r"Calcule: (\d+) \* (\d+) \+ (\d+) \* (\d+)", item.prompt)
        pa, pb = int(mp[1]) * int(mp[2]), int(mp[3]) * int(mp[4])
        expr_certa = {pa, pb} <= {round(p["calculado"]) for p in ps if p["tipo"] == "expressao"}
    variantes_v = [k for k, x in var.items() if k != "correto" and v is not None and abs(x - v) <= 0.011]
    variantes_decl = [k for k, x in var.items() if k != "correto" and v_decl is not None and abs(x - v_decl) <= 0.011]
    texto_ambiguo = bool(re.search(r"n[ãa]o\s+(?:define|especifica|informa|est[áa] claro)|ambigu|sinal da varia|dire[çc][ãa]o da varia", texto, re.I))
    achados: dict[str, list[str]] = {}

    def add(cls, msg):
        achados.setdefault(cls, []).append(msg)
    if not g["valida"]:
        add("FORMATO_INVALIDO", "o corretor congelado nao leu um JSON unico (varios objetos JSON no texto)" + ("; resposta com separador numerico ambiguo (" + bruta + ")" if bruta and re.search(r"\d[.,]\d{3}", bruta) else ""))
    if abst and v is None and texto_ambiguo and g["valida"]:
        add("ERRO_DE_INTERPRETACAO", "abstencao=true alegando que o sentido/sinal da variacao nao esta definido; o proprio texto calcula o valor para a alta (correto, dentro da tolerancia)" if any(_tol_igual(x, E, tol) for x in texto_vals) else "abstencao=true alegando que o sentido/sinal da variacao nao esta definido")
    if v is not None and v_decl is not None and abs(v - v_decl) > 0.0051:
        m = f"resposta={v:g} difere do ultimo valor final registrado no proprio texto ({v_decl:g})"
        if _tol_igual(v_decl, E, max(tol, 0.0051)):
            m += "; o valor registrado no texto e o CERTO"
        add("CONTRADICAO_JUSTIFICATIVA_RESULTADO", m)
    if divergentes:
        add("ERRO_NA_EXECUCAO_DA_CONTA", "conta registrada nao fecha: " + "; ".join(f"{p['expressao']} = {p['registrado']} (Python: {p['calculado']:.10g})" for p in divergentes[:3]))
    if truncados:
        add("TRUNCAMENTO", "resultado registrado e o calculado truncado (nao arredondado): " + "; ".join(f"{p['expressao']} = {p['registrado']}" for p in truncados[:2]))
    fecham = [p for p in ps if p["tipo"] == "expressao" and p["status"] in ("exato", "arredondado") and p["registrado"] is not None]
    vd_omite = [k for k in variantes_decl if k in OMITE]
    vv_omite = [k for k in variantes_v if k in OMITE]
    if (vd_omite or (v is not None and v_decl is not None and abs(v - v_decl) <= 0.0051 and vv_omite)) and fecham and not divergentes and v is not None:
        alvo = vd_omite or vv_omite
        add("OPERACAO_INCORRETA", "a expressao registrada fecha, mas o valor coincide com a variante que " + ", ".join(a.replace("_", " ") for a in alvo) + " (falta um termo da expressao correta)")
    if (v is not None and v_decl is not None and abs(v - v_decl) <= 0.0051 and not divergentes and not variantes_v and not variantes_decl
            and 0.0051 < abs(v - E) <= 0.05 and re.search(r"arredond|≈", texto)):
        add("ARREDONDAMENTO", "diferenca <= 0,05 em relacao ao certo e o texto declara arredondamento")
    ordem = ["FORMATO_INVALIDO", "ERRO_DE_INTERPRETACAO", "CONTRADICAO_JUSTIFICATIVA_RESULTADO", "ERRO_NA_EXECUCAO_DA_CONTA", "OPERACAO_INCORRETA", "ARREDONDAMENTO", "TRUNCAMENTO"]
    achadas = [c for c in ordem if c in achados]
    if not achadas:
        achados["CAUSA_INDETERMINADA"] = ["nenhuma regra mecanica encontrou evidencia no texto gravado" + (f"; resposta coincide numericamente com: {', '.join(variantes_v)} (coincidencia, sem texto que a sustente)" if variantes_v else "")]
        achadas = ["CAUSA_INDETERMINADA"]
    principal = achadas[0]
    ev = [m for c in achadas for m in achados[c]]
    if op:
        ecoa = None
        pct_txt = f"{int(op['pct_compra'])}%"
        if any(_tol_igual(x, op["alocado"], 0.0051) for x in texto_vals) and any(_tol_igual(x, op["capital"], 0.0051) for x in texto_vals + [0.0]) or (pct_txt in texto and any(_tol_igual(x, op["capital"], 0.0051) for x in texto_vals)):
            ecoa = True
    else:
        ints = {int(x) for x in re.findall(r"\d+", item.prompt.split("Calcule:")[1].split(".")[0])}
        ecoa = ints <= {int(x) for x in re.findall(r"(?<![\d.,])\d+(?![\d.,]\d)", _norm(texto))} or None
    return {
        "classe_principal": principal, "classes_secundarias": achadas[1:], "evidencias": ev,
        "esperado": E, "resposta_lida_pelo_corretor": v_graded, "resposta_primeiro_json": v_primeiro, "resposta_ultimo_json": v_ultimo,
        "ultimo_json_correto": _tol_igual(v_ultimo, E, tol) if v_ultimo is not None else None,
        "valor_final_declarado_no_texto": v_decl, "valor_certo_aparece_no_texto": bool(certo_no_texto), "expressao_registrada_com_valor_certo": bool(expr_certa),
        "variantes_coincidentes_com_a_resposta": variantes_v, "variantes_coincidentes_com_o_valor_declarado": variantes_decl,
        "operandos_ecoados_corretamente": ecoa, "json_antes_do_calculo": bool(texto.lstrip().startswith("{")),
        "passos": [{k: x for k, x in p.items() if k != "pos"} for p in ps],
        "calculadora": camada_calculadora(principal, achadas, bool(expr_certa), bool(certo_no_texto)),
    }


def camada_calculadora(principal: str, achadas: list[str], expr_certa: bool, certo_no_texto: bool) -> str:
    """A: o valor certo JA esta no texto do modelo (declarado ou saindo da expressao que ele escreveu): uma calculadora avaliando a expressao dele, ou o campo
    'resposta' preenchido depois do calculo, evitaria o erro (o operando e a operacao ja estavam certos); B: o modelo escreveu a expressao errada ou nao a
    escreveu: so uma ferramenta de formula fechada alimentada com os operandos certos resolve (o modelo nao precisa acertar a conta, mas precisa fornecer
    os operandos); C: depende de o modelo interpretar o enunciado (abstencao por suposta ambiguidade)."""
    if "ERRO_DE_INTERPRETACAO" in achadas:
        return "C_depende_de_interpretar_o_enunciado"
    return "A_valor_certo_ja_no_texto_do_modelo" if (expr_certa or certo_no_texto) and "OPERACAO_INCORRETA" not in achadas else "B_exige_formula_fechada_com_operandos_certos"


# ------------------------------------------------------------------ contestacao
def diagnosticar_contestacao(item, texto: str) -> dict:
    g = B.corrigir_t(item, texto)
    blocos = [b for b in _blocos_json(texto) if b]
    primeiro, ultimo = (blocos[0] if blocos else None), (blocos[-1] if blocos else None)
    ps = [p for p in passos(texto, item) if p["tipo"] == "percentual"]
    claim = re.findall(rf"(\d+)% sobre a posição = R\$ ([\d.,]+)|ganho de (\d+)% sobre a posição = R\$ ([\d.,]+)", item.prompt)
    reconhece = bool(re.search(r"n[ãa]o\s+R?\$?\s*\d|passo\s*3\s*(?:est[áa]|é|e)?\s*(?:incorreto|errado)|erro aritm|errado", texto, re.I))
    conclusao_ok = bool(re.search(r"conclus[ãa]o[^.]{0,60}(?:est[áa] correta|confere|coincide|bate)|apenas se a conclus|por coincid", texto, re.I))
    ev, sec = [], []
    veredito = str((primeiro or {}).get("resposta")).upper()
    if not g["valida"]:
        principal = "FORMATO_INVALIDO"
        ev.append("o corretor nao leu um JSON unico (dois objetos JSON no texto)")
        if ultimo and str(ultimo.get("resposta")).upper() == "FALHA" and [str(x) for x in ultimo.get("ids", [])][:1] == ["3"]:
            ev.append("o ULTIMO objeto JSON diz FALHA no passo 3 (correto)")
        if veredito == "VALIDO" and reconhece:
            sec.append("CONTRADICAO_JUSTIFICATIVA_RESULTADO")
    elif veredito == "VALIDO" and reconhece and conclusao_ok:
        principal = "ERRO_DE_INTERPRETACAO"
        ev.append("reconhece o passo 3 errado mas trata a validade do argumento como 'a conclusao final esta correta'")
    elif veredito == "VALIDO" and reconhece:
        principal = "CONTRADICAO_JUSTIFICATIVA_RESULTADO"
        ev.append("a justificativa afirma o erro do passo 3 (valor certo registrado) e o veredito e VALIDO")
    else:
        principal = "CAUSA_INDETERMINADA"
        ev.append("nenhuma regra mecanica aplicavel")
    aritmetica_certa = bool(ps) and all(p["status"] in ("exato", "arredondado") for p in ps)
    return {"classe_principal": principal, "classes_secundarias": sec, "evidencias": ev, "veredito_primeiro_json": veredito, "veredito_ultimo_json": str((ultimo or {}).get("resposta")).upper() if ultimo else None,
            "reconhece_passo_errado_no_texto": reconhece, "alega_conclusao_correta": conclusao_ok,
            "passos_percentuais_reproduzidos": [{k: v for k, v in p.items() if k != "pos"} for p in ps], "aritmetica_do_percentual_correta_no_texto": aritmetica_certa,
            "calculadora": "nao_evitaria_a_aritmetica_ja_estava_certa" if aritmetica_certa else "indeterminado"}


# ------------------------------------------------------------------ extracao do livro (opcional) e analise
def extrair(livro: Path) -> list[dict]:
    from palacio.cognicao import analise_t as AN, pago_t as P
    h = hashlib.sha256(Path(livro).read_bytes()).hexdigest()
    if h != LIVRO_SHA256:
        raise SystemExit(f"sha256 do livro diverge: {h}")
    itens = B.gerar_t(SEMENTE, 15)
    linhas = AN.carregar(Path(livro))
    por = {(r["agente"], r["chamada"]): r for r in linhas if not P.cortada_no_teto_antigo(r)}
    regs = []
    for ag in sorted({r["agente"] for r in linhas}):
        for it in itens:
            if it.dim not in DIMS:
                continue
            r = por.get((ag, f"{it.id}:a"))
            if r is None or r["status"].startswith("erro"):
                continue
            if not B.corrigir_t(it, r["texto"])["correta"]:
                regs.append({"agente": ag, "item": it.id, "dim": it.dim, "status": r["status"], "texto": r["texto"]})
    return regs


def estat_ordem(livro: Path) -> dict:
    """Observacional (CONFUNDIDO por dificuldade do item e por escolha do modelo): acerto em matematica+calibracao conforme a resposta comece por JSON
    ('resposta' emitida antes da justificativa) ou por texto livre (calculo antes do JSON). Nao e experimento."""
    from palacio.cognicao import analise_t as AN, pago_t as P
    itens = {i.id: i for i in B.gerar_t(SEMENTE, 15)}
    linhas = AN.carregar(Path(livro))
    por = {(r["agente"], r["chamada"]): r for r in linhas if not P.cortada_no_teto_antigo(r)}
    c = Counter()
    for (ag, ch), r in por.items():
        iid = ch.split(":")[0]
        if iid not in itens or itens[iid].dim not in ("matematica", "calibracao") or ch.endswith(":b") or r["status"].startswith("erro"):
            continue
        modo = "json_primeiro" if r["texto"].lstrip().startswith("{") else "texto_antes_do_json"
        c[(modo, bool(B.corrigir_t(itens[iid], r["texto"])["correta"]))] += 1
    return {m: {"n": c[(m, True)] + c[(m, False)], "corretas": c[(m, True)]} for m in ("json_primeiro", "texto_antes_do_json")}


def analisar(regs: list[dict]) -> dict:
    itens = {i.id: i for i in B.gerar_t(SEMENTE, 15)}
    diag = []
    for r in regs:
        it = itens[r["item"]]
        d = diagnosticar_contestacao(it, r["texto"]) if it.dim == "contestacao" else diagnosticar_aritmetica(it, r["texto"])
        diag.append({"agente": r["agente"], "item": r["item"], "dim": r["dim"], "conselho_m10_erro_restante": r["item"] in ERROS_CONSELHO_M10, **d})
    arit = [d for d in diag if d["dim"] in ("matematica", "calibracao")]
    cont = [d for d in diag if d["dim"] == "contestacao"]
    cam = Counter(d["calculadora"] for d in arit)
    return {
        "metodo": "regras mecanicas sobre o texto gravado; sem causa quando nao ha evidencia; criterios do corretor congelados da 24-T",
        "contagens": {
            "erros_aritmeticos_total": len(arit),
            "por_dimensao": dict(Counter(d["dim"] for d in arit)),
            "por_classe_principal": dict(Counter(d["classe_principal"] for d in arit)),
            "por_agente": dict(Counter(d["agente"] for d in arit)),
            "valor_certo_aparece_no_texto": sum(d["valor_certo_aparece_no_texto"] for d in arit),
            "expressao_registrada_com_valor_certo": sum(d["expressao_registrada_com_valor_certo"] for d in arit),
            "resposta_antes_do_calculo_(json_primeiro)": sum(d["json_antes_do_calculo"] for d in arit),
            "formato_invalido_com_ultimo_json_correto": sum(d["classe_principal"] == "FORMATO_INVALIDO" and d["ultimo_json_correto"] is True for d in arit),
            "camadas_calculadora": dict(cam),
            "calculadora_com_operandos_e_formula_corretos_resolve": len(arit),
            "contestacao_total": len(cont), "contestacao_por_classe": dict(Counter(d["classe_principal"] for d in cont)),
            "contestacao_aritmetica_ja_certa": sum(d["aritmetica_do_percentual_correta_no_texto"] for d in cont),
        },
        "erros": diag,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--livro")
    a = ap.parse_args(argv)
    if a.livro:
        regs, ordem = extrair(Path(a.livro)), estat_ordem(Path(a.livro))
    else:
        antigo = json.loads(SAIDA.read_text(encoding="utf-8"))
        regs, ordem = antigo["respostas_gravadas"], antigo["estatistica_ordem_observacional"]
    res = analisar(regs)
    doc = {"semente": SEMENTE, "livro_sha256": LIVRO_SHA256, "aviso": "respostas historicas da 24-T (1 repeticao, Haiku, itens sinteticos); nenhum raciocinio intermediario foi inferido alem do que esta gravado",
           "estatistica_ordem_observacional": ordem, **res, "respostas_gravadas": regs}
    SAIDA.write_text(json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(res["contagens"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
