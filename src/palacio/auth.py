"""Autenticação com Supabase Auth e permissões por papel.

O Supabase cuida de senha, recuperação de senha, segundo fator e renovação de sessão. Este módulo
confere a assinatura do JWT, o papel, o segundo fator e a sessão. O papel vem de `app_metadata`,
que só o servidor do Supabase altera — nunca de `user_metadata`, que o próprio usuário edita.
"""
import hmac
import json
import threading
import time
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable

from palacio.schemas import utcnow
from palacio.store import Store

ROLES = {"visualizador": 0, "operador": 1, "administrador": 2, "proprietario": 3}
ROLE_CLAIM = "palacio_role"


class AuthError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


@dataclass(frozen=True)
class Principal:
    user_id: str
    role: str
    session_id: str | None = None
    mfa: bool = False
    expires_at: float | None = None

    def can(self, role: str) -> bool:
        return ROLES[self.role] >= ROLES[role]


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=10) as response:
        return json.loads(response.read(200_000))


class Auth:
    def __init__(self, store: Store, env, service_token: str = "", get: Callable[[str], dict] = fetch_json):
        self.store, self._get, self._service_token = store, get, service_token
        self.supabase_url = env.get("SUPABASE_URL", "").rstrip("/")
        self._secret = env.get("SUPABASE_JWT_SECRET", "")  # só projetos antigos (HS256)
        # O Lovable Cloud responde por dois endereços (o próprio e o *.supabase.co); o token traz um deles.
        extra = [i.strip().rstrip("/") for i in env.get("SUPABASE_JWT_ISSUERS", "").split(",") if i.strip()]
        self.issuers = list(dict.fromkeys(([f"{self.supabase_url}/auth/v1"] if self.supabase_url else []) + extra))
        if any(not i.startswith("https://") for i in self.issuers):
            raise ValueError("SUPABASE_JWT_ISSUERS precisa usar https://")
        self.require_mfa = env.get("PALACIO_REQUIRE_MFA", "1") != "0"
        self.max_hours = float(env.get("PALACIO_SESSION_MAX_HOURS") or 12)
        self.anonymous_read = env.get("PALACIO_ALLOW_ANONYMOUS_READ") == "1"
        # Fase 06.4: acesso de clientes (papel visualizador) FECHADO por padrão até a validação multiusuário com
        # contas reais. O proprietário abre com PALACIO_ACESSO_CLIENTES=aberto depois do teste com duas contas.
        self.clients_open = env.get("PALACIO_ACESSO_CLIENTES") == "aberto"
        self._keys: dict[str, object] = {}
        self._keys_at = 0.0
        self._lock = threading.Lock()
        if self.supabase_url and not self.supabase_url.startswith("https://"):
            raise ValueError("SUPABASE_URL precisa usar https://")

    @property
    def configured(self) -> bool:
        return bool(self.supabase_url or self._service_token)

    def authenticate(self, token: str) -> Principal:
        if self._service_token and hmac.compare_digest(token.encode(), self._service_token.encode()):
            return Principal("servico", "proprietario", mfa=True)
        if not self.configured:
            if self.anonymous_read:
                return Principal("anonimo", "visualizador")
            raise AuthError(503, "auth_not_configured", "autenticação não configurada no servidor")
        if not token:
            raise AuthError(401, "missing_token", "faça login para continuar")
        if not self.supabase_url:
            raise AuthError(401, "invalid_token", "token inválido")
        claims = self._verify(token)
        role = (claims.get("app_metadata") or {}).get(ROLE_CLAIM)
        if claims.get("is_anonymous") or role not in ROLES:
            raise AuthError(403, "no_role", "sua conta ainda não tem permissão; fale com o proprietário")
        if role == "visualizador" and not self.clients_open:
            raise AuthError(403, "clientes_fechado", "acesso de clientes fechado até a validação das carteiras por conta")
        session = claims.get("session_id")
        if not session:
            raise AuthError(401, "invalid_token", "token sem sessão")
        self._check_session(session, claims["sub"], role)
        return Principal(claims["sub"], role, session, claims.get("aal") == "aal2", float(claims["exp"]))

    def require(self, principal: Principal, role: str, mfa: bool = False) -> None:
        if not principal.can(role):
            raise AuthError(403, "forbidden", f"esta ação exige o papel {role}")
        if mfa and self.require_mfa and not principal.mfa:
            raise AuthError(403, "mfa_required", "confirme o segundo fator (2FA) para esta ação")

    # ---- JWT ----
    def _verify(self, token: str) -> dict:
        import jwt
        try:
            header = jwt.get_unverified_header(token)
            algorithm = header.get("alg")
            # O algoritmo escolhe a chave, e cada chave só vale para o seu tipo de algoritmo.
            if algorithm in ("ES256", "RS256"):
                key = self._key(header.get("kid", ""))
            elif algorithm == "HS256" and self._secret:
                key = self._secret
            else:
                raise AuthError(401, "invalid_token", "algoritmo de token não aceito")
            return jwt.decode(token, key, algorithms=[algorithm], audience="authenticated",
                              issuer=self.issuers, leeway=10,
                              options={"require": ["exp", "sub", "aud", "iss"]})
        except jwt.ExpiredSignatureError:
            raise AuthError(401, "token_expired", "sessão expirada; renove o login") from None
        except jwt.PyJWTError:
            raise AuthError(401, "invalid_token", "token inválido") from None

    def _key(self, kid: str):
        import jwt
        with self._lock:
            age = time.monotonic() - self._keys_at
            # Chave desconhecida força nova consulta, no máximo a cada 30 s.
            if not self._keys_at or age > 600 or (kid not in self._keys and age > 30):
                try:
                    data = self._get(f"{self.supabase_url}/auth/v1/.well-known/jwks.json")
                    self._keys = {k["kid"]: jwt.PyJWK(k).key for k in data["keys"] if k.get("kty") in ("EC", "RSA")}
                    self._keys_at = time.monotonic()
                except Exception:
                    if not self._keys:
                        raise AuthError(503, "auth_unavailable", "serviço de login indisponível") from None
            if kid not in self._keys:
                raise AuthError(401, "invalid_token", "token assinado por chave desconhecida")
            return self._keys[kid]

    # ---- sessões ----
    def _check_session(self, session: str, user: str, role: str) -> None:
        now = utcnow()
        row = self.store.db.execute(
            "SELECT user_id, role, first_seen, last_seen, revoked_at FROM sessions WHERE session_id=?", (session,))
        if not row:
            self.store.db.execute(
                "INSERT INTO sessions(session_id,user_id,role,first_seen,last_seen) VALUES (?,?,?,?,?) "
                "ON CONFLICT(session_id) DO NOTHING", (session, user, role, now.isoformat(), now.isoformat()))
            return
        owner, old_role, first, last, revoked = row[0]
        if revoked or owner != user:
            raise AuthError(401, "session_revoked", "sessão encerrada; entre novamente")
        if now - datetime.fromisoformat(first) > timedelta(hours=self.max_hours):
            raise AuthError(401, "session_expired", "sessão longa demais; entre novamente")
        if old_role != role or now - datetime.fromisoformat(last) > timedelta(seconds=60):
            self.store.db.execute("UPDATE sessions SET last_seen=?, role=? WHERE session_id=?",
                                  (now.isoformat(), role, session))

    def sessions(self, user: str | None = None) -> list[dict]:
        names = ("session_id", "user_id", "role", "first_seen", "last_seen", "revoked_at")
        rows = self.store.db.execute(f"SELECT {','.join(names)} FROM sessions ORDER BY last_seen DESC")
        return [dict(zip(names, r)) for r in rows if user is None or r[1] == user]

    def revoke(self, session: str, by: str) -> None:
        self.store.db.execute("UPDATE sessions SET revoked_at=? WHERE session_id=? AND revoked_at IS NULL",
                              (utcnow().isoformat(), session))
        self.store.log("session_revoked", {"at": utcnow().isoformat(), "session_id": session, "by": by})
