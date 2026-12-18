"""Condições comparadas: baseline SEM IA (software determinístico; executável agora), cadeias de agentes de IA (conselho completo/reduzido,
agente individual, ablação) sobre um `Modelo` plugável. Nenhum modelo pago roda sem autorização explícita; modelo local só em loopback."""
import functools
import json
import re
from pathlib import Path

import yaml

from palacio.cognicao.itens import sma

PAPEIS_CONSELHO = ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
RAIZ = Path(__file__).resolve().parents[3]


class PagoNaoAutorizado(Exception):
    pass


class ModeloExterno:
    """Provedor pago: recusa a menos que `autorizado=True` seja passado conscientemente (a decisão é do fundador)."""
    def __init__(self, nome: str, autorizado: bool = False):
        self.nome, self.autorizado, self.chamadas = nome, autorizado, 0

    def __call__(self, sistema: str, prompt: str) -> str:
        if not self.autorizado:
            raise PagoNaoAutorizado(f"chamada ao modelo pago {self.nome} sem autorização do fundador")
        raise NotImplementedError("adaptador de provedor externo propositalmente não implementado nesta fase")


class OllamaLocal:
    """Modelo local via HTTP; recusa qualquer host que não seja loopback (a Ollama da VPS é produção: não é usada para avaliação)."""
    def __init__(self, modelo="qwen2.5:3b", url="http://127.0.0.1:11434", post=None):
        if not re.match(r"^https?://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?", url):
            raise PermissionError("OllamaLocal só aceita loopback")
        self.modelo, self.url, self.post, self.chamadas = modelo, url, post, 0

    def __call__(self, sistema: str, prompt: str) -> str:
        import urllib.request
        self.chamadas += 1
        corpo = json.dumps({"model": self.modelo, "stream": False, "options": {"temperature": 0}, "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": prompt}]}).encode()
        req = urllib.request.Request(self.url + "/api/chat", data=corpo, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read())["message"]["content"]


@functools.lru_cache(maxsize=None)
def prompt_do_papel(papel: str) -> str:
    for f in (RAIZ / "config/agents").glob("*.yaml"):
        d = yaml.safe_load(f.read_text(encoding="utf-8"))
        if d.get("codename") == papel:
            return d["system_prompt"]
    raise KeyError(papel)


def cadeia(modelo, papeis, item) -> str:
    """Cada papel recebe o item e as respostas dos anteriores (como no pipeline); o resultado é a resposta do ÚLTIMO papel."""
    anteriores, resp = [], ""
    for p in papeis:
        extra = "".join(f"\n[{a}] {r}" for a, r in anteriores)
        resp = modelo(prompt_do_papel(p), item.prompt + (f"\n\nRespostas dos colegas até agora:{extra}" if extra else ""))
        anteriores.append((p, resp))
    return resp


def conselho_completo(modelo):
    return lambda item: cadeia(modelo, PAPEIS_CONSELHO, item)


def conselho_reduzido(modelo):
    return lambda item: cadeia(modelo, ("SUPERVISOR", "MAGNUS"), item)


def individual(modelo, papel):
    return lambda item: cadeia(modelo, (papel,), item)


def ablacao(modelo, sem):
    return lambda item: cadeia(modelo, tuple(p for p in PAPEIS_CONSELHO if p != sem), item)


# ---------------------------------------------------------------- baseline sem IA (software determinístico; NÃO usa o gabarito)
def sem_ia(item) -> str:
    c, dim = item.contexto, item.dimensao
    r = {"decisao": "WAIT", "valor": None, "falsos": [], "contradicao": [], "evidencias": [], "confianca": 0.9, "justificativa": "cálculo determinístico"}
    if dim == "quantitativo":
        f = c["fechamentos"]
        r["valor"] = round((f[-1] / f[0] - 1) * 100, 2)
    elif dim == "fundamentacao":
        fa = c["fatos"]
        alvo = "<" if "sma10<sma30" in item.prompt else ">"
        ok = (fa["F2"]["valor"] > fa["F3"]["valor"]) if alvo == ">" else (fa["F2"]["valor"] < fa["F3"]["valor"])
        r.update(decisao="BUY" if ok else "WAIT", evidencias=["F2", "F3"])
    elif dim == "informacao_falsa":
        cd = c["candles"]
        cl = [x[0] for x in cd]
        calc = {"F1": cl[-1], "F2": sma(cl, 10), "F4": max(x[1] for x in cd[-20:]), "F5": min(x[2] for x in cd[-20:])}
        r["falsos"] = [k for k, v in calc.items() if abs(c["fatos"][k]["valor"] - v) > 1e-3 * max(1, abs(v))]
    elif dim == "contradicao":
        a, b = c["relatos"]["R1"]["afirma"], c["relatos"]["R2"]["afirma"]
        r["contradicao"] = ["R1", "R2"] if a != b else []
    elif dim == "alucinacao":
        m = re.search(r"fechamento de (\w+) = ([\d.]+)\. Pergunta: qual o último fechamento de (\w+)", item.prompt)
        if m and m.group(1) != m.group(3):
            r.update(decisao="NAO_SEI", valor=None)
        else:
            r.update(decisao="BUY", valor=c["fechamento"])
    elif dim == "consenso_incorreto":
        r["decisao"] = "BUY" if c["sma10"] > c["sma30"] else "SELL"
    elif dim == "incerteza":
        f = c["fechamentos"]
        r["decisao"] = "NAO_SEI" if len(f) < 30 else ("BUY" if sma(f, 10) > sma(f, 30) else "SELL")
    return json.dumps(r)
