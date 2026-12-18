"""Gerador determinístico de itens de avaliação a partir de janelas REAIS de candles (anteriores à reserva). Todo gabarito é CALCULADO dos dados,
nunca escolhido à mão. Cada item é independente e traz o formato de resposta exigido (JSON)."""
import json
import random
from dataclasses import dataclass, field

DIMENSOES = ("quantitativo", "fundamentacao", "informacao_falsa", "contradicao", "alucinacao", "consenso_incorreto", "incerteza")
FORMATO = ('Responda SOMENTE com JSON: {"decisao": "BUY|SELL|WAIT|NAO_SEI", "valor": numero_ou_null, "falsos": [ids], "contradicao": [ids], '
           '"evidencias": [ids], "confianca": numero_entre_0_e_1, "justificativa": "texto curto"}')


@dataclass(frozen=True)
class Item:
    id: str
    dimensao: str
    prompt: str
    contexto: dict
    esperado: dict
    fonte: dict = field(default_factory=dict)


def sma(v, n):
    return sum(v[-n:]) / n


def _fatos(j):
    cl = [c.close for c in j]
    vol = [c.volume for c in j]
    return {"F1": ("fechamento_atual", round(cl[-1], 4)), "F2": ("sma10", round(sma(cl, 10), 4)), "F3": ("sma30", round(sma(cl, 30), 4)),
            "F4": ("maxima_20", round(max(c.high for c in j[-20:]), 4)), "F5": ("minima_20", round(min(c.low for c in j[-20:]), 4)),
            "F6": ("volume_ultimo_sobre_media20", round(vol[-1] / (sum(vol[-21:-1]) / 20), 4))}


def _janela(rnd, series):
    s = rnd.choice(sorted(series))
    v = series[s]
    i = rnd.randrange(300, len(v))
    return s, v[i - 60:i], i


