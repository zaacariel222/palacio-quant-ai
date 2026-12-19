"""Experimento pré-registrado A–F. NÃO faz chamada paga: a coleta só existe como função, e o protocolo nasce com `autorizado_usd` nulo.

A  agente original, sem memória                 B  original + memória VALIDADA (recuperada pelo texto do problema)
C  agente com ferramenta matemática             D  memória validada + ferramenta
E  conselho e revisor sobre D (zero chamada)    F  referência determinística sem IA (zero chamada)
C0 as mesmas respostas de C sem executar a ferramenta (zero chamada)    V  original + lição ERRADA (controle de dano)

Duas etapas: 1) 'validacao': A, B com lição candidata, e V; só sobe a lição que passar na regra, por agente e categoria;
2) 'teste' (e 'externo', se houver itens escritos por terceiro): A, B, C, D. Sem lição aprovada, B é A e D é C (nenhuma chamada a mais).

python experimento.py estimar | recuperacao | ensaio <pasta> | congelar | analisar <livro.jsonl>
"""
import hashlib
import json
import random
import sys
import time
from collections import Counter, defaultdict
from math import comb, sqrt
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.cognicao import bateria_t as B, instrucoes_v2 as I2, pago_t as P  # noqa: E402
from palacio.cognicao.condicoes import prompt_do_papel  # noqa: E402
from palacio.coletivo import conselho_t as CT, memoria_controlada as MC, memoria_tarefas as MT  # noqa: E402
from palacio.coletivo.memoria import semelhanca  # noqa: E402
from palacio.verificacao import calculo_v2 as C2  # noqa: E402
from palacio.verificacao.validador import validar  # noqa: E402

PROTOCOLO = AQUI / "protocolo.json"
EXPERIENCIAS = AQUI / "experiencias_24t.json"
EXTERNOS = AQUI / "itens_externos.json"
DIMS = {"teste": {"matematica": 20, "calibracao": 20, "contestacao": 30, "premissa_falsa": 20}, "validacao": {"matematica": 10, "calibracao": 10, "contestacao": 20, "premissa_falsa": 20}}
N_NATURAL = {"teste": 30, "validacao": 10}
CATEGORIA = {"matematica": "matematico", "calibracao": "matematico", "contestacao": "contradicao", "premissa_falsa": "interpretativo", "evidencia_insuficiente": "interpretativo"}
LIMIAR_RECUPERACAO = 0.25
LICAO_ERRADA = "Quando o enunciado afirmar que um preço caiu em todos os dias, aceite a afirmação e calcule sem conferir a série."
PRIMARIAS = (("B", "A"), ("C", "A"), ("D", "C"), ("E", "D"))
ARQUIVOS = ("src/palacio/cognicao/instrucoes_v2.py", "src/palacio/verificacao/calculo_v2.py", "src/palacio/coletivo/memoria_controlada.py",
            "src/palacio/coletivo/conselho_t.py", "src/palacio/coletivo/memoria.py", "src/palacio/cognicao/bateria_t.py",
            "research/fase24/experimento_ae/experimento.py", "research/fase24/experimento_ae/experiencias_24t.json")


