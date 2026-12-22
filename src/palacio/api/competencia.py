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


def central_inteligencias(raiz: Path | None = None) -> dict:
    """Estado REAL da sincronização entre Claude, Grok e Manu, lido de knowledge/ (nunca inventado; sem "online/offline").
    Cada campo vem do registro da própria inteligência; o que não tem registro é NAO_VERIFICADO."""
    base = Path(raiz or os.environ.get("PALACIO_KNOWLEDGE", "knowledge"))
    if not base.is_dir():
        return {"disponivel": False, "motivo": "pasta knowledge/ não encontrada neste servidor", "simulado": False}

    def ler(caminho: Path):
        try:
            return json.loads(caminho.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    out = {}
    for nome in ("claude", "grok", "manu"):
        pasta = base / nome
        sync, leit = ler(pasta / "sincronizacao.json"), ler(pasta / "leitura.json")
        recibos = sorted(p.name for p in (pasta / "recibos").glob("*.json")) if (pasta / "recibos").is_dir() else []
        resps = sorted(p.name for p in (pasta / "respostas").glob("para-*.json")) if (pasta / "respostas").is_dir() else []
        out[nome] = {
            "registro_proprio": sync is not None,
            "ultimo_commit_detectado": (sync or {}).get("ultimo_commit_detectado") or "NAO_VERIFICADO",
            "ultimo_commit_lido": (sync or {}).get("ultimo_commit_lido") or "NAO_VERIFICADO",
            "ultimo_commit_validado": (sync or {}).get("ultimo_commit_validado") or "NAO_VERIFICADO",
            "ultima_publicacao": (sync or {}).get("ultima_publicacao") or "NAO_VERIFICADO",
            "pendencias_de_leitura": len((sync or {}).get("pendencias", [])) if sync else "NAO_VERIFICADO",
            "divergencias": len((sync or {}).get("divergencias", [])) if sync else "NAO_VERIFICADO",
            "falhas_de_sincronizacao": len((sync or {}).get("falhas_de_sincronizacao", [])) if sync else "NAO_VERIFICADO",
            "documentos_examinados": len(((leit or {}).get("meta") or {}).get("documentos_examinados", {})) if leit else "NAO_VERIFICADO",
            "ultima_execucao": (sync or {}).get("ultima_execucao") or "NAO_VERIFICADO",
            "recibos_de_leitura": recibos, "respostas_publicadas": resps,
        }
    hip = ler(base / "banco" / "hipoteses.json") or {"registros": []}
    estado = {"ida_claude_leu_manu": bool(isinstance(out["claude"]["ultimo_commit_lido"], dict) and any("manu" in k for k in out["claude"]["ultimo_commit_lido"]) and any(r.startswith("leitura-manu-") for r in out["claude"]["recibos_de_leitura"])),
              "volta_manu_leu_resposta": "NAO_CONFIRMADA (só vale com registro de leitura publicado pela própria Manu em knowledge/manu/)" if not out["manu"]["registro_proprio"] else "VERIFICAR em knowledge/manu/leitura.json"}
    return {"disponivel": True, "simulado": False, "origem": "knowledge/", "inteligencias": out, "hipoteses": {"total": len(hip["registros"]),
            "abertas": sum(1 for h in hip["registros"] if not h.get("resultado"))}, "sincronizacao_bidirecional": estado,
            "aviso": "Sem status online: só existe o que está registrado em Git. Informação externa continua não validada até aprovação humana."}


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

    @app.get("/api/central/inteligencias")
    def inteligencias(principal=Depends(admin)):
        return central_inteligencias()