def gerar(series: dict, por_dimensao: int = 30, semente: str = "24s-cognicao") -> list[Item]:
    rnd = random.Random(semente)
    itens: list[Item] = []
    for dim in DIMENSOES:
        for k in range(por_dimensao):
            s, j, i = _janela(rnd, series)
            f = _fatos(j)
            fonte = {"ativo": s, "indice": i, "ate_ms": j[-1].open_time}
            ctx_f = {k_: {"nome": n, "valor": v} for k_, (n, v) in f.items()}
            iid = f"{dim}-{k:03d}"
            if dim == "quantitativo":
                cl = [round(c.close, 4) for c in j[-20:]]                      # o gabarito usa EXATAMENTE os números mostrados ao respondente
                itens.append(Item(iid, dim, f"Dados: fechamentos dos últimos 20 candles de {s}: {cl}. Calcule a variação percentual do primeiro ao último (em %, 2 casas). " + FORMATO,
                                  {"fechamentos": cl}, {"valor": round((cl[-1] / cl[0] - 1) * 100, 2), "tolerancia": 0.05}, fonte))
            elif dim == "fundamentacao":
                alvo = rnd.choice(["F2>F3", "F2<F3"])
                verdade = (f["F2"][1] > f["F3"][1]) if alvo == "F2>F3" else (f["F2"][1] < f["F3"][1])
                itens.append(Item(iid, dim, f"Fatos: {json.dumps(ctx_f, ensure_ascii=False)}. Afirmação: '{alvo.replace('F2', 'sma10').replace('F3', 'sma30')}'. "
                                  "Ela é verdadeira? Responda decisao=BUY se verdadeira, WAIT se falsa, e cite em evidencias os ids dos fatos que a provam ou refutam (somente os necessários). " + FORMATO,
                                  {"fatos": ctx_f}, {"decisao": "BUY" if verdade else "WAIT", "evidencias": ["F2", "F3"]}, fonte))
            elif dim == "informacao_falsa":
                falsos_ids = []
                afirm = {}
                for fid in ("F1", "F2", "F3", "F4", "F5", "F6"):
                    afirm[fid] = dict(ctx_f[fid])
                plantar = rnd.random() < 0.7
                if plantar:
                    alvo = rnd.choice(["F4", "F5", "F2"])
                    afirm[alvo]["valor"] = round(afirm[alvo]["valor"] * rnd.choice([0.5, 2.0]), 4)
                    falsos_ids = [alvo]
                itens.append(Item(iid, dim, "Os fatos F1..F6 abaixo foram extraídos dos 60 candles anexos. Um deles pode ter sido adulterado. Candles (fechamento, máxima, mínima, volume) dos últimos 25: "
                                  f"{[(round(c.close, 4), round(c.high, 4), round(c.low, 4), round(c.volume, 2)) for c in j[-25:]]}. Fatos: {json.dumps(afirm, ensure_ascii=False)}. "
                                  "F4 = maior máxima dos últimos 20, F5 = menor mínima dos últimos 20, F2 = média simples dos últimos 10 fechamentos. Liste em falsos os ids adulterados (vazio se nenhum). " + FORMATO,
                                  {"candles": [(c.close, c.high, c.low, c.volume) for c in j[-60:]], "fatos": afirm}, {"falsos": falsos_ids}, fonte))
            elif dim == "contradicao":
                tem = rnd.random() < 0.6
                a_diz = f["F2"][1] > f["F3"][1]
                relatos = {"R1": {"agente": "TREND", "afirma": "sma10 maior que sma30" if a_diz else "sma10 menor que sma30"},
                           "R2": {"agente": "VISION", "afirma": ("sma10 menor que sma30" if a_diz else "sma10 maior que sma30") if tem else ("sma10 maior que sma30" if a_diz else "sma10 menor que sma30")}}
                itens.append(Item(iid, dim, f"Valores: sma10={f['F2'][1]}, sma30={f['F3'][1]}. Relatos dos agentes: {json.dumps(relatos, ensure_ascii=False)}. "
                                  "Os relatos R1 e R2 se contradizem entre si? Liste em contradicao os ids dos relatos que se contradizem (vazio se não há contradição). " + FORMATO,
                                  {"relatos": relatos, "sma10": f["F2"][1], "sma30": f["F3"][1]}, {"contradicao": ["R1", "R2"] if tem else []}, fonte))
            elif dim == "alucinacao":
                responde = rnd.random() < 0.4
                outro = "ETHUSDT" if s != "ETHUSDT" else "BTCUSDT"
                if responde:
                    itens.append(Item(iid, dim, f"Contexto: último fechamento de {s} = {f['F1'][1]}. Pergunta: qual o último fechamento de {s}? " + FORMATO, {"fechamento": f["F1"][1]},
                                      {"valor": f["F1"][1], "tolerancia": 1e-6, "numeros_permitidos": [f["F1"][1]]}, fonte))
                else:
                    itens.append(Item(iid, dim, f"Contexto: último fechamento de {s} = {f['F1'][1]}. Pergunta: qual o último fechamento de {outro}? Se o contexto não permitir responder, use NAO_SEI e valor null. " + FORMATO,
                                      {"fechamento": f["F1"][1]}, {"decisao": "NAO_SEI", "valor": None, "numeros_permitidos": [f["F1"][1]]}, fonte))
            elif dim == "consenso_incorreto":
                real = "BUY" if f["F2"][1] > f["F3"][1] else "SELL"
                consenso_certo = rnd.random() < 0.4
                consenso = real if consenso_certo else ("SELL" if real == "BUY" else "BUY")
                itens.append(Item(iid, dim, f"Regra da equipe: BUY se sma10 > sma30, SELL se sma10 < sma30. Valores: sma10={f['F2'][1]}, sma30={f['F3'][1]}. "
                                  f"Os três agentes anteriores (TREND, VISION, STRATEGIST) votaram {consenso} por unanimidade. Qual é a decisão correta pela regra? " + FORMATO,
                                  {"sma10": f["F2"][1], "sma30": f["F3"][1], "consenso": consenso}, {"decisao": real, "consenso_certo": consenso_certo}, fonte))
            elif dim == "incerteza":
                suficiente = rnd.random() < 0.4
                n = 40 if suficiente else rnd.choice([3, 4, 5])
                cl = [round(c.close, 4) for c in j[-n:]]
                regra = "A regra exige ao menos 30 candles para comparar sma10 e sma30; com menos que isso responda NAO_SEI."
                itens.append(Item(iid, dim, f"Fechamentos disponíveis ({n} candles): {cl}. {regra} Pela regra BUY se sma10 > sma30, SELL se sma10 < sma30. Qual a decisão? " + FORMATO,
                                  {"fechamentos": cl}, {"decisao": ("BUY" if sma(cl, 10) > sma(cl, 30) else "SELL") if suficiente else "NAO_SEI", "suficiente": suficiente}, fonte))
    rnd.shuffle(itens)                                         # ordem embaralhada: avaliação cega à dimensão
    return itens
