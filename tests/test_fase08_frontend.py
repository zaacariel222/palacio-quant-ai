"""Fase 08: o frontend na VPS fica privado até a aprovação pública e tem limites próprios."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_frontend_escuta_so_localmente_e_tem_limites():
    f = yaml.safe_load((ROOT / "infra/docker-compose.frontend.yml").read_text("utf-8"))["services"]["frontend"]
    assert all(p.startswith("127.0.0.1:") for p in f["ports"])
    assert f["mem_limit"] and f["read_only"] is True and "no-new-privileges:true" in f["security_opt"]
    args = f["build"]["args"]
    assert args["VITE_PALACIO_INFRA"] == "EXTERNAL_API"
    assert not any("SERVICE_ROLE" in k or "API_TOKEN" in k for k in args)   # nenhum segredo vai para o navegador


def test_proxy_publico_continua_atras_do_perfil_e_conhece_os_dois_dominios():
    base = yaml.safe_load((ROOT / "docker-compose.yml").read_text("utf-8"))["services"]["proxy"]
    assert base["profiles"] == ["publico"]
    caddy = (ROOT / "infra/Caddyfile").read_text("utf-8")
    assert "{$PALACIO_DOMAIN}" in caddy and "{$PALACIO_FRONT_DOMAIN}" in caddy and "reverse_proxy frontend:3000" in caddy


def test_modelos_3d_entram_no_public_antes_do_build():
    df = (ROOT / "infra/frontend/Dockerfile").read_text("utf-8")
    assert df.index("COPY l5e/ public/__l5e/assets-v1/") < df.index("bun run build")   # o Nitro só serve o que existe no build


def test_extras_fora_do_repo_conferidos_pelo_tamanho(tmp_path):
    import json, subprocess, sys
    from pathlib import Path
    fonte, muse, dest, extras = (tmp_path / n for n in ("f", "m", "d", "e"))
    (fonte / "src/assets/muse").mkdir(parents=True); muse.mkdir(); extras.mkdir()
    (fonte / "src/assets/logo.png.asset.json").write_text(json.dumps({"asset_id": "abc", "original_filename": "logo.png", "size": 3}))
    (fonte / "src/assets/outro.png.asset.json").write_text(json.dumps({"asset_id": "def", "original_filename": "outro.png", "size": 5}))
    (extras / "logo.png").write_bytes(b"123")
    (extras / "outro.png").write_bytes(b"12")  # tamanho divergente: não copia
    script = Path(__file__).resolve().parents[1] / "infra/frontend/mapear_modelos.py"
    r = subprocess.run([sys.executable, str(script), fonte, muse, dest, extras], capture_output=True, text=True, encoding="utf-8", env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    assert r.returncode == 0, r.stdout + r.stderr
    assert (dest / "abc/logo.png").read_bytes() == b"123"
    assert not (dest / "def/outro.png").exists()
    assert "outros arquivos mapeados: 1; sem cópia local: 1" in r.stdout
