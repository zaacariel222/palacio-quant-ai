"""Adaptadores HTTP para Claude, Grok, OpenAI, Gemini e modelos locais.

Sem chave e modelo configurados, o provedor fica DESCONECTADO. Nada é simulado.
"""
import json
import os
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
            if attempt == 0 and not isinstance(e.reason, TimeoutError) and "timed out" not in str(e.reason):
                sleep(2.0)
                continue
            raise AIError(f"falha de rede ou resposta inválida: {type(e).__name__}") from None
        except (OSError, ValueError) as e:
            raise AIError(f"falha de rede ou resposta inválida: {type(e).__name__}") from None
    raise AIError("falha de rede")


# nome: (variável da chave, formato, URL padrão)
PROVIDERS = {
    "claude": ("ANTHROPIC_API_KEY", "anthropic", "https://api.anthropic.com/v1/messages"),
    "grok": ("GROK_API_KEY", "openai", "https://api.x.ai/v1/chat/completions"),
    "openai": ("OPENAI_API_KEY", "openai", "https://api.openai.com/v1/chat/completions"),
    "gemini": ("GEMINI_API_KEY", "gemini", "https://generativelanguage.googleapis.com/v1beta/models"),
    "local": (None, "openai", None),  # exige PALACIO_LOCAL_URL
}


class Provider:
    def __init__(self, name: str, env: Mapping[str, str] | None = None, post: Post = http_post):
        env = os.environ if env is None else env
        key_var, self.style, url = PROVIDERS[name]
        self.name, self._post = name, post
        self.model = env.get(f"PALACIO_MODEL_{name.upper()}", "")
        self._key = env.get(key_var, "") if key_var else ""
        self.url = env.get("PALACIO_LOCAL_URL", "") if name == "local" else url
        self.configured = bool(self.url and (self._key or key_var is None))  # o modelo pode vir da rota

    def complete(self, system: str, user: str, max_tokens: int, timeout: float,
                 model: str | None = None) -> Completion:
        model = model or self.model
        if not (self.configured and model):
            raise AIError(f"{self.name} desconectado")
        if self.style == "anthropic":
            headers = {"x-api-key": self._key, "anthropic-version": "2023-06-01"}
            body = {"model": model, "max_tokens": max_tokens, "system": system,
                    "messages": [{"role": "user", "content": user}]}
            url = self.url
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
            if self.style == "anthropic":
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
