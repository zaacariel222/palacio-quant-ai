"""Engenheiro de software autônomo (Fase 24-O) — EXPERIMENTAL, SOMENTE SANDBOX, sem chamada paga.

Pipeline: erro sanitizado -> componentes envolvidos -> teste de reprodução (DEVE falhar no original) -> patch -> testes no sandbox ->
comparação antes/depois -> documentação -> submissão ao revisor INDEPENDENTE. O engenheiro nunca aprova o próprio código, nunca toca
caminho protegido, não tem credenciais, não faz deploy (não existe função de deploy no pacote).
O gerador de patches é um ADAPTADOR INJETADO: nos testes é determinístico (simulado). Um adaptador com IA real exigiria autorização e orçamento."""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from typing import Protocol

from palacio.autonomo import niveis
from palacio.autonomo.sandbox import CaminhoProibido, Sandbox, ResultadoTestes

from palacio.resiliencia.segredos import SEGREDO  # fonte única


def sanitizar(texto: str, limite: int = 2000) -> str:
    return SEGREDO.sub("[oculto]", texto)[:limite]


def componentes(traceback: str) -> list[str]:
    vistos: list[str] = []
    for m in re.finditer(r'File "([^"]+)", line \d+, in (\w+)', traceback):
        arq = m.group(1).replace("\\", "/").split("/")[-1]
        if arq not in vistos and not arq.startswith("test_"):
            vistos.append(arq)
    return vistos


class Gerador(Protocol):
    def teste_de_reproducao(self, erro: str, componentes: list[str], arquivos: dict[str, str]) -> dict[str, str]: ...
    def patch(self, erro: str, componentes: list[str], arquivos: dict[str, str]) -> "Correcao": ...


@dataclass
class Correcao:
    arquivos: dict[str, str]                  # caminho -> novo conteúdo (só os alterados)
    custo_tokens_por_ciclo_antes: int = 0     # declarado; o revisor confere por análise estática do diff
    custo_tokens_por_ciclo_depois: int = 0
    mudancas_esperadas: tuple[str, ...] = ()  # expressões cujo resultado PODE mudar (o resto deve ficar idêntico)
    explicacao: str = ""


@dataclass
class Proposta:
    erro_sanitizado: str
    componentes: list[str]
    original: dict[str, str]
    teste_reproducao: dict[str, str]
    correcao: Correcao
    diff: str
    reversao: dict[str, str]                  # conteúdo ORIGINAL dos arquivos alterados (para desfazer)
    antes: ResultadoTestes
    depois: ResultadoTestes
    casos_dourados: tuple[str, ...]
    autor: str = "engenheiro_autonomo"
    documentacao: str = ""
    estado: str = "SUBMETIDA_AO_REVISOR"      # nunca "aprovada": só humano (nível AMARELO) leva à produção


def _diff(antigo: dict[str, str], novo: dict[str, str]) -> str:
    out = []
    for arq in sorted(set(antigo) | set(novo)):
        a, b = antigo.get(arq, ""), novo.get(arq, "")
        if a != b:
            out += list(difflib.unified_diff(a.splitlines(), b.splitlines(), f"a/{arq}", f"b/{arq}", lineterm=""))
    return "\n".join(out)


class Engenheiro:
    def __init__(self, gerador: Gerador):
        self.gerador = gerador

    def investigar(self, arquivos: dict[str, str], erro: str, casos_dourados: tuple[str, ...] = ()) -> Proposta | str:
        erro_s = sanitizar(erro)
        comps = componentes(erro)
        # 1) reproduzir
        repro = self.gerador.teste_de_reproducao(erro_s, comps, dict(arquivos))
        try:
            sb = Sandbox({**arquivos, **repro})
        except CaminhoProibido as e:                       # B-2: falha fechada com resultado explícito, nunca exceção
            return f"RECUSADO: o teste de reprodução toca caminho proibido ({e}); nada foi executado nem proposto"
        try:
            antes = sb.testes()
        finally:
            sb.limpar()
        if antes.passou:
            return "NAO_REPRODUZIDO: o teste de reprodução passou no código original; nenhuma correção proposta"
        # 2) corrigir (somente arquivos não protegidos)
        corr = self.gerador.patch(erro_s, comps, dict(arquivos))
        for caminho in corr.arquivos:
            if niveis.protegido(caminho):
                return f"RECUSADO: o patch toca caminho protegido ({caminho}); o engenheiro não altera restrições, risco ou credenciais"
        novo = {**arquivos, **repro, **corr.arquivos}
        try:
            sb2 = Sandbox(novo)
        except CaminhoProibido as e:
            return f"RECUSADO: {e}"
        try:
            depois = sb2.testes()
        finally:
            sb2.limpar()
        alterados = {k: arquivos.get(k, "") for k in corr.arquivos}
        diff = _diff({**arquivos, **repro}, novo)
        doc = (f"# Proposta de correção (sandbox)\nErro (sanitizado): {erro_s[:300]}\nComponentes: {', '.join(comps) or 'não identificados'}\n"
               f"Antes: {antes.n_passou} ok / {antes.n_falhou} falhas. Depois: {depois.n_passou} ok / {depois.n_falhou} falhas.\n"
               f"Explicação: {corr.explicacao}\nReversão: restaurar os arquivos originais listados em `reversao`.\n"
               "Estado: SUBMETIDA AO REVISOR INDEPENDENTE; produção exige aprovação humana assinada (nível AMARELO).")
        return Proposta(erro_s, comps, dict(arquivos), repro, corr, diff, alterados, antes, depois, casos_dourados, documentacao=doc)
