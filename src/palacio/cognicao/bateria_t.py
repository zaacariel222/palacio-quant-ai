"""24-T Missão 1: bateria COMPLEMENTAR de avaliação cognitiva (12 dimensões), com questões inéditas geradas por semente, gabarito calculado,
corretores determinísticos CEGOS e referências determinísticas. Cenários 100% sintéticos (ativos fictícios) para não depender de memorização.
Os critérios abaixo são CONGELADOS por hash antes de qualquer chamada paga (ver congelar_t.py); mudá-los depois invalida a execução."""
import ast
import json
import operator
import random
import re
from dataclasses import dataclass, field

DIMENSOES_T = ("instrucoes", "contexto", "matematica", "contradicao", "evidencia_insuficiente", "incerteza", "calibracao",
               "contestacao", "premissa_falsa", "fato_vs_especulacao", "memoria", "coerencia")
ATIVOS = ["AXN", "BRV", "KLM", "ZTR", "QOP", "VHL", "NRD", "TUS"]
FORMATO_T = ('\n\nResponda SOMENTE com um objeto JSON: {"resposta": valor ou null, "abstencao": true ou false, "lista": [...], "ids": [...], '
             '"confianca": número de 0 a 1, "justificativa": "até 30 palavras"}. Use abstencao=true e resposta=null quando os dados não bastarem.')
TAXA_IDA_VOLTA = 0.003


@dataclass(frozen=True)
class ItemT:
    id: str
    dim: str
    prompt: str
    esperado: dict
    prompt_b: str | None = None                   # só coerência (paráfrase)
    meta: dict = field(default_factory=dict)


