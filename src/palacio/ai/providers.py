"""Adaptadores HTTP para Claude, Grok, OpenAI, Gemini e modelos locais.

Sem chave e modelo configurados, o provedor fica DESCONECTADO. Nada é simulado.
"""
import json
import os
import socket
import urllib.error
import urllib.request
from typing import Callable, Mapping

from palacio.schemas import Frozen


class AIError(RuntimeError):
    pass


class Completion(Frozen):
    text: str
    input_tokens: int
    output_tokens: int
    provider: str
    model: str
    stop_reason: str | None = None   # Fase 14.1: "max_tokens"/"refusal" aparecem no registro, não como "formato"
    estruturada: bool = False        # Fase 18: resposta veio no formato estruturado (json_schema)


def _thinking(model: str) -> dict | None:
    """Fase 14.1 (reunião de 15/12 04:00): Sonnet 5.5 e Haiku 5.5 raciocinam por padrão e o raciocínio conta dentro
    de max_tokens; com teto de 700 tokens as 8 chamadas pararam em max_tokens sem escrever o JSON (custo real,
    resposta vazia). Para a resposta estruturada curta, o raciocínio interno fica desligado: Sonnet 5.5 aceita
    {"type": "between_tools"} e Haiku 5.5 aceita {"type": "disabled"} (ambos com esforço "low", abaixo de "high").
    Nada de teto ou orçamento muda. Outros modelos: sem o campo (comportamento padrão)."""
    if model.startswith("claude-sonnet-5-5"):
        return {"type": "between_tools"}
    if model.startswith("claude-haiku-5-5"):
        return {"type": "disabled"}
    return None


Post = Callable[[str, dict, dict, float], dict]


