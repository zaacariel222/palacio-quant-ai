"""Testes da lógica de aviso da supervisão (sem banco, sem Telegram)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture()
def sup(tmp_path, monkeypatch):
    monkeypatch.setenv("PALACIO_SUPERVISAO_SAIDA", str(tmp_path))
    import importlib
    import supervisao
    importlib.reload(supervisao)
    enviados = []
    monkeypatch.setattr(supervisao, "enviar", lambda t: enviados.append(t) or "enviado")
    return supervisao, enviados


def test_avisa_so_quando_muda_e_avisa_resolucao(sup, monkeypatch):
    s, env = sup
    estados = iter([{"a": "dados atrasados há 2.1 h"}, {"a": "dados atrasados há 2.6 h"}, {}, {}])
    monkeypatch.setattr(s, "verificar", lambda agora=None: next(estados))
    for _ in range(4):
        s.main([])
    assert len(env) == 2 and "problema" in env[0] and "Resolvido" in env[1]


def test_falha_de_envio_tenta_de_novo(sup, monkeypatch):
    s, env = sup
    monkeypatch.setattr(s, "verificar", lambda agora=None: {"x": "parada de emergência ATIVA"})
    monkeypatch.setattr(s, "enviar", lambda t: env.append(t) or "erro:URLError")
    s.main([]); s.main([])
    assert len(env) == 2                      # não marcou como avisado: tenta outra vez


def test_vencimento_da_vps(sup):
    s, _ = sup
    from datetime import datetime, timezone
    assert "vps" in {k for k in ["vps"] if (s.VPS_VENCE - datetime(2027, 1, 8, tzinfo=timezone.utc).date()).days <= 7}