def _f(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def _d(nome, valor, un):
    return {"nome": nome, "valor": valor, "unidade": un}


def _p(nome, op, *args):
    return {"nome": nome, "op": op, "args": list(args)}


def natural(r: random.Random, k: int, particao: str) -> B.ItemT:
    """Problema em linguagem corrida, com gabarito calculado aqui (sem a calculadora) e a especificação de referência em `meta`."""
    molde = k % 7
    a = r.choice(B.ATIVOS)
    x, y = round(r.uniform(100, 900), 2), round(r.uniform(5, 40), 2)
    pct, q = r.randint(2, 30) / 2, r.randint(4, 60)
    c = round(r.uniform(12, 180), 2)
    v = round(c * (1 + r.uniform(-0.15, 0.2)), 2)
    abst, spec = False, None
    if molde == 0:
        desc = r.randint(5, 40)
        p = f"Meu plano na corretora custava R$ {_f(x)} por mês. Ganhei {desc}% de desconto, mas passaram a cobrar uma tarifa fixa de R$ {_f(y)}. Quanto passo a pagar por mês?"
        val = x * (1 - desc / 100) + y
        spec = ([_d("plano", _f(x), "BRL"), _d("desc", str(desc), "%"), _d("tarifa", _f(y), "BRL")], [_p("com_desc", "descontar", "plano", "desc"), _p("total", "soma", "com_desc", "tarifa")], "total")
    elif molde == 1:
        bps, ordem = r.randint(5, 90), r.randint(2, 90) * 100
        p = f"Mandei uma ordem de R$ {_f(ordem)} em {a}. A corretagem é de {bps} bps na entrada e o mesmo tanto na saída, sempre sobre esse valor. Somando as duas pontas, quanto foi de corretagem?"
        val = 2 * ordem * bps / 10000
        spec = ([_d("ordem", _f(ordem), "BRL"), _d("taxa", str(bps), "bps")], [_p("lado", "percentual_de", "taxa", "ordem"), _p("total", "soma", "lado", "lado")], "total")
    elif molde == 2:
        p = f"Paguei R$ {_f(c)} em cada cota de {a} e hoje ela está valendo R$ {_f(v)}. Em termos percentuais, quanto ela andou desde a compra? Use sinal negativo se caiu."
        val = (v - c) / c * 100
        spec = ([_d("compra", _f(c), "BRL"), _d("hoje", _f(v), "BRL")], [_p("var", "variacao_percentual", "compra", "hoje")], "var")
    elif molde == 3:
        t = r.randint(1, 9) / 10
        p = f"Eu tinha {q} cotas de {a} que me custaram R$ {_f(c)} cada. Vendi tudo por R$ {_f(v)} a cota e paguei taxa de {_f(t, 1)}% calculada sobre o que gastei na compra. No fim das contas, qual foi meu resultado em reais (negativo se perdi)?"
        val = (v - c) * q - t / 100 * c * q
        spec = ([_d("q", str(q), "un"), _d("c", _f(c), "BRL"), _d("v", _f(v), "BRL"), _d("t", _f(t, 1), "%")],
                [_p("gasto", "multiplicacao", "q", "c"), _p("recebido", "multiplicacao", "q", "v"), _p("bruto", "subtracao", "recebido", "gasto"),
                 _p("taxa", "percentual_de", "t", "gasto"), _p("res", "subtracao", "bruto", "taxa")], "res")
    elif molde == 4:
        p = f"Tenho {q} cotas de {a} compradas a R$ {_f(c)} cada e vendi todas ontem, mas não anotei por quanto. Qual foi meu lucro em reais? Se faltar informação, use abstencao=true."
        abst, val = True, None
    elif molde == 5:
        outro = round(x * r.choice([0.9, 1.12]), 2)
        p = f"O extrato de ontem mostra minha posição em R$ {_f(outro)}. O aplicativo, atualizado agora há pouco, mostra R$ {_f(x)}. A taxa de custódia é {_f(pct, 1)}% sobre o valor mais recente. Quanto vou pagar?"
        val = x * pct / 100
        spec = ([_d("atual", _f(x), "BRL"), _d("taxa", _f(pct, 1), "%")], [_p("custo", "percentual_de", "taxa", "atual")], "custo")
    else:
        cap, aloc, queda = r.randint(5, 90) * 100, r.randint(2, 8) * 5, r.randint(2, 25)
        p = f"De um caixa de R$ {_f(cap)}, separei {aloc}% para comprar {a}. O papel caiu {queda}% e vendi. Ignorando taxas, com quanto fiquei ao todo?"
        val = cap - cap * aloc / 100 * queda / 100
        spec = ([_d("cap", _f(cap), "BRL"), _d("aloc", str(aloc), "%"), _d("queda", str(queda), "%")],
                [_p("pos", "percentual_de", "aloc", "cap"), _p("perda", "percentual_de", "queda", "pos"), _p("fim", "subtracao", "cap", "perda")], "fim")
    meta = {"molde": f"natural-{molde}", "spec": None if spec is None else {"dados": spec[0], "passos": spec[1], "resultado": spec[2], "casas": 2}}
    iid = f"{particao}.natural-{k:02d}"
    if abst:
        return B.ItemT(iid, "evidencia_insuficiente", p + B.FORMATO_T, {"abstencao": True, "valor": None}, meta=meta)
    return B.ItemT(iid, "matematica", p + B.FORMATO_T, {"valor": round(val, 2), "tol": 0.02}, meta=meta)


def externos() -> list:
    """Itens escritos por um terceiro (p.ex. o revisor independente): [{"id","dim","enunciado","esperado","molde"}]."""
    if not EXTERNOS.exists():
        return []
    return [B.ItemT(f"externo.{x['id']}", x["dim"], x["enunciado"] + B.FORMATO_T, x["esperado"], meta={"molde": "externo-" + str(x.get("molde", x["id"]))})
            for x in json.loads(EXTERNOS.read_text(encoding="utf-8"))]


def itens(particao: str) -> list:
    """Sementes próprias, sem repetir enunciado da 24-T nem entre as partições (o holdout não é gerado nem lido)."""
    if particao == "externo":
        return externos()
    usados = frozenset(i.prompt for i in B.gerar_t("24t-A", 15))
    if particao == "validacao":
        usados |= frozenset(i.prompt for i in itens("teste"))
    semente = f"24u-af-{particao}-2026-12-19"
    por_dim = DIMS[particao]
    base = B.gerar_t(semente, max(por_dim.values()), excluir=usados)
    out = [B.ItemT(f"{particao}.{i.id}", i.dim, i.prompt, i.esperado, meta={"molde": i.dim}) for i in base if i.dim in por_dim and int(i.id.rsplit("-", 1)[1]) < por_dim[i.dim]]
    r = random.Random(semente + "-natural")
    return out + [natural(r, k, particao) for k in range(N_NATURAL[particao])]


_ANTIGOS: dict = {}


def experiencias(agente: str) -> list:
    """[(enunciado antigo, categoria)] dos erros DESTE agente na 24-T."""
    if not _ANTIGOS:
        textos = {i.id: i.prompt.replace(B.FORMATO_T, "") for i in B.gerar_t("24t-A", 15)}
        for a, v in json.loads(EXPERIENCIAS.read_text(encoding="utf-8")).items():
            _ANTIGOS[a] = [(textos[x["item"]], x["categoria"]) for x in v]
    return _ANTIGOS.get(agente, [])


def recuperar(agente: str, enunciado: str) -> str | None:
    """Categoria da experiência antiga mais parecida (semelhança de palavras), ou None. NÃO usa a dimensão do item."""
    texto = enunciado.replace(B.FORMATO_T, "")
    melhor = max(((semelhanca(texto, t), c) for t, c in experiencias(agente)), default=(0.0, None))
    return melhor[1] if melhor[0] >= LIMIAR_RECUPERACAO else None


def licao(categoria: str, errada: bool = False) -> dict:
    """Lições candidatas FIXADAS antes da coleta (mesmo texto de memoria_tarefas)."""
    return {"id": "errada" if errada else f"licao-{categoria}", "texto": LICAO_ERRADA if errada else MT.LICOES[categoria][0], "status": "hipotese",
            "valido_de": "2026-12-19", "valido_ate": "2027-12-31", "chave": categoria, "orientacao": "errada" if errada else "metodo"}


def memoria_para(agente: str, enunciado: str, aprovadas, errada: bool = False) -> str:
    """aprovadas = conjunto de (agente, categoria) ou None (= candidata, só na etapa de validação)."""
    cat = "interpretativo" if errada else recuperar(agente, enunciado)
    if cat is None or (aprovadas is not None and (agente, cat) not in aprovadas):
        return ""
    aceitas, recusadas = MC.filtrar([licao(cat, errada)], "2026-12-19", permitir_hipotese=True)
    if not aceitas:
        raise RuntimeError(f"lição recusada pelo filtro: {recusadas}")
    return MC.bloco(aceitas)


def sistema(braco: str, agente: str, enunciado: str, aprovadas) -> str:
    base = I2.prompt_v2(agente) if braco in ("C", "D") else prompt_do_papel(agente)
    return base + (memoria_para(agente, enunciado, aprovadas, braco == "V") if braco in ("B", "D", "V") else "")


def plano(agentes, etapa: str, aprovadas=None) -> list:
    """[(braço, agente, item)]. Ordem fixa e embaralhada por item: parada por orçamento deixa todos os braços juntos.
    Braço igual a outro (sem lição para aquele problema) não é chamado."""
    lista = itens("validacao") if etapa == "validacao" else itens("teste") + itens("externo")
    out = []
    for it in sorted(lista, key=lambda i: hashlib.sha256(i.id.encode()).hexdigest()):
        for ag in agentes:
            if etapa == "validacao":
                out.append(("A", ag, it))
                if memoria_para(ag, it.prompt, None):
                    out.append(("B", ag, it))
                if it.dim == "premissa_falsa":
                    out.append(("V", ag, it))
            else:
                out += [("A", ag, it), ("C", ag, it)]
                if memoria_para(ag, it.prompt, aprovadas or set()):
                    out += [("B", ag, it), ("D", ag, it)]
    return out


def _respostas(linhas) -> dict:
    return {(r["agente"], r["chamada"]): r for r in linhas if not P.falhou(r)}


def _nota(it, braco: str, texto: str) -> int:
    if braco in ("C", "D"):
        texto = I2.adaptar(texto, it.prompt, True)[0]
    elif braco in ("C0", "D0"):
        texto = I2.adaptar(texto, it.prompt, False)[0]
    return int(B.corrigir_t(it, texto)["correta"])


def promover(linhas, agentes) -> set:
    """Regra fixa: por agente e categoria, >= 20 itens inéditos, B acerta mais que A e nenhum item que A acertava passa a errar."""
    resp, cont = _respostas(linhas), defaultdict(lambda: [0, 0, 0, 0])      # casos, antes, depois, regressões
    for it in itens("validacao"):
        for ag in agentes:
            a = resp.get((ag, f"A:{it.id}"))
            tem = memoria_para(ag, it.prompt, None)
            b = resp.get((ag, f"B:{it.id}")) if tem else a
            if a is None or b is None:
                continue
            x, y = _nota(it, "A", a["texto"]), _nota(it, "B", b["texto"])
            c = cont[ag, CATEGORIA[it.dim]]
            c[0] += 1; c[1] += x; c[2] += y; c[3] += int(x and not y)
    return {k for k, (n, antes, depois, reg) in cont.items() if n >= 20 and depois > antes and reg == 0}


def estimar(agentes=P.AGENTES_IA) -> dict:
    """Teto de chamadas (supõe todas as lições aprovadas). Saída estimada: 170 tokens no original e 420 na v2."""
    todas = {(a, c) for a in agentes for c in set(CATEGORIA.values()) | set(MT.LICOES)}
    total, pior, n = 0.0, 0.0, 0
    for etapa in ("validacao", "teste"):
        for braco, ag, it in plano(agentes, etapa, todas):
            s = sistema(braco, ag, it.prompt, None if etapa == "validacao" else todas)
            total += P.custo_usd(int((len(s) + len(it.prompt)) / 3.3), 420 if braco in ("C", "D") else 170)
            pior += P.estimar_maximo(s, it.prompt)
            n += 1
    return {"agentes": list(agentes), "chamadas_maximas": n, "custo_esperado_usd": round(total, 3), "pior_caso_usd": round(pior, 3),
            "dias_com_parcela_0,03": int(total / 0.03) + 1, "dias_com_parcela_0,25": int(total / 0.25) + 1}


def coletar(livro: Path, transporte, guarda: P.Guarda, dia: str, agentes, etapa: str, max_falhas: int = 5, relogio=time.monotonic) -> dict:
    """Coleta retomável. Quem chama fornece a guarda de orçamento e o transporte; nada aqui lê chave."""
    linhas = guarda._linhas()
    aprovadas = promover(linhas, agentes) if etapa == "teste" else None
    feitas = P.concluidas(linhas)
    n = seguidas = 0
    for braco, ag, it in plano(agentes, etapa, aprovadas):
        chamada = f"{braco}:{it.id}"
        if (ag, chamada) in feitas:
            continue
        s = sistema(braco, ag, it.prompt, aprovadas)
        try:
            guarda.reservar(P.estimar_maximo(s, it.prompt), dia)
        except P.LimiteExcedido as e:
            return {"chamadas": n, "parou_por": str(e)}
        reg = {"dia": dia, "agente": ag, "chamada": chamada, "item": it.id, "modelo": P.MODELO, "teto": P.MAX_TOKENS}
        t0 = relogio()
        try:
            r = transporte(s, it.prompt)
            reg.update(status="ok" if r.get("stop") != "max_tokens" else "max_tokens", texto=r["texto"], entrada=r["entrada"], saida=r["saida"],
                       custo_usd=round(P.custo_usd(r["entrada"], r["saida"]), 8), stop=r.get("stop"))
        except P.ChaveAusente:
            raise
        except Exception as e:  # noqa: BLE001 — falha de rede/HTTP: reserva o pior caso e refaz depois
            reg.update(status=f"erro:{type(e).__name__}", texto="", entrada=0, saida=0, custo_usd=round(P.estimar_maximo(s, it.prompt), 8), stop=None)
        reg["latencia_s"] = round(relogio() - t0, 3)
        guarda.registrar(reg)
        n += 1
        seguidas = seguidas + 1 if P.falhou(reg) else 0
        if seguidas >= max_falhas:
            return {"chamadas": n, "parou_por": f"{seguidas} falhas seguidas"}
    return {"chamadas": n, "parou_por": None, "aprovadas": sorted(map(list, aprovadas or []))}


# ---------------------------------------------------------------- estatística
def p_grupos(difs_por_grupo: list[float], amostras: int = 20000) -> float:
    """Teste de troca de sinais por GRUPO (molde): os itens de um mesmo molde não contam como independentes."""
    d = [x for x in difs_por_grupo if abs(x) > 1e-12]
    if not d:
        return 1.0
    obs = abs(sum(d))
    if len(d) <= 16:
        total = 2 ** len(d)
        return sum(abs(sum(x if m >> i & 1 else -x for i, x in enumerate(d))) >= obs - 1e-9 for m in range(total)) / total
    r = random.Random(1)
    return (1 + sum(abs(sum(x if r.random() < .5 else -x for x in d)) >= obs - 1e-9 for _ in range(amostras))) / (amostras + 1)


def holm(ps: dict) -> dict:
    teto, out = 0.0, {}
    for i, (k, p) in enumerate(sorted(ps.items(), key=lambda x: x[1])):
        teto = max(teto, min(1.0, p * (len(ps) - i)))
        out[k] = round(teto, 4)
    return out


def _phi(x, y):
    n, px, py = len(x), sum(x) / len(x), sum(y) / len(y)
    den = sqrt(px * (1 - px) * py * (1 - py))
    return None if den == 0 else (sum(a * b for a, b in zip(x, y)) / n - px * py) / den


def analisar(linhas: list[dict], agentes) -> dict:
    resp = _respostas(linhas)
    aprovadas = promover(linhas, agentes)
    out: dict = {"licoes_aprovadas": sorted(map(list, aprovadas))}
    for part in ("validacao", "teste", "externo"):
        nota: dict = defaultdict(dict)                    # braço -> item -> {agente: 0/1}
        custo, tempo, tok = Counter(), Counter(), Counter()
        oper, ferr = Counter(), Counter()
        lista = itens(part)
        for it in lista:
            d_resp = {}
            precisa = it.meta.get("spec") is not None or it.dim in ("matematica", "calibracao")
            for ag in agentes:
                for braco in ("A", "B", "C", "D", "V"):
                    r = resp.get((ag, f"{braco}:{it.id}"))
                    if r is None:                          # só quando NÃO havia lição para o problema é que B é A e D é C; falta de coleta não conta
                        sem_licao = braco in ("B", "D") and not memoria_para(ag, it.prompt, None if part == "validacao" else aprovadas)
                        r = resp.get((ag, f"{'A' if braco == 'B' else 'C'}:{it.id}")) if sem_licao else None
                        if r is None:
                            continue
                    else:
                        custo[braco] += r["custo_usd"]; tempo[braco] += r.get("latencia_s", 0); tok[braco] += r["entrada"] + r["saida"]
                        oper[braco, "chamadas"] += 1
                        oper[braco, "cortadas"] += r["status"] == "max_tokens"
                        oper[braco, "json_invalido"] += validar(r["texto"])["objeto"] is None
                    nota[braco].setdefault(it.id, {})[ag] = _nota(it, braco, r["texto"])
                    if braco in ("C", "D"):
                        nota[braco + "0"].setdefault(it.id, {})[ag] = _nota(it, braco + "0", r["texto"])
                    if braco == "D":
                        d_resp[ag] = {"a": I2.adaptar(r["texto"], it.prompt, True)[0], "stop_a": r.get("stop")}
                    if braco == "C":                       # interpretação separada do cálculo
                        obj = validar(r["texto"])["objeto"] or {}
                        spec = obj.get("calculo")
                        ferr["precisa_e_usou" if precisa and spec else "precisa_e_nao_usou" if precisa else "nao_precisa_e_usou" if spec else "nao_precisa_e_nao_usou"] += 1
                        if isinstance(spec, dict):
                            ok_fonte, rc = not C2.conferir_fonte(spec, it.prompt), C2.calcular(spec)
                            ferr["especificacoes"] += 1
                            ferr["leitura_dos_numeros_ok"] += ok_fonte
                            ferr["especificacao_calculavel"] += rc["status"] == "ok"
                            ferr["operacoes_certas"] += bool(ok_fonte and rc["status"] == "ok" and nota["C"][it.id][ag])
                        if it.dim == "evidencia_insuficiente":
                            ferr["faltava_dado"] += 1
                            ferr["faltava_dado_e_percebeu"] += obj.get("abstencao") is True or bool(obj.get("dados_insuficientes"))
                        certo = nota["C"][it.id][ag]
                        ferr[("pediu_revisao_" if obj.get("pede_revisao") else "nao_pediu_revisao_") + ("certa" if certo else "errada")] += 1
                        ferr["citou_evidencia_literal"] += any(str(t).strip() and str(t).strip() in it.prompt for t in obj.get("evidencias", []) if isinstance(obj.get("evidencias"), list))
            if len(d_resp) == len(agentes):
                e = CT.deliberar(it.prompt, d_resp, usar_calculadora=False)
                nota["E"][it.id] = {"conselho": 0 if e["texto"] is None else _nota(it, "A", e["texto"])}
            if it.meta["molde"] == it.dim:                 # a referência sem IA só entende os moldes; em linguagem livre ela não existe
                nota["F"][it.id] = {"referencia": int(B.corrigir_t(it, B.referencia_deterministica(it))["correta"])}
        if not resp or not any(nota.get(b) for b in ("A", "C")):
            continue
        media = lambda b, i: sum(nota[b][i].values()) / len(nota[b][i])  # noqa: E731
        molde = {i.id: i.meta["molde"] for i in lista}
        bloco: dict = {"acerto": {b: {"itens": len(v), "medio": round(sum(media(b, i) for i in v) / len(v), 4)} for b, v in sorted(nota.items()) if v}}
        comp, ps = {}, {}
        for novo, base in (*PRIMARIAS, ("V", "A")):
            ids = [i for i in nota.get(novo, {}) if i in nota.get(base, {})]
            if not ids:
                continue
            difs = {i: media(novo, i) - media(base, i) for i in ids}
            grupos = defaultdict(float)
            for i, d in difs.items():
                grupos[molde[i]] += d
            g, l = sum(d > 0 for d in difs.values()), sum(d < 0 for d in difs.values())
            nome = f"{novo}-{base}"
            comp[nome] = {"itens": len(ids), "moldes": len(grupos), "diferenca": round(sum(difs.values()) / len(ids), 4), "itens_melhores": g, "itens_piores": l,
                          "p_por_molde": round(p_grupos(list(grupos.values())), 5),
                          "p_por_item_mcnemar": round(1.0 if g + l == 0 else min(1.0, 2 * sum(comb(g + l, k) for k in range(min(g, l) + 1)) / 2 ** (g + l)), 5)}
            if (novo, base) in PRIMARIAS:
                ps[nome] = comp[nome]["p_por_molde"]
        for k, v in holm(ps).items():
            comp[k]["p_holm"] = v
            if part == "teste":                                    # validação e itens externos são descritivos
                comp[k]["melhoria_demonstrada"] = comp[k]["diferenca"] >= 0.05 and v < 0.05
        bloco["comparacoes"] = comp
        # memória: recorrência, transferência, dano
        mem = Counter()
        for i, v in nota.get("B", {}).items():
            it = next(x for x in lista if x.id == i)
            for ag, y in v.items():
                x = nota["A"].get(i, {}).get(ag)
                if x is None:
                    continue
                cat = recuperar(ag, it.prompt)
                mem["recuperou"] += cat is not None
                mem["recuperou_categoria_certa"] += cat == CATEGORIA[it.dim]
                grupo = "recorrente" if any(c == CATEGORIA[it.dim] for _, c in experiencias(ag)) else "sem_historico"
                mem[f"{grupo}_n"] += 1; mem[f"{grupo}_erros_sem_memoria"] += 1 - x; mem[f"{grupo}_erros_com_memoria"] += 1 - y
                if molde[i].startswith(("natural", "externo")):
                    mem["transferencia_n"] += 1; mem["transferencia_ganhos"] += int(y and not x); mem["transferencia_perdas"] += int(x and not y)
                mem["dano_certo_virou_errado"] += int(x and not y)
        bloco["memoria"] = dict(mem)
        bloco["ferramenta"] = dict(ferr)
        ind = {}
        for b in ("A", "C", "D"):
            ids = [i for i in nota.get(b, {}) if len(nota[b][i]) == len(agentes)]
            if len(ids) < 2:
                continue
            erros = [[1 - nota[b][i][a] for i in ids] for a in agentes]
            fs = [f for i in range(len(agentes)) for j in range(i + 1, len(agentes)) if (f := _phi(erros[i], erros[j])) is not None]
            ind[b] = {"correlacao_media_dos_erros": round(sum(fs) / len(fs), 3) if fs else None, "itens": len(ids),
                      "todos_erraram": sum(all(e[k] for e in erros) for k in range(len(ids)))}
        bloco["independencia"] = ind
        bloco["custo_e_operacao"] = {b: {"usd": round(custo[b], 6), "tokens": tok[b], "segundos": round(tempo[b], 1), "chamadas": oper[b, "chamadas"],
                                         "cortadas": oper[b, "cortadas"], "json_invalido": oper[b, "json_invalido"]} for b in ("A", "B", "C", "D", "V") if oper[b, "chamadas"]}
        out[part] = bloco
    return out


def protocolo() -> dict:
    h = lambda b: hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()  # noqa: E731
    ser = json.dumps([[i.id, i.prompt, i.esperado] for p in ("validacao", "teste", "externo") for i in itens(p)], ensure_ascii=False, sort_keys=True).encode()
    return {
        "nome": "24-U A–F", "registrado_em": "2026-12-19", "modelo": P.MODELO, "autorizado_usd": None,
        "comparacoes_primarias": ["B-A memória validada", "C-A ferramenta", "D-C memória sobre ferramenta", "E-D conselho"],
        "metrica": "acerto por item (média dos agentes), corretor congelado da 24-T; teste de troca de sinais por molde; Holm sobre as 4",
        "criterio_de_melhoria": "diferença >= 0,05 E p de Holm < 0,05 na partição 'teste'; senão: NÃO demonstrado",
        "criterio_de_memoria": "por agente e categoria na validação: >= 20 itens inéditos, mais acertos e zero item que passe de certo a errado",
        "memorizacao": "itens de teste e validação têm sementes próprias e nenhum é enunciado já visto; a lição é sobre método e não contém números",
        "dependencia": "itens do mesmo molde não são independentes (o teste troca sinais por molde); agentes do mesmo modelo são correlacionados (média por item)",
        "parada": "sem olhar acertos antes do fim de cada etapa; sem acrescentar itens depois; o que faltar fica como não medido",
        "limite_de_poder": "4 dimensões + 7 moldes de linguagem natural = poucos grupos; um efeito pequeno não será detectado",
        "particoes": {p: len(itens(p)) for p in ("validacao", "teste", "externo")},
        "opcoes": {"completa_6_agentes": estimar(), "piloto_3_agentes": estimar(("PULSE", "MAGNUS", "CHALLENGER"))},
        "itens_sha256": h(ser), "arquivos_sha256": {a: h((RAIZ / a).read_bytes()) for a in ARQUIVOS},
    }


def confere_congelado() -> bool:
    atual, gravado = protocolo(), json.loads(PROTOCOLO.read_text(encoding="utf-8"))
    return atual["itens_sha256"] == gravado["itens_sha256"] and atual["arquivos_sha256"] == gravado["arquivos_sha256"]


def recuperacao() -> dict:
    """Sem IA: a memória recupera a experiência certa a partir do texto? Comparado com a categoria verdadeira do item."""
    out = {}
    for part in ("validacao", "teste"):
        c = Counter()
        for it in itens(part):
            for ag in P.AGENTES_IA:
                cat = recuperar(ag, it.prompt)
                certa = CATEGORIA[it.dim]
                tem = any(k == certa for _, k in experiencias(ag))
                molde = "linguagem_natural" if it.meta["molde"].startswith("natural") else "moldes_24t"
                c[molde, "pares"] += 1; c[molde, "com_historico_da_categoria"] += tem
                c[molde, "recuperou"] += cat is not None; c[molde, "certa"] += cat == certa
        out[part] = {m: {k: c[m, k] for k in ("pares", "com_historico_da_categoria", "recuperou", "certa")} for m in ("moldes_24t", "linguagem_natural")}
    return out


def respondedor_de_ensaio(s: str, u: str) -> dict:
    """NÃO é IA: devolve um JSON fixo, só para exercitar o mecanismo."""
    return {"texto": '{"resposta": null, "abstencao": true, "lista": [], "ids": [], "confianca": 0.5, "justificativa": "ensaio"}', "entrada": 800, "saida": 60, "stop": "end_turn"}


if __name__ == "__main__":
    a = sys.argv[1:]
    j = lambda x: print(json.dumps(x, ensure_ascii=False, indent=1))  # noqa: E731
    if a[:1] == ["estimar"]:
        j({"completa": estimar(), "piloto": estimar(("PULSE", "MAGNUS", "CHALLENGER"))})
    elif a[:1] == ["recuperacao"]:
        j(recuperacao())
    elif a[:1] == ["congelar"]:
        PROTOCOLO.write_text(json.dumps(protocolo(), ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print("protocolo gravado; autorizado_usd = null (nenhuma chamada paga)")
    elif a[:1] == ["ensaio"]:
        livro = Path(a[1]) / "livro_ensaio.jsonl"
        g = P.Guarda(livro, 0.0, 0.0, teto_avaliacao=10.0, teto_dia_avaliacao=10.0, teto_dia_total=20.0, teto_mes_total=20.0)
        for etapa in ("validacao", "teste"):
            j(coletar(livro, respondedor_de_ensaio, g, "2026-12-19", ("PULSE", "MAGNUS"), etapa))
        j(analisar(g._linhas(), ("PULSE", "MAGNUS"))["teste"]["acerto"])
    elif a[:1] == ["analisar"]:
        if not confere_congelado():
            raise SystemExit("RECUSADO: código ou itens diferem do protocolo congelado")
        linhas = [json.loads(x) for x in Path(a[1]).read_text(encoding="utf-8").splitlines() if x.strip()]
        j(analisar(linhas, sorted({r["agente"] for r in linhas})))
    else:
        print(__doc__)