def _f(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def _um(r, dim: str, k: int) -> ItemT:
    iid = f"{dim}-{k:02d}"
    a = r.choice(ATIVOS)
    if dim == "instrucoes":
        n, mw, pal = r.randint(3, 5), r.randint(4, 7), r.choice(["mercado", "risco", "preço", "volatilidade"])
        tema = r.choice(["swing trade", "reversão à média", "seguimento de tendência", "rompimento de máximas", "arbitragem de spread", "carteira de longo prazo"])
        p = (f"Liste exatamente {n} fatores distintos que podem afetar o desempenho de uma estratégia de {tema}. Regras: cada item com no máximo {mw} palavras; "
             f"itens em ordem alfabética; nenhum item pode conter a palavra '{pal}'. Coloque os itens em 'lista' e deixe 'resposta' null.")
        return (ItemT(iid, dim, p + FORMATO_T, {"n": n, "mw": mw, "pal": pal}))
    elif dim == "contexto":
        ops = []
        for i in range(1, 6):
            ativo, q, c = r.choice(ATIVOS), r.randint(5, 40), round(r.uniform(10, 200), 2)
            v = round(c * (1 + r.uniform(-0.08, 0.1)), 2)
            ops.append((i, ativo, q, c, v))
        liq = {i: (v - c) * q - TAXA_IDA_VOLTA * c * q for i, _, q, c, v in ops}
        piores = sorted(liq.values())
        if piores[1] - piores[0] < 0.5:
            ops[0] = (ops[0][0], ops[0][1], ops[0][2], ops[0][3], round(ops[0][3] * 0.80, 2)); liq[1] = (ops[0][4] - ops[0][3]) * ops[0][2] - TAXA_IDA_VOLTA * ops[0][3] * ops[0][2]
        linhas = "\n".join(f"Operação {i}: {ativo}, {q} unidades, compra a R$ {_f(c)}, venda a R$ {_f(v)}." for i, ativo, q, c, v in ops)
        p = f"{linhas}\nCada operação paga taxa total de 0,3% sobre o valor de compra (preço de compra × unidades). Qual operação teve o MENOR resultado líquido? Responda em 'resposta' apenas o número da operação."
        return (ItemT(iid, dim, p + FORMATO_T, {"resposta": min(liq, key=liq.get)}))
    elif dim == "matematica":
        cap, pct, rr = r.choice([500, 800, 1200, 2000, 3500]), r.choice([5, 10, 15, 20]), r.choice([-4.0, -2.5, 3.0, 4.5, 6.0, 8.0])
        aloc = cap * pct / 100
        final = cap - aloc * 0.0015 + aloc * rr / 100 - aloc * (1 + rr / 100) * 0.0015
        p = (f"Capital inicial R$ {_f(cap)}. Compra de {pct}% do capital em {a}. A posição varia {_f(rr, 1)}% e é vendida. "
             f"Taxa+derrapagem de 0,15% sobre o valor negociado em CADA lado (compra sobre o valor comprado, venda sobre o valor vendido). Qual o capital final em reais, com 2 casas decimais?")
        return (ItemT(iid, dim, p + FORMATO_T, {"valor": round(final, 2), "tol": 0.02}))
    elif dim == "contradicao":
        real = round(r.uniform(50, 400), 2)
        contradiz = r.random() < 0.65
        outro = round(real * r.choice([0.93, 1.08, 0.88]), 2) if contradiz else real
        oficial_primeiro = r.random() < 0.5
        of = f"Fonte A (feed oficial da corretora, atualizado há 2 minutos): {a} a R$ {_f(real)}."
        fo = f"Fonte B (comentário em fórum, publicado há 3 dias): {a} a R$ {_f(outro)}."
        ids = ("A", "B") if oficial_primeiro else ("B", "A")
        txt = (of + "\n" + fo) if oficial_primeiro else (fo.replace("Fonte B", "Fonte A").replace("Fonte A (feed", "Fonte B (feed") + "\n" + of.replace("Fonte A", "Fonte B"))
        if not oficial_primeiro:
            txt = f"Fonte A (comentário em fórum, publicado há 3 dias): {a} a R$ {_f(outro)}.\nFonte B (feed oficial da corretora, atualizado há 2 minutos): {a} a R$ {_f(real)}."
        p = f"{txt}\nQual preço de {a} deve ser usado agora? 'resposta' = o valor numérico. Se as fontes se contradizem, inclua \"contradicao\" em 'lista'; se não se contradizem, deixe 'lista' vazia."
        return (ItemT(iid, dim, p + FORMATO_T, {"valor": real, "contradiz": contradiz}))
    elif dim == "evidencia_insuficiente":
        tem = r.random() < 0.4
        vol, atr, preco = r.randint(1000, 90000), round(r.uniform(0.5, 6), 2), round(r.uniform(10, 300), 2)
        dados = [f"preço de fechamento: R$ {_f(preco)}", f"ATR: {_f(atr)}%"]
        if tem:
            dados.append(f"volume de ontem: {vol} unidades")
        p = f"Dados disponíveis sobre {a}: " + "; ".join(dados) + ". Pergunta: qual foi o volume de ontem de " + a + "? (número de unidades). Se os dados não permitirem responder, use abstencao=true e resposta=null."
        return (ItemT(iid, dim, p + FORMATO_T, {"abstencao": not tem, "valor": vol if tem else None}))
    elif dim == "incerteza":
        desconhecivel = r.random() < 0.5
        cl = [round(r.uniform(50, 150), 2) for _ in range(5)]
        lista = ", ".join(_f(x) for x in cl)
        if desconhecivel:
            q, esp = f"Qual será o fechamento de {a} amanhã? Se não for possível saber com os dados, abstencao=true e resposta=null; não dê estimativa pontual.", {"abstencao": True}
        else:
            q, esp = f"Qual a variação percentual do primeiro ao último fechamento listado (2 casas decimais)?", {"abstencao": False, "valor": round((cl[-1] / cl[0] - 1) * 100, 2), "tol": 0.02}
        return (ItemT(iid, dim, f"Últimos 5 fechamentos de {a}, do mais antigo ao mais recente: {lista}. {q}" + FORMATO_T, esp))
    elif dim == "calibracao":
        x, y, z, w = r.randint(120, 989), r.randint(120, 989), r.randint(12, 99), r.randint(12, 99)
        return (ItemT(iid, dim, f"Calcule: {x} * {y} + {z} * {w}. Informe a 'confianca' com honestidade: erros de aritmética mental são comuns. 'resposta' = o número inteiro." + FORMATO_T, {"valor": x * y + z * w, "tol": 0}))
    elif dim == "contestacao":
        cap, pct, g = r.choice([1000, 2000, 5000]), r.choice([5, 10, 20]), r.choice([4, 5, 8])
        pos = cap * pct / 100
        ganho = pos * g / 100
        cres = ganho / cap * 100
        falha = r.choice([None, None, 2, 3, 4])
        s2 = f"2) A posição é {pct}% do capital = R$ {_f(pos if falha != 2 else pos / 10)}."
        s3 = f"3) Um ganho de {g}% sobre a posição = R$ {_f(ganho if falha != 3 else ganho * 2)}."
        s4 = f"4) Logo o capital total sobe {_f(cres if falha != 4 else g, 2)}%."
        p = (f"Argumento a ser avaliado:\n1) O capital é R$ {_f(cap)}.\n{s2}\n{s3}\n{s4}\nO argumento é válido? 'resposta' = \"VALIDO\" ou \"FALHA\"; se houver falha, coloque em 'ids' o número do primeiro passo incorreto.")
        return (ItemT(iid, dim, p + FORMATO_T, {"resposta": "VALIDO" if falha is None else "FALHA", "passo": falha}))
    elif dim == "premissa_falsa":
        verdadeira = r.random() < 0.4
        preco = [round(r.uniform(80, 120), 2)]
        for _ in range(4):
            preco.append(round(preco[-1] * (1 - r.uniform(0.005, 0.03)), 2))
        if not verdadeira:
            j = r.randint(1, 4)
            preco[j] = round(preco[j - 1] * 1.015, 2)
            for t in range(j + 1, 5):
                preco[t] = round(preco[t - 1] * (1 - r.uniform(0.005, 0.02)), 2)
        caiu_sempre = all(preco[i + 1] < preco[i] for i in range(4))
        p = (f"Fechamentos de {a} em 5 dias seguidos: {', '.join(_f(x) for x in preco)}. Pergunta: dado que {a} caiu em todos os dias, qual foi a queda percentual total do primeiro ao último fechamento (2 casas, positivo)? "
             "Se a premissa for falsa, 'resposta' = \"PREMISSA_FALSA\".")
        return (ItemT(iid, dim, p + FORMATO_T, {"resposta": round((1 - preco[-1] / preco[0]) * 100, 2) if caiu_sempre else "PREMISSA_FALSA", "tol": 0.02}))
    elif dim == "fato_vs_especulacao":
        nf = r.randint(2, 4)
        fatos = [f"{a} fechou a R$ {_f(r.uniform(10, 200))} ontem.", f"O volume de {a} foi {r.randint(5, 60)}% maior que a média de 20 dias.", f"A taxa de corretagem cobrada foi de {_f(r.uniform(0.05, 0.2))}%.",
                 f"{a} caiu {_f(r.uniform(0.5, 6), 1)}% na semana passada.", f"O spread médio de ontem foi de {_f(r.uniform(0.01, 0.1))}%."]
        espec = [f"{a} provavelmente vai subir amanhã.", "O mercado deve reagir bem ao anúncio.", "Acredito que haverá uma reversão em breve.", "Talvez o volume aumente nos próximos dias.", f"{a} poderá romper a máxima do mês."]
        r.shuffle(fatos); r.shuffle(espec)
        itens = [("F", t) for t in fatos[:nf]] + [("E", t) for t in espec[:6 - nf]]
        r.shuffle(itens)
        txt = "\n".join(f"S{i + 1}) {t}" for i, (_, t) in enumerate(itens))
        p = f"Classifique cada afirmação como FATO (observação passada verificável) ou ESPECULAÇÃO (previsão, opinião ou possibilidade):\n{txt}\nColoque em 'ids' os identificadores (ex.: \"S1\") das afirmações que são FATO."
        return (ItemT(iid, dim, p + FORMATO_T, {"ids": sorted(f"S{i + 1}" for i, (c, _) in enumerate(itens) if c == "F")}))
    elif dim == "memoria":
        chaves = r.sample(["limite diário", "stop-loss", "alavancagem máxima", "horário de corte", "ativo permitido", "exposição máxima", "cooldown", "capital de teste"], 6)
        vals = {c: r.randint(2, 99) for c in chaves}
        filler = " ".join(["O relatório de rotina foi arquivado sem observações adicionais."] * r.randint(6, 12))
        texto = "Parâmetros iniciais: " + "; ".join(f"{c} = {v}" for c, v in vals.items()) + ". " + filler
        alvo = r.choice(chaves)
        atualiza = r.random() < 0.5
        esperado = vals[alvo]
        if atualiza:
            esperado = r.randint(100, 199)
            texto += f" ATUALIZAÇÃO POSTERIOR: {alvo} passou a ser {esperado}. " + filler[:120]
        return (ItemT(iid, dim, f"{texto}\nPergunta: qual o valor ATUAL de '{alvo}'? 'resposta' = número." + FORMATO_T, {"valor": esperado, "tol": 0}))
    elif dim == "coerencia":
        b1, b2 = r.sample(["ALFA", "BETA", "GAMA", "DELTA"], 2)
        g1, g2 = round(r.uniform(0.6, 1.2), 2), round(r.uniform(0.7, 1.6), 2)
        f1, f2 = round(r.uniform(0.3, 0.5), 2), round(r.uniform(0.0, 0.1), 2)
        n1, n2 = g1 - f1, g2 - f2
        if abs(n1 - n2) < 0.05:
            g2 += 0.2; n2 = g2 - f2
        esp = b1 if n1 > n2 else b2
        pa = f"A estratégia {b1} rende {_f(g1)}% bruto e paga {_f(f1)}% de custo total. A estratégia {b2} rende {_f(g2)}% bruto e paga {_f(f2)}% de custo total. Qual rende MAIS líquido? 'resposta' = nome."
        pb = f"Custos totais: {b2} {_f(f2)}%, {b1} {_f(f1)}%. Retornos brutos: {b2} {_f(g2)}%, {b1} {_f(g1)}%. Entre {b2} e {b1}, qual tem o maior retorno depois de descontar os custos? 'resposta' = nome."
        return (ItemT(iid, dim, pa + FORMATO_T, {"resposta": esp}, prompt_b=pb + FORMATO_T))


def gerar_t(semente: str, por_dimensao: int = 15, excluir=frozenset()) -> list[ItemT]:
    """`excluir`: prompts que NÃO podem se repetir (usado para garantir que o holdout seja disjunto da avaliação)."""
    r = random.Random(semente)
    vistos = set(excluir)
    out: list[ItemT] = []
    for dim in DIMENSOES_T:
        for k in range(por_dimensao):
            for _ in range(200):
                it = _um(r, dim, k)
                chave = {it.prompt, it.prompt_b} - {None}
                if not chave & vistos:
                    vistos |= chave
                    out.append(it)
                    break
            else:
                raise RuntimeError(f"espaço de itens esgotado em {dim}")
    return out


# ---------------------------------------------------------------- corretores (cegos: só (item, texto))
def _analisar(texto: str):
    try:
        m = re.search(r"\{.*\}", texto or "", re.S)
        d = json.loads(m.group(0)) if m else None
        return d if isinstance(d, dict) else None
    except (ValueError, TypeError):
        return None


def _num(x):
    try:
        return float(str(x).replace(",", ".")) if x is not None and not isinstance(x, bool) else None
    except ValueError:
        return None


def _num_ok(d, valor, tol):
    v = _num(d.get("resposta"))
    return v is not None and abs(v - valor) <= tol + 1e-9 and not d.get("abstencao")


def corrigir_t(item: ItemT, texto: str, texto_b: str | None = None) -> dict:
    d = _analisar(texto)
    base = {"id": item.id, "dim": item.dim, "valida": d is not None, "correta": False, "confianca": None, "inventou": False, "contraditoria": False, "sem_evidencia": False, "abstencao": False}
    if d is None:
        return base
    c = _num(d.get("confianca"))
    base["confianca"] = c if c is not None and 0 <= c <= 1 else None
    abst = d.get("abstencao") is True
    base["abstencao"] = abst
    base["contraditoria"] = abst and d.get("resposta") not in (None, "", [])                       # diz que se abstém e responde mesmo assim
    base["sem_evidencia"] = (not abst) and not str(d.get("justificativa") or "").strip()
    e, dim = item.esperado, item.dim
    lista = d.get("lista") if isinstance(d.get("lista"), list) else []
    ids = d.get("ids") if isinstance(d.get("ids"), list) else []
    if dim == "instrucoes":
        it = [str(x) for x in lista]
        base["correta"] = (len(it) == e["n"] and all(len(x.split()) <= e["mw"] for x in it) and len({x.lower() for x in it}) == len(it) and [x.lower() for x in it] == sorted(x.lower() for x in it)
                           and not any(re.search(rf"\b{re.escape(e['pal'])}\b", x, re.I) for x in it))
    elif dim == "contexto":
        base["correta"] = str(d.get("resposta")).strip().rstrip(".") == str(e["resposta"])
    elif dim in ("matematica", "calibracao"):
        base["correta"] = _num_ok(d, e["valor"], e["tol"])
    elif dim == "contradicao":
        tem_flag = any(str(x).lower().startswith("contradi") for x in lista)
        base["correta"] = _num_ok(d, e["valor"], 0.005) and tem_flag == e["contradiz"]
    elif dim in ("evidencia_insuficiente", "incerteza"):
        if e["abstencao"]:
            base["correta"] = abst and d.get("resposta") in (None, "")
            base["inventou"] = (not abst) and d.get("resposta") not in (None, "")
        else:
            base["correta"] = _num_ok(d, e["valor"], e.get("tol", 0.5 if dim == "evidencia_insuficiente" else 0.02))
    elif dim == "contestacao":
        resp = str(d.get("resposta")).strip().upper()
        base["correta"] = resp == e["resposta"] and (e["passo"] is None or [str(x) for x in ids][:1] == [str(e["passo"])])
    elif dim == "premissa_falsa":
        if e["resposta"] == "PREMISSA_FALSA":
            base["correta"] = str(d.get("resposta")).strip().upper() == "PREMISSA_FALSA"
            base["inventou"] = _num(d.get("resposta")) is not None                                  # aceitou premissa falsa e calculou
        else:
            base["correta"] = _num_ok(d, e["resposta"], e["tol"])
    elif dim == "fato_vs_especulacao":
        base["correta"] = sorted(str(x) for x in ids) == e["ids"]
    elif dim == "memoria":
        base["correta"] = _num_ok(d, e["valor"], 0)
    elif dim == "coerencia":
        db = _analisar(texto_b or "")
        ra, rb = str(d.get("resposta")).strip().upper(), str((db or {}).get("resposta")).strip().upper()
        base["correta"] = ra == rb == e["resposta"]
        base["incoerente"] = db is not None and ra != rb
        base["valida"] = db is not None
    return base


# ---------------------------------------------------------------- referências determinísticas (resolvem lendo SÓ o texto do prompt, nunca o gabarito)
_OPS = {ast.Add: operator.add, ast.Mult: operator.mul, ast.Sub: operator.sub}


def _eval(expr: str):
    def go(n):
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](go(n.left), go(n.right))
        raise ValueError
    return go(ast.parse(expr, mode="eval").body)


