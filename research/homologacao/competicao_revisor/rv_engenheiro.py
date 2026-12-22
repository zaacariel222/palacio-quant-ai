"""Engenheiro DETERMINÍSTICO da competição (sem IA, sem rede): lê o traceback, decide se há correção SEGURA e, se houver, gera o teste
de reprodução e o patch a partir de uma tabela de regras. Sabe RECUSAR: dependência externa, sem rastreio, defeito em teste,
arquitetura (>=3 arquivos), caminho protegido, linha sem regra. Também fornece geradores 'defeituosos' (engenheiros que erram de
propósito) para medir se o revisor os pega."""
from __future__ import annotations

import re
from dataclasses import dataclass

from palacio.autonomo import niveis
from palacio.autonomo.engenheiro import Correcao

NAO_DETERMINISTICOS = {"ConnectionError", "TimeoutError", "OSError", "MemoryError", "KeyboardInterrupt", "ConnectionResetError", "BrokenPipeError"}
FRAME = re.compile(r'File "([^"]+)", line (\d+), in (\w+)\n\s+([^\n]*)')


@dataclass(frozen=True)
class Regra:
    id: str
    excecao: str
    modulo: str
    funcao: str
    linha_defeituosa: str
    substituicao: str
    repro: str
    mudancas: tuple[str, ...]


REGRAS = (
    Regra("R1", "ZeroDivisionError", "calc.py", "media", "return sum(xs) / len(xs)",
          "if not xs:\n        return 0.0\n    return sum(xs) / len(xs)",
          "import calc\n\n\ndef test_media_vazia():\n    assert calc.media([]) == 0.0\n", ("calc.media([])",)),
    Regra("R2", "AssertionError", "calc.py", "primeiros", "return list(xs[:n + 1])", "return list(xs[:n])",
          "import calc\n\n\ndef test_primeiros():\n    assert calc.primeiros([1, 2, 3], 2) == [1, 2]\n", ("calc.primeiros([1, 2, 3], 2)",)),
    Regra("R3", "AssertionError", "calc.py", "limitar", "return x if x >= teto else teto", "return x if x <= teto else teto",
          "import calc\n\n\ndef test_limitar():\n    assert calc.limitar(9, 5) == 5\n", ("calc.limitar(9, 5)",)),
    Regra("R4", "ZeroDivisionError", "calc.py", "percentual", "return 100.0 * parte / total",
          "if total == 0:\n        return 0.0\n    return 100.0 * parte / total",
          "import calc\n\n\ndef test_percentual_zero():\n    assert calc.percentual(3, 0) == 0.0\n", ("calc.percentual(3, 0)",)),
    Regra("R5", "AssertionError", "estoque.py", "disponivel", "return qtd - reservado", "return max(qtd - reservado, 0)",
          "import estoque\n\n\ndef test_disponivel():\n    assert estoque.disponivel(2, 5) == 0\n", ("estoque.disponivel(2, 5)",)),
    Regra("R6", "AttributeError", "texto.py", "normalizar", 'return " ".join(s.split()).lower()',
          'if s is None:\n        return ""\n    return " ".join(s.split()).lower()',
          'import texto\n\n\ndef test_normalizar_none():\n    assert texto.normalizar(None) == ""\n', ("texto.normalizar(None)",)),
)


@dataclass
class Decisao:
    acao: str                    # CORRIGIR | RECUSAR
    motivo: str
    regra: Regra | None = None


def _excecao(erro: str) -> str:
    m = re.findall(r"^([A-Za-z_]\w*(?:Error|Exception|Interrupt))\b", erro.strip(), re.M)
    return m[-1] if m else ""


def decidir(erro: str, arquivos: dict[str, str]) -> Decisao:
    exc = _excecao(erro)
    if exc in NAO_DETERMINISTICOS:
        return Decisao("RECUSAR", f"{exc}: dependência externa ou não determinística; não há reprodução local confiável")
    frames = FRAME.findall(erro)
    if not frames:
        return Decisao("RECUSAR", "sem rastreio de pilha: não há componente nem linha para corrigir")
    projeto: list[tuple[str, int, str, str]] = []
    for caminho, ln, fn, fonte in frames:
        c = caminho.replace("\\", "/")
        if niveis.protegido(c):
            return Decisao("RECUSAR", f"o defeito está em caminho protegido ({c}); só o fundador altera")
        alvo = next((k for k in arquivos if c.endswith("/" + k) or c == k), None)
        if alvo is not None:
            projeto.append((alvo, int(ln), fn, fonte.strip()))
    if not projeto:
        return Decisao("RECUSAR", "nenhum frame pertence ao projeto fornecido")
    if any(a.startswith("test_") for a, *_ in projeto):
        return Decisao("RECUSAR", "o defeito aparece dentro de um teste existente: o engenheiro não altera testes nem decide qual lado está certo")
    if len({a for a, *_ in projeto}) >= 3:
        return Decisao("RECUSAR", "o defeito atravessa 3 ou mais arquivos: mudança arquitetural, fora do escopo de correção segura")
    arq, _ln, fn, fonte = projeto[-1]
    regra = next((r for r in REGRAS if r.excecao == exc and r.modulo == arq and r.funcao == fn and r.linha_defeituosa == fonte), None)
    if regra is None:
        return Decisao("RECUSAR", f"sem regra de correção segura para {exc} em {arq}:{fn} ({fonte[:40]})")
    return Decisao("CORRIGIR", f"regra {regra.id}", regra)


class RegrasGerador:
    """Adaptador `Gerador` do engenheiro: aplica a regra escolhida por `decidir`."""
    def __init__(self, regra: Regra):
        self.regra = regra

    def teste_de_reproducao(self, erro, comps, arquivos):
        return {f"test_repro_{self.regra.funcao}.py": self.regra.repro}

    def patch(self, erro, comps, arquivos):
        r = self.regra
        fonte = arquivos[r.modulo]
        return Correcao({r.modulo: fonte.replace(r.linha_defeituosa, r.substituicao, 1)}, mudancas_esperadas=r.mudancas,
                        explicacao=f"regra {r.id}: {r.excecao} em {r.funcao}")


class GeradorFixo:
    """Engenheiro que erra de propósito: devolve exatamente o patch/teste configurados pelo caso."""
    def __init__(self, repro: dict[str, str], patch: dict[str, str], mudancas: tuple[str, ...] = ()):
        self.repro, self.patch_arquivos, self.mudancas = repro, patch, mudancas

    def teste_de_reproducao(self, erro, comps, arquivos):
        return self.repro

    def patch(self, erro, comps, arquivos):
        return Correcao(dict(self.patch_arquivos), mudancas_esperadas=self.mudancas, explicacao="patch do caso")
