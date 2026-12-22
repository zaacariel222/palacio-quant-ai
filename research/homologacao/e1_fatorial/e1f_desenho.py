"""E1 fatorial (PREPARACAO; nenhuma chamada de API): bracos, prompts, calculadora externa, itens ineditos, custos e protocolo congelado por hash.

O E1 original (M10_TREINAMENTO_SEM_API_E_ORCAMENTO.md, sec. 3) comparava "formato atual" x "calcular antes" (justificativa antes da resposta + resultado da
calculadora devolvido ao agente). Esse 'pacote' mistura TRES coisas (ordem dos campos, ferramenta, instrucao): um ganho nao diz qual delas o causou.
Aqui cada uma e separada (ver docs/homologacao/E1_FATORIAL.md). O protocolo anterior NAO e alterado: este e um arquivo novo (e1f_protocolo.json + .sha256).

Uso:  python e1f_desenho.py            -> recalcula custos e (re)grava e1f_protocolo.json e e1f_protocolo.sha256
      python e1f_desenho.py --conferir -> so confere o hash gravado (exit 1 se divergir)
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import operator
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.cognicao import bateria_t as B  # noqa: E402

AQUI = Path(__file__).resolve().parent
PROTOCOLO = AQUI / "e1f_protocolo.json"
HASH = AQUI / "e1f_protocolo.sha256"
MODELO = "claude-haiku-5-5"                  # o mesmo modelo unico da 24-T (config/models.yaml: preco 0,1 / 0,5 US$ por milhao de tokens)
PRECO_MTOK = (0.1, 0.5)
ORCAMENTO_SAIDA_ITEM_BRACO = 700            # tokens de SAIDA somados nas rodadas de um item em um braco (igual ao max_tokens da 24-T e da producao)
MAX_RODADAS_FERRAMENTA = 2                  # chamadas extras (alem da primeira) permitidas em braco com ferramenta
SEMENTE_ITENS = "e1f-2026-12-22"             # NUNCA 24t-A (avaliacao) nem 24t-HOLDOUT (reservado)
DIMS = ("matematica", "calibracao")
AGENTES_PILOTO = ("MAGNUS",)
AGENTES_PRINCIPAL = ("MAGNUS", "CHALLENGER", "SUPERVISOR")        # os 3 de pior acerto aritmetico na 24-T (55/90 = 0,61 combinado)
N_PILOTO_POR_DIM, N_PRINCIPAL_POR_DIM = 12, 40
DEFF = 1 + (3 - 1) * 0.40                    # 3 agentes no mesmo item, correlacao ~0,40 (M10: 0,33 a 0,47)
FERRAMENTA = {"name": "calcular", "description": "Avalia uma expressao aritmetica (+, -, *, /, **, parenteses; ponto como separador decimal, sem separador de milhar). Nao conhece o enunciado.",
              "input_schema": {"type": "object", "properties": {"expressao": {"type": "string"}}, "required": ["expressao"]}}
INSTRUCAO = "\n\nAntes de responder, escreva a conta e use a ferramenta 'calcular' em cada operacao; copie para 'resposta' o valor devolvido pela ferramenta."
FORMATO_O1 = ('\n\nResponda SOMENTE com um objeto JSON, preenchendo os campos NESTA ORDEM: {"justificativa": "até 30 palavras", "resposta": valor ou null, '
              '"abstencao": true ou false, "lista": [...], "ids": [...], "confianca": número de 0 a 1}. Use abstencao=true e resposta=null quando os dados não bastarem.')

# fatores: ordem (0 = 'resposta' primeiro, formato original; 1 = 'justificativa' primeiro, MESMO limite de 30 palavras), ferramenta (calculadora externa generica),
# instrucao (texto que manda calcular antes e usar a ferramenta). So existem ferramenta+instrucao juntas: a instrucao SEM ferramenta nao e testada (ver doc).
BRACOS = {
    "A": {"ordem": 0, "ferramenta": 0, "instrucao": 0, "descricao": "formato original da 24-T"},
    "B": {"ordem": 1, "ferramenta": 0, "instrucao": 0, "descricao": "so a ordem dos campos (justificativa antes da resposta, mesmas 30 palavras)"},
    "C": {"ordem": 0, "ferramenta": 1, "instrucao": 0, "descricao": "so a ferramenta disponivel (formato original, sem mandar usar)"},
    "BC": {"ordem": 1, "ferramenta": 1, "instrucao": 0, "descricao": "ordem + ferramenta (sem instrucao)"},
    "D": {"ordem": 0, "ferramenta": 1, "instrucao": 1, "descricao": "ferramenta + instrucao alterada, ordem original"},
    "F": {"ordem": 1, "ferramenta": 1, "instrucao": 1, "descricao": "pacote do E1 original: ordem + ferramenta + instrucao"},
}
# contrastes: (id, novo, base, papel, hipotese). 'primario' entra na familia de Holm.
CONTRASTES = [
    ("P1", "B", "A", "primario", "H_ordem: mudar so a ordem dos campos eleva o acerto"),
    ("P2", "C", "A", "primario", "H_ferramenta: so ter a calculadora disponivel eleva o acerto"),
    ("P3", "D", "C", "primario", "H_instrucao: dado que a ferramenta existe, mandar calcular/usar eleva o acerto"),
    ("P4", "F", "A", "primario", "H_pacote: replica a pergunta do E1 original (pacote inteiro contra o formato atual)"),
    ("S1", "BC", "B", "secundario", "ferramenta dado a nova ordem"),
    ("S2", "BC", "C", "secundario", "ordem dado a ferramenta"),
    ("S3", "F", "BC", "secundario", "instrucao dado ordem nova + ferramenta"),
    ("S4", "BC", "A", "secundario", "ordem + ferramenta contra o original"),
    ("S5", "F", "D", "secundario", "ordem dado ferramenta + instrucao"),
    ("S6", "D", "A", "secundario", "ferramenta + instrucao, ordem original"),
]
INTERACAO = {"id": "I1", "definicao": "(BC - C) - (B - A): a ordem muda o efeito da ferramenta?", "papel": "exploratorio (contraste de segunda ordem; sem poder para efeito < ~0,22 com 80 itens x 3 agentes)"}


# ------------------------------------------------------------------ calculadora externa (AST com lista branca; nunca eval)
_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}
_UN = {ast.USub: operator.neg, ast.UAdd: operator.pos}


def calcular(expressao: str) -> str:
    """Executor da ferramenta 'calcular'. Deterministico; NAO conhece o enunciado nem o gabarito; vírgula e erro (nao se adivinha a intencao)."""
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
        raise ValueError("so aritmetica")
    try:
        if not isinstance(expressao, str) or len(expressao) > 300 or "," in expressao:
            raise ValueError("use ponto como separador decimal e ate 300 caracteres")
        v = go(ast.parse(expressao.strip(), mode="eval").body)
        if not math.isfinite(v):
            raise ValueError("resultado nao finito")
        return f"{v:.10g}"
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError) as e:
        return f"erro: {e}"


# ------------------------------------------------------------------ prompts por braco (so o texto do usuario muda; modelo, itens, orcamento de saida sao iguais)
def prompt_usuario(item: B.ItemT, braco: str) -> str:
    if not item.prompt.endswith(B.FORMATO_T):
        raise ValueError("prompt do item sem o sufixo de formato esperado")
    base = item.prompt[: -len(B.FORMATO_T)]
    b = BRACOS[braco]
    return base + (FORMATO_O1 if b["ordem"] else B.FORMATO_T) + (INSTRUCAO if b["instrucao"] else "")


def tools_do_braco(braco: str) -> list[dict]:
    return [FERRAMENTA] if BRACOS[braco]["ferramenta"] else []


# ------------------------------------------------------------------ itens ineditos
def _excluir() -> frozenset:
    A = B.gerar_t("24t-A", 15)
    H = B.gerar_t("24t-HOLDOUT", 15, excluir=frozenset({i.prompt for i in A} | {i.prompt_b for i in A if i.prompt_b}))
    return frozenset({i.prompt for i in A + H} | {i.prompt_b for i in A + H if i.prompt_b})


def gerar_itens(por_dim: int, semente: str = SEMENTE_ITENS) -> list[B.ItemT]:
    """matematica + calibracao; prompts disjuntos da 24t-A e do holdout. `gerar_t` percorre as 12 dimensoes; so as duas aritmeticas sao usadas."""
    todos = B.gerar_t(semente, por_dim, excluir=_excluir())
    return [i for i in todos if i.dim in DIMS]


def particionar(itens: list[B.ItemT]) -> dict:
    """piloto = primeiros 12 de cada dimensao; principal = os 40 seguintes (disjuntos: o piloto nao contamina o principal)."""
    por = {d: [i for i in itens if i.dim == d] for d in DIMS}
    pil = [i for d in DIMS for i in por[d][:N_PILOTO_POR_DIM]]
    pri = [i for d in DIMS for i in por[d][N_PILOTO_POR_DIM:N_PILOTO_POR_DIM + N_PRINCIPAL_POR_DIM]]
    return {"piloto": pil, "principal": pri}


def hash_itens(itens: list[B.ItemT]) -> str:
    return hashlib.sha256(json.dumps([[i.id, i.dim, i.prompt, i.esperado] for i in itens], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


# ------------------------------------------------------------------ custos (PREMISSAS declaradas; nada aqui foi medido para estes bracos)
def tokens_base() -> tuple[float, float]:
    """entrada/saida medias de matematica e calibracao no livro 24-T (agregado versionado em m10_custos_chamada.json): 474,0 / 229,05."""
    d = json.loads((RAIZ / "docs/homologacao/dados/m10_custos_chamada.json").read_text(encoding="utf-8"))["por_dimensao"]
    return ((d["matematica"]["entrada_media"] + d["calibracao"]["entrada_media"]) / 2, (d["matematica"]["saida_media"] + d["calibracao"]["saida_media"]) / 2)


PREMISSAS = {
    "tokens_descricao_da_ferramenta_na_entrada": 120, "tokens_instrucao_na_entrada": 40, "expressoes_por_item": 3, "tokens_saida_por_chamada_de_ferramenta": 60,
    "tokens_entrada_por_resultado_da_ferramenta": 25, "rodadas_de_ferramenta_esperadas": 1, "fator_saida_final_com_instrucao": 1.5, "fator_saida_final_ordem_nova": 1.0,
    "pior_caso_entrada": 1.3, "pior_caso_saida_por_item_braco": ORCAMENTO_SAIDA_ITEM_BRACO,
}


def _c(ent: float, sai: float) -> float:
    return (ent * PRECO_MTOK[0] + sai * PRECO_MTOK[1]) / 1e6


def custo_item_braco(braco: str) -> dict:
    """Custo esperado e maximo de UM item x agente em UM braco (USD), com o numero de chamadas esperado e maximo."""
    ent, sai = tokens_base()
    P, b = PREMISSAS, BRACOS[braco]
    f_out = P["fator_saida_final_com_instrucao"] if b["instrucao"] else P["fator_saida_final_ordem_nova"] if b["ordem"] else 1.0
    if not b["ferramenta"]:
        esp = _c(ent, sai * f_out)
        return {"chamadas_esperadas": 1, "chamadas_max": 1, "custo_esperado_usd": esp, "custo_max_usd": _c(ent * P["pior_caso_entrada"], ORCAMENTO_SAIDA_ITEM_BRACO)}
    pre = ent + P["tokens_descricao_da_ferramenta_na_entrada"] + (P["tokens_instrucao_na_entrada"] if b["instrucao"] else 0)
    k, tc, tr = P["expressoes_por_item"], P["tokens_saida_por_chamada_de_ferramenta"], P["tokens_entrada_por_resultado_da_ferramenta"]
    esp = _c(pre, k * tc) + _c(pre + k * tc + k * tr, sai * f_out)           # 1 rodada: turno da ferramenta + turno final
    n_max = 1 + MAX_RODADAS_FERRAMENTA
    parte = ORCAMENTO_SAIDA_ITEM_BRACO / n_max
    ctx, mx = pre * P["pior_caso_entrada"], 0.0
    for _ in range(n_max):
        mx += _c(ctx, parte)
        ctx += parte + k * tr
    return {"chamadas_esperadas": 2, "chamadas_max": n_max, "custo_esperado_usd": esp, "custo_max_usd": mx}


def custo_desenho(bracos: list[str], n_itens: int, n_agentes: int) -> dict:
    cs = {b: custo_item_braco(b) for b in bracos}
    m = n_itens * n_agentes
    return {"bracos": bracos, "itens": n_itens, "agentes": n_agentes, "pares_item_agente": m,
            "chamadas_esperadas": m * sum(c["chamadas_esperadas"] for c in cs.values()), "chamadas_max": m * sum(c["chamadas_max"] for c in cs.values()),
            "custo_esperado_usd": round(m * sum(c["custo_esperado_usd"] for c in cs.values()), 4), "custo_max_usd": round(m * sum(c["custo_max_usd"] for c in cs.values()), 4)}


def desenhos() -> dict:
    return {
        "E1_original_A_vs_pacote": custo_desenho(["A", "F"], 51, 3),
        "PILOTO_A_B_C_F": custo_desenho(["A", "B", "C", "F"], 2 * N_PILOTO_POR_DIM, 1),
        "PRINCIPAL_FATORIAL_2x2_A_B_C_BC": custo_desenho(["A", "B", "C", "BC"], 2 * N_PRINCIPAL_POR_DIM, 3),
        "PRINCIPAL_COMPLETO_6_BRACOS": custo_desenho(list(BRACOS), 2 * N_PRINCIPAL_POR_DIM, 3),
    }


# ------------------------------------------------------------------ protocolo congelado
def _sha(b: bytes) -> str:
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def _anteriores() -> dict:
    """Protocolos/experimentos anteriores que este NAO pode alterar: guarda o sha256 deles para um teste detectar mudanca acidental."""
    arqs = ["research/m9/experimento_m9/protocolo.json", "research/fase24/experimento_ae/protocolo.json", "research/homologacao/prospectivo/protocolo_prospectivo.json",
            "config/universidade_cargos.json", "research/fase24/excelencia_24t/congelado_24t.json"]
    return {a: _sha((RAIZ / a).read_bytes()) for a in arqs if (RAIZ / a).exists()}


def montar_protocolo() -> dict:
    itens = gerar_itens(N_PILOTO_POR_DIM + N_PRINCIPAL_POR_DIM)
    part = particionar(itens)
    return {
        "nome": "E1 fatorial (reformulacao do E1 do M10)", "estado": "PREPARADO; NAO EXECUTADO; 0 chamadas pagas; execucao exige autorizacao e chave do proprietario",
        "constantes_em_todos_os_bracos": {"modelo": MODELO, "preco_usd_por_mtok_entrada_saida": list(PRECO_MTOK), "fonte_preco": "config/models.yaml (prices.claude-haiku-5-5)",
                                          "orcamento_saida_por_item_braco_tokens": ORCAMENTO_SAIDA_ITEM_BRACO, "max_rodadas_ferramenta": MAX_RODADAS_FERRAMENTA,
                                          "itens": "mesmos itens, mesmos agentes (mesmo prompt de papel da 24-T), mesma 1 repeticao", "temperatura": "padrao da API, como na 24-T (nao definida)",
                                          "corretor": "palacio.cognicao.bateria_t.corrigir_t (criterios congelados da 24-T)", "ordem_de_execucao": "bracos embaralhados dentro de cada item x agente (semente fixa), intercalados no tempo"},
        "corretor_bateria_t_sha256": _sha((RAIZ / "src/palacio/cognicao/bateria_t.py").read_bytes()),
        "itens": {"semente": SEMENTE_ITENS, "dimensoes": list(DIMS), "excluidos": "todos os prompts da 24t-A e da 24t-HOLDOUT", "piloto_por_dim": N_PILOTO_POR_DIM,
                  "principal_por_dim": N_PRINCIPAL_POR_DIM, "sha256_piloto": hash_itens(part["piloto"]), "sha256_principal": hash_itens(part["principal"]),
                  "n_piloto": len(part["piloto"]), "n_principal": len(part["principal"])},
        "agentes": {"piloto": list(AGENTES_PILOTO), "principal": list(AGENTES_PRINCIPAL)},
        "bracos": BRACOS, "ferramenta": FERRAMENTA, "instrucao": INSTRUCAO, "formato_ordem_nova": FORMATO_O1,
        "contrastes": [{"id": i, "novo": n, "base": b, "papel": p, "hipotese": h} for i, n, b, p, h in CONTRASTES], "interacao": INTERACAO,
        "analise": {"desfecho_primario": "acerto (0/1) pelo corretor congelado; JSON invalido = errado (criterio da 24-T mantido)", "unidade": "item (cluster) x agente",
                    "teste_primario": "permutacao por sinal dos itens (exata, convolucao): diferenca por item somada nos agentes; com 1 agente e exatamente o McNemar exato",
                    "referencia": "McNemar exato por par item x agente (ignora o agrupamento; anti-conservador, so de referencia)",
                    "multiplicidade": "Holm sobre os 4 contrastes primarios (P1-P4); secundarios e interacao: descritivos, Holm sobre os 10 so como referencia",
                    "alfa": 0.05, "sensibilidade_pre_especificada": "acerto lendo o ULTIMO objeto JSON (a 24-T perdeu 9 de 53 erros aritmeticos so por formato)",
                    "descritivos_obrigatorios": ["discordancia D por contraste", "tabela 2x2 por contraste", "taxa de JSON invalido por braco", "chamadas e tokens reais por braco",
                                                 "fracao de expressoes da ferramenta com operandos iguais aos do enunciado (extracao de operandos)", "ferramenta chamada? (por braco)"]},
        "parada": {"antes_de_qualquer_chamada": "protocolo.sha256 conferido; Guarda de gastos reserva o custo MAXIMO antes de cada chamada; recusa acima do teto",
                   "falhas": "5 falhas de rede seguidas interrompem; a execucao e retomavel (livro append-only)", "piloto_decide_o_principal": "o piloto NAO testa hipoteses; so mede D, tokens, chamadas e falhas"},
        "premissas_de_custo_nao_medidas": PREMISSAS, "tokens_base_24T": list(tokens_base()),
        "custos_por_desenho": desenhos(),
        "protocolos_anteriores_intocados_sha256": _anteriores(),
    }


def serializar(p: dict) -> bytes:
    return (json.dumps(p, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")


def gravar() -> str:
    b = serializar(montar_protocolo())
    PROTOCOLO.write_bytes(b)
    h = hashlib.sha256(b).hexdigest()
    HASH.write_bytes((h + "  e1f_protocolo.json\n").encode("ascii"))
    return h


def conferir() -> bool:
    b = PROTOCOLO.read_bytes()
    return hashlib.sha256(b).hexdigest() == HASH.read_text(encoding="ascii").split()[0]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--conferir", action="store_true")
    a = ap.parse_args(argv)
    if a.conferir:
        ok = conferir()
        print("hash confere" if ok else "HASH DIVERGE")
        sys.exit(0 if ok else 1)
    print(gravar())


if __name__ == "__main__":
    main()
