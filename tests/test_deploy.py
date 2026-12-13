"""Arquivos de implantação: SQL do proprietário, .env.example e site no próprio servidor."""
import os
import re
import uuid

import pytest

from conftest import ROOT

SQL = (ROOT / "deploy" / "proprietario.sql").read_text(encoding="utf-8")
ENV_EXAMPLE = (ROOT / ".env.example").read_text(encoding="utf-8")
COMPOSE = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")


def steps(email: str) -> list[str]:
    """Os três passos do arquivo, com o e-mail trocado."""
    parts = re.split(r"^-- PASSO \d.*$", SQL.replace("SEU-EMAIL@exemplo.com", email), flags=re.M)[1:]
    assert len(parts) == 3
    return [p.split("\n-- Outros papéis")[0].strip() for p in parts]


def test_env_example_covers_compose_and_has_no_secret():
    names = set(re.findall(r"^([A-Z_]+)=", ENV_EXAMPLE, re.M))
    for var in set(re.findall(r"\$\{([A-Z_]+)", COMPOSE)):
        assert var in names, f"{var} usado no docker-compose.yml e ausente do .env.example"
    filled = dict(re.findall(r"^([A-Z_]+)=(.*)$", ENV_EXAMPLE, re.M))
    for secret in ("POSTGRES_PASSWORD", "PALACIO_API_TOKEN", "SUPABASE_JWT_SECRET", "ANTHROPIC_API_KEY",
                   "OPENAI_API_KEY", "GROK_API_KEY", "GEMINI_API_KEY", "VITE_PALACIO_SUPABASE_PUBLISHABLE_KEY"):
        assert filled[secret] == "", f"{secret} precisa vir vazio no exemplo"
    assert filled["PALACIO_AI_MAX_DAILY_USD"] == "0" and filled["PALACIO_REQUIRE_MFA"] == "1"
    assert "*" not in filled["PALACIO_CORS_ORIGINS"]


def test_frontend_image_takes_only_public_values():
    dockerfile = (ROOT / "infra" / "frontend" / "Dockerfile").read_text(encoding="utf-8")
    args = set(re.findall(r"^ARG ([A-Z_]+)", dockerfile, re.M))
    block = COMPOSE.partition("\n  frontend:")[2].partition("\n  proxy:")[0]
    assert args == set(re.findall(r"^\s+([A-Z_]+): \$\{", block.split("args:")[1], re.M))
    assert not any(word in a for a in args for word in ("SECRET", "TOKEN", "PASSWORD", "API_KEY"))
    assert "sb_secret_" in dockerfile  # o build recusa chave secreta no lugar da publicável
    assert "profiles: [site]" in block  # o CI sobe o perfil "publico" sem o código do site


@pytest.fixture
def auth_db():
    url = os.environ.get("PALACIO_TEST_DATABASE_URL")
    if not url:
        pytest.skip("PALACIO_TEST_DATABASE_URL ausente")
    import psycopg

    con = psycopg.connect(url, autocommit=True)
    con.execute("drop schema if exists auth cascade")
    con.execute("""
        create schema auth;
        create type auth.factor_type as enum ('totp', 'webauthn', 'phone');
        create type auth.factor_status as enum ('unverified', 'verified');
        create table auth.users (id uuid primary key, email varchar(255), email_confirmed_at timestamptz,
                                 raw_app_meta_data jsonb, banned_until timestamptz, deleted_at timestamptz);
        create table auth.mfa_factors (id uuid primary key, user_id uuid, factor_type auth.factor_type,
                                       status auth.factor_status);
    """)
    yield con
    con.execute("drop schema auth cascade")
    con.close()


def add_user(con, email, confirmed=True, factor=None):
    uid = uuid.uuid4()
    con.execute("insert into auth.users values (%s, %s, %s, %s, null, null)",
                (uid, email, "2026-12-13" if confirmed else None, '{"provider": "email"}'))
    if factor:
        con.execute("insert into auth.mfa_factors values (%s, %s, 'totp', %s)", (uuid.uuid4(), uid, factor))
    return uid


def role(con, email):
    return con.execute("select raw_app_meta_data ->> 'palacio_role' from auth.users where email = %s",
                       (email,)).fetchone()[0]


def test_owner_sql_only_with_confirmed_email_and_2fa(auth_db):
    import psycopg

    add_user(auth_db, "sem2fa@x.com", factor="unverified")
    add_user(auth_db, "naoconfirmado@x.com", confirmed=False, factor="verified")
    add_user(auth_db, "dono@x.com", factor="verified")
    add_user(auth_db, "outro@x.com", factor="verified")

    for email, motivo in (("sem2fa@x.com", "2FA"), ("naoconfirmado@x.com", "confirmado"), ("ninguem@x.com", "encontrei 0")):
        with pytest.raises(psycopg.errors.RaiseException, match=motivo):
            auth_db.execute(steps(email)[1])
        assert email == "ninguem@x.com" or role(auth_db, email) is None

    check, apply, verify = steps("DONO@x.com")  # e-mail sem diferenciar maiúsculas
    assert auth_db.execute(check).fetchone()[2:4] == (True, True)
    auth_db.execute(apply)
    assert role(auth_db, "dono@x.com") == "proprietario"
    assert auth_db.execute(verify).fetchall() == [("dono@x.com", "proprietario")]
    assert auth_db.execute("select raw_app_meta_data ->> 'provider' from auth.users where email = 'dono@x.com'"
                           ).fetchone()[0] == "email"  # o resto de app_metadata fica intacto

    with pytest.raises(psycopg.errors.RaiseException, match="outra conta"):
        auth_db.execute(steps("outro@x.com")[1])
    assert role(auth_db, "outro@x.com") is None