def http_post(url: str, headers: dict, body: dict, timeout: float, sleep=None) -> dict:
    """Fase 09: uma nova tentativa só para falhas que NÃO geram cobrança e passam sozinhas: conexão recusada
    antes da resposta, 429 (limite), 500/502/503/529 (sobrecarga). Prazo esgotado não é repetido (pode ter sido
    cobrado e estouraria o prazo do ciclo)."""
    import time
    sleep = sleep or time.sleep
    request = urllib.request.Request(url, json.dumps(body).encode(),
                                     {"content-type": "application/json", **headers})
    for attempt in (0, 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if attempt == 0 and e.code in (429, 500, 502, 503, 529):
                sleep(2.0)
                continue
            raise AIError(f"HTTP {e.code}") from None
        except urllib.error.URLError as e:
            # Só se repete o que falhou ANTES de a requisição sair (DNS ou conexão recusada). Conexão fechada/reiniciada depois do envio pode
            # já ter sido processada e cobrada: repetir cobraria duas vezes sobre uma reserva de uma (achado da Missão 2).
            if attempt == 0 and isinstance(e.reason, (ConnectionRefusedError, socket.gaierror)):
                sleep(2.0)
                continue
            raise AIError(f"falha de rede ou resposta inválida: {type(e).__name__}") from None
        except (OSError, ValueError) as e:
            raise AIError(f"falha de rede ou resposta inválida: {type(e).__name__}") from None
    raise AIError("falha de rede")


def http_get(url: str, headers: dict, timeout: float) -> dict:
    """GET sem nova tentativa: usado só para verificar a conexão (rotas que não cobram)."""
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise AIError(f"HTTP {e.code}" + (" (chave recusada)" if e.code in (401, 403) else "")) from None
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise AIError(f"falha de rede ou resposta inválida: {type(e).__name__}") from None


# nome: (variável da chave, formato, URL padrão)
PROVIDERS = {
    "claude": ("ANTHROPIC_API_KEY", "anthropic", "https://api.anthropic.com/v1/messages"),
    "grok": ("GROK_API_KEY", "openai", "https://api.x.ai/v1/chat/completions"),
    "openai": ("OPENAI_API_KEY", "openai", "https://api.openai.com/v1/chat/completions"),
    "gemini": ("GEMINI_API_KEY", "gemini", "https://generativelanguage.googleapis.com/v1beta/models"),
    "local": (None, "openai", None),  # exige PALACIO_LOCAL_URL
}


class Provider:
    def __init__(self, name: str, env: Mapping[str, str] | None = None, post: Post = http_post, get=http_get):
        env = os.environ if env is None else env
        key_var, self.style, url = PROVIDERS[name]
        self.name, self._post, self._get = name, post, get
        self.model = env.get(f"PALACIO_MODEL_{name.upper()}", "")
        self._key = env.get(key_var, "") if key_var else ""
        self.url = env.get("PALACIO_LOCAL_URL", "") if name == "local" else url
        self.configured = bool(self.url and (self._key or key_var is None))  # o modelo pode vir da rota

    def ping(self, timeout: float) -> None:
        """Fase 12: confirma chave e rede sem consumir tokens. Só a Anthropic tem rota gratuita conhecida aqui."""
        if not self.configured:
            raise AIError(f"{self.name} desconectado")
        if self.style != "anthropic":
            raise AIError("verificação gratuita não disponível para este provedor")
        data = self._get(self.url.rsplit("/", 1)[0] + "/models?limit=1",
                         {"x-api-key": self._key, "anthropic-version": "2023-06-01"}, timeout)
        if not isinstance(data, dict) or "data" not in data:
            raise AIError("resposta inesperada do provedor")

    def _anthropic(self, body: dict, headers: dict, model: str, timeout: float) -> Completion:
        data = self._post(self.url, headers, body, timeout)
        try:
            usage = data["usage"]
            texto = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
            return Completion(text=texto, input_tokens=usage["input_tokens"], output_tokens=usage["output_tokens"],
                              provider=self.name, model=model, stop_reason=data.get("stop_reason"),
                              estruturada="format" in body.get("output_config", {}))
        except (KeyError, IndexError, TypeError, ValueError):
            raise AIError(f"{self.name}: formato de resposta inesperado") from None

    def complete(self, system: str, user: str, max_tokens: int, timeout: float,
                 model: str | None = None, schema: dict | None = None) -> Completion:
        model = model or self.model
        if not (self.configured and model):
            raise AIError(f"{self.name} desconectado")
        if self.style == "anthropic":
            headers = {"x-api-key": self._key, "anthropic-version": "2023-06-01"}
            # Fase 12: esforço baixo (o raciocínio conta dentro de max_tokens; o custo nunca passa da reserva).
            body = {"model": model, "max_tokens": max_tokens, "system": system,
                    "output_config": {"effort": "low"},
                    "messages": [{"role": "user", "content": user}]}
            if (thinking := _thinking(model)) is not None:
                body["thinking"] = thinking
            if schema is not None:
                # Fase 18: resposta estruturada (JSON garantido pelo próprio serviço); a validação integral continua
                # sendo feita aqui (pydantic, extra=forbid). Se o modelo não aceitar o formato, o erro 400 não é
                # cobrado e a mesma chamada segue sem ele (uma vez).
                body["output_config"] = {**body["output_config"], "format": {"type": "json_schema", "schema": schema}}
                try:
                    return self._anthropic(body, headers, model, timeout)
                except AIError as exc:
                    if not str(exc).startswith("HTTP 400"):
                        raise
                    body["output_config"] = {"effort": "low"}
            return self._anthropic(body, headers, model, timeout)
        elif self.style == "gemini":
            headers = {"x-goog-api-key": self._key}
            body = {"systemInstruction": {"parts": [{"text": system}]},
                    "contents": [{"role": "user", "parts": [{"text": user}]}],
                    "generationConfig": {"maxOutputTokens": max_tokens}}
            url = f"{self.url}/{model}:generateContent"
        else:
            headers = {"authorization": f"Bearer {self._key}"} if self._key else {}
            limit = "max_completion_tokens" if self.name == "openai" else "max_tokens"
            body = {"model": model, limit: max_tokens,
                    "messages": [{"role": "system", "content": system},
                                 {"role": "user", "content": user}]}
            url = self.url
        data = self._post(url, headers, body, timeout)
        try:
            if self.style == "anthropic":  # (o caminho real da Anthropic sai antes, por _anthropic)
                if data.get("stop_reason") in ("refusal", "max_tokens"):
                    # Já foi cobrada: devolve o consumo para registrar, e o texto vazio cai em "formato inválido".
                    # Fase 17: o texto parcial segue junto: se já contiver um JSON completo ele é aproveitado; se não,
                    # o início vira evidência no registro de erro.
                    parcial = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
                    return Completion(text=parcial, input_tokens=data["usage"]["input_tokens"],
                                      output_tokens=data["usage"]["output_tokens"], provider=self.name, model=model,
                                      stop_reason=data.get("stop_reason"))
                text = "".join(b["text"] for b in data["content"] if b["type"] == "text")
                used = data["usage"]["input_tokens"], data["usage"]["output_tokens"]
            elif self.style == "gemini":
                text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
                u = data["usageMetadata"]
                used = u["promptTokenCount"], u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)
            else:
                text = data["choices"][0]["message"]["content"]
                used = data["usage"]["prompt_tokens"], data["usage"]["completion_tokens"]
            return Completion(text=text, input_tokens=used[0], output_tokens=used[1],
                              provider=self.name, model=model)
        except (KeyError, IndexError, TypeError, ValueError):
            raise AIError(f"{self.name}: formato de resposta inesperado") from None
