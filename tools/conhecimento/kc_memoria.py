"""Memória coletiva: as nove categorias, derivadas dos livros existentes (nenhum armazenamento paralelo).

recebida | verificada | hipotese_aberta | hipotese_confirmada | hipotese_rejeitada | hipotese_inconclusiva | hipotese_nao_verificavel | licao_candidata | licao_validada

Regra de ouro (testada): NENHUMA categoria desta central é regra financeira operacional. Não existe função aqui que a crie.
Hipótese confirmada isolada nunca vira lição; lição validada continua `operacional: False` (a promoção oficial é outro fluxo, humano, fora da central).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402
import kc_importador as im  # noqa: E402

CATEGORIAS = ("recebida", "verificada", "hipotese_aberta", "hipotese_confirmada", "hipotese_rejeitada", "hipotese_inconclusiva", "hipotese_nao_verificavel",
              "licao_candidata", "licao_validada")
_RESULTADO = {"CONFIRMADA": "hipotese_confirmada", "REJEITADA": "hipotese_rejeitada", "INCONCLUSIVA_NO_PRAZO": "hipotese_inconclusiva", "NAO_VERIFICAVEL": "hipotese_nao_verificavel"}


def _livro(raiz: Path, nome: str) -> dict:
    a = Path(raiz) / "banco" / nome
    return kc._ler(a, {"versao": 0, "registros": []}) if a.exists() else {"versao": 0, "registros": []}


def classificar(raiz: Path) -> dict:
    out = {c: [] for c in CATEGORIAS}
    for r in _livro(raiz, "indice.json")["registros"]:
        if r["estado"] == "quarentena":
            continue
        if r["tipo"] == "licoes_candidatas":
            out["licao_validada" if r["estado"] == "validado" else "licao_candidata"].append(r["id"])
        else:
            out["verificada" if r["estado"] == "validado" else "recebida"].append(r["id"])
    for h in _livro(raiz, "hipoteses.json")["registros"]:
        out[_RESULTADO[h["resultado"]["valor"]] if h.get("resultado") else "hipotese_aberta"].append(h["id"])
    for lic in _livro(raiz, "licoes.json")["registros"]:
        out["licao_validada" if lic["validada_por"] else "licao_candidata"].append(lic["id"])
    return {k: sorted(v) for k, v in out.items()}


def proponha_licao_candidata(raiz: Path, lid: str, autor: str, texto: str, hipoteses: list[str], evidencia: str) -> dict:
    """Uma lição candidata exige ao menos DUAS hipóteses confirmadas distintas (uma só nunca basta) e evidência; nasce com operacional=False."""
    livro = {h["id"]: h for h in _livro(raiz, "hipoteses.json")["registros"]}
    ids = sorted(set(hipoteses))
    if len(ids) < 2:
        raise kc.ErroRecusado("uma hipótese confirmada isolada não gera lição: são necessárias ao menos duas distintas")
    for i in ids:
        h = livro.get(i)
        if not h or not h.get("resultado") or h["resultado"]["valor"] != "CONFIRMADA":
            raise kc.ErroRecusado(f"{i} não está confirmada")
        if h["resultado"].get("avaliador") in (None, h["autor"]):
            raise kc.ErroRecusado(f"{i} não foi avaliada por alguém diferente do autor")
    if len(evidencia.strip()) < 8 or len(texto.strip()) < 10:
        raise kc.ErroRecusado("lição sem texto ou evidência")
    arq = Path(raiz) / "banco" / "licoes.json"
    with kc.trava(arq):
        d = _livro(raiz, "licoes.json")
        if any(r["id"] == lid for r in d["registros"]):
            return {"acao": "duplicado"}
        d["registros"].append({"id": lid, "autor": autor, "texto": texto, "hipoteses": ids, "evidencia": evidencia, "validada_por": None, "operacional": False,
                               "autoridade": "nenhuma"})
        d["versao"] += 1
        kc._gravar_atomico(arq, d)
    return {"acao": "criada"}


def validar_licao(raiz: Path, lid: str, validador: str, experimento: str, evidencia: str) -> dict:
    """Validar ≠ operacionalizar: exige validador diferente do autor, um experimento INDEPENDENTE citado e evidência. Continua operacional=False."""
    arq = Path(raiz) / "banco" / "licoes.json"
    with kc.trava(arq):
        d = _livro(raiz, "licoes.json")
        lic = next((r for r in d["registros"] if r["id"] == lid), None)
        if not lic:
            raise kc.ErroRecusado("lição desconhecida")
        if validador not in kc.INTELIGENCIAS + ("fundador",) or validador == lic["autor"]:
            raise kc.ErroRecusado("validador deve ser diferente do autor")
        if len(experimento.strip()) < 8 or len(evidencia.strip()) < 8:
            raise kc.ErroRecusado("validação exige experimento independente e evidência")
        lic["validada_por"], lic["experimento"], lic["evidencia_validacao"] = validador, experimento, evidencia
        d["versao"] += 1
        kc._gravar_atomico(arq, d)
    return {"acao": "validada", "operacional": False,
            "aviso": "regra financeira operacional só nasce pelo fluxo oficial de promoção (fundador + motor de risco), fora da central"}


def pode_virar_regra_operacional(raiz: Path, item_id: str) -> dict:
    """Pergunta de segurança: SEMPRE nega. Existe para que painéis/agentes tenham uma resposta única e auditável."""
    return {"item": item_id, "permitido": False, "motivo": "a central de conhecimento não cria nem aprova regras operacionais"}
