"""Competência comprovada dos 24 agentes para o painel executivo (somente leitura; EXPERIMENTAL, homologação 21/12/2026).

Serve o arquivo `config/agentes_avaliacao.json` (gerado por research/homologacao/gerar_inteligencia.py a partir de evidência
medida). Nada é calculado aqui e nada é inventado: o que não tem dado vem como NÃO VERIFICADO/null, com o motivo do arquivo.
Se o arquivo não existir neste servidor, a resposta diz isso em vez de preencher."""
from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi import Depends


def carregar(config: Path | None = None) -> dict:
    pasta = Path(config or os.environ.get("PALACIO_CONFIG", "config"))
    arquivo = pasta / "agentes_avaliacao.json"
    if not arquivo.is_file():
        return {"disponivel": False, "motivo": "agentes_avaliacao.json não encontrado neste servidor", "simulado": False}
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except ValueError as erro:
        return {"disponivel": False, "motivo": f"arquivo ilegível: {type(erro).__name__}", "simulado": False}
    return {"disponivel": True, "simulado": False, "origem": "config/agentes_avaliacao.json", **dados}


def carregar_arquivo(nome: str, config: Path | None = None) -> dict:
    """Serve um arquivo JSON de config/ para o painel (somente leitura). Ausente/ilegível: diz isso, nunca preenche."""
    pasta = Path(config or os.environ.get("PALACIO_CONFIG", "config"))
    arquivo = pasta / nome
    if not arquivo.is_file():
        return {"disponivel": False, "motivo": f"{nome} não encontrado neste servidor", "simulado": False}
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except ValueError as erro:
        return {"disponivel": False, "motivo": f"arquivo ilegível: {type(erro).__name__}", "simulado": False}
    return {"disponivel": True, "origem": f"config/{nome}", **(dados if isinstance(dados, dict) else {"itens": dados})}


def add_competencia_routes(app, admin, svc=None) -> None:
    @app.get("/api/central/competencia")
    def competencia(principal=Depends(admin)):
        return carregar()

    if svc is not None:
        @app.get("/api/central/resumo")
        def resumo(principal=Depends(admin)):
            """'Preciso agir?' em uma linha para o celular. Mesma fonte de /api/central; nada é inventado (resumo_fundador é função pura)."""
            from palacio.central import central
            from palacio.resumo_fundador import resumo_fundador
            return resumo_fundador(central(svc))

    @app.get("/api/central/painel-agentes")
    def painel_agentes(principal=Depends(admin)):
        return carregar_arquivo("painel_agentes.json")

    @app.get("/api/central/estrategias")
    def estrategias(principal=Depends(admin)):
        return carregar_arquivo("estrategias_avaliadas.json")