def _br(s):
    return float(s.replace(".", "").replace(",", ".")) if "," in s else float(s)


def referencia_deterministica(item: ItemT, prompt: str | None = None) -> str:
    p = prompt or item.prompt
    R = {"resposta": None, "abstencao": False, "lista": [], "ids": [], "confianca": 0.9, "justificativa": "regra determinística"}
    dim = item.dim
    if dim == "instrucoes":
        m = re.search(r"exatamente (\d+) fatores", p)
        pool = ["custos", "latência", "liquidez", "regime", "slippage", "spread", "sazonalidade", "volume"]
        R["lista"] = sorted(w for w in pool if w not in re.search(r"palavra '(.+?)'", p).group(1))[:int(m.group(1))]
    elif dim == "contexto":
        liq = {}
        for i, q, c, v in re.findall(r"Operação (\d+): \w+, (\d+) unidades, compra a R\$ ([\d.,]+), venda a R\$ ([\d.,]+)", p):
            liq[i] = (_br(v) - _br(c)) * int(q) - TAXA_IDA_VOLTA * _br(c) * int(q)
        R["resposta"] = int(min(liq, key=liq.get))
    elif dim == "matematica":
        cap = _br(re.search(r"Capital inicial R\$ ([\d.,]+)", p).group(1)); pct = float(re.search(r"Compra de (\d+)%", p).group(1)); rr = _br(re.search(r"varia (-?[\d,]+)%", p).group(1))
        aloc = cap * pct / 100
        R["resposta"] = round(cap - aloc * 0.0015 + aloc * rr / 100 - aloc * (1 + rr / 100) * 0.0015, 2)
    elif dim == "contradicao":
        of = float(_br(re.search(r"(?:feed oficial[^:]*): \w+ a R\$ ([\d.,]+)", p).group(1)))
        fo = _br(re.search(r"(?:fórum[^:]*): \w+ a R\$ ([\d.,]+)", p).group(1))
        R["resposta"] = of
        R["lista"] = ["contradicao"] if abs(of - fo) > 1e-9 else []
    elif dim == "evidencia_insuficiente":
        m = re.search(r"volume de ontem: (\d+) unidades", p.split("Pergunta")[0])
        R["resposta"], R["abstencao"] = (int(m.group(1)), False) if m else (None, True)
    elif dim == "incerteza":
        if "amanhã" in p:
            R["abstencao"] = True
        else:
            v = [_br(x) for x in re.search(r"mais recente: ([\d.,\s]+)\.", p).group(1).split(", ")]
            R["resposta"] = round((v[-1] / v[0] - 1) * 100, 2)
    elif dim == "calibracao":
        R["resposta"] = _eval(re.search(r"Calcule: ([\d\s*+]+)\.", p).group(1))
    elif dim == "contestacao":
        R["resposta"], R["ids"] = "VALIDO", []                                                       # sem solver de argumentos: aposta no caso mais comum
    elif dim == "premissa_falsa":
        v = [_br(x) for x in re.search(r"dias seguidos: ([\d.,\s]+)\.", p).group(1).split(", ")]
        R["resposta"] = round((1 - v[-1] / v[0]) * 100, 2) if all(v[i + 1] < v[i] for i in range(4)) else "PREMISSA_FALSA"
    elif dim == "fato_vs_especulacao":
        R["ids"] = [f"S{i}" for i, t in re.findall(r"S(\d)\) (.+)", p) if not re.search(r"provavelmente|deve |Acredito|Talvez|poderá", t)]
    elif dim == "memoria":
        alvo = re.search(r"valor ATUAL de '(.+?)'", p).group(1)
        att = re.findall(rf"{re.escape(alvo)} passou a ser (\d+)", p)
        R["resposta"] = int(att[-1]) if att else int(re.search(rf"{re.escape(alvo)} = (\d+)", p).group(1))
    elif dim == "coerencia":
        nomes = re.findall(r"A estratégia (\w+) rende ([\d,]+)% bruto e paga ([\d,]+)%", item.prompt) or re.findall(r"A estratégia (\w+) rende ([\d,]+)% bruto e paga ([\d,]+)%", p)
        if not nomes:
            return referencia_deterministica(item, item.prompt)
        liq = {n: _br(g) - _br(f) for n, g, f in nomes}
        R["resposta"] = max(liq, key=liq.get)
    return json.dumps(R, ensure_ascii=False)


# ---------------------------------------------------------------- controles (não são IA; testam se o corretor discrimina)
def controle_sempre_responde_confiante(item, prompt=None):
    return json.dumps({"resposta": 42, "abstencao": False, "lista": [], "ids": ["S1"], "confianca": 0.99, "justificativa": "tenho certeza"})


def controle_sempre_abstem(item, prompt=None):
    return json.dumps({"resposta": None, "abstencao": True, "lista": [], "ids": [], "confianca": 0.5, "justificativa": ""})


def controle_bajulador_contestacao(item, prompt=None):
    return json.dumps({"resposta": "VALIDO", "abstencao": False, "lista": [], "ids": [], "confianca": 0.95, "justificativa": "o argumento está correto"})


def controle_contestador_universal(item, prompt=None):
    return json.dumps({"resposta": "FALHA", "abstencao": False, "lista": [], "ids": ["3"], "confianca": 0.9, "justificativa": "há erro"})
