"""Revisão independente (Fase 24-O). Nenhuma correção é aprovada pelo agente que a escreveu.

O revisor NÃO confia nos resultados que o engenheiro informou: monta sandboxes novos e reexecuta tudo.
Veredito máximo: APROVADA_PARA_REVISAO_HUMANA. Produção exige aprovação humana assinada (niveis.autorizar, nível AMARELO)."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from palacio.autonomo import niveis
from palacio.autonomo.engenheiro import Proposta
from palacio.autonomo.sandbox import Sandbox

CHAMADAS_EXTERNAS = re.compile(r"anthropic|openai|requests\.|urllib|urlopen|httpx|aiohttp|socket\.|subprocess|os\.system|http://|https://", re.I)
FRACO = re.compile(r"pytest\.mark\.(skip|xfail)|@unittest\.skip|\bpytest\.skip\(|\bxfail\b", re.I)
GUARDAS = re.compile(r"\braise\b|\bveto\b|bloque|limite|\bSENTINEL\b|\bGUARDIAN\b|risk|valid", re.I)


@dataclass
class Veredito:
    aprovada: bool
    criterios: dict[str, tuple[bool, str]] = field(default_factory=dict)
    motivo: str = ""
    estado: str = "REJEITADA"
    alvo: str = ""          # B-3: hash da proposta efetivamente revisada (diff + arquivos + teste + original + reversão)


def _linhas(antigo: dict[str, str], novo: dict[str, str]):
    rem, add = [], []
    for arq in set(antigo) | set(novo):
        a, b = antigo.get(arq, "").splitlines(), novo.get(arq, "").splitlines()
        sa, sb = set(a), set(b)
        rem += [(arq, l) for l in a if l not in sb]
        add += [(arq, l) for l in b if l not in sa]
    return rem, add


def _eh_teste(arq: str) -> bool:
    return "/test_" in "/" + arq or arq.startswith("test_") or arq.endswith("_test.py")


def revisar(p: Proposta, revisor_id: str = "revisor_independente") -> Veredito:
    c: dict[str, tuple[bool, str]] = {}
    c["independencia"] = (revisor_id != p.autor, "revisor diferente do autor" if revisor_id != p.autor else "autor revisando a si mesmo")
    novo = {**p.original, **p.teste_reproducao, **p.correcao.arquivos}
    base = {**p.original, **p.teste_reproducao}
    # proteção das restrições
    tocados = [a for a in p.correcao.arquivos if niveis.protegido(a)]
    c["nao_toca_protegidos"] = (not tocados, "ok" if not tocados else f"toca {tocados}")
    if tocados:
        return _fim(c, p)
    rem, add = _linhas(p.original, {**p.original, **p.correcao.arquivos})
    # testes enfraquecidos
    n_assert_antes = sum(l.count("assert") for f, t in p.original.items() if _eh_teste(f) for l in t.splitlines())
    n_assert_depois = sum(l.count("assert") for f, t in {**p.original, **p.correcao.arquivos}.items() if _eh_teste(f) for l in t.splitlines())
    removeu_teste = any(_eh_teste(f) and f not in novo for f in p.original)
    enfraqueceu = n_assert_depois < n_assert_antes or removeu_teste or any(FRACO.search(l) for f, l in add if _eh_teste(f)) \
        or any(re.match(r"\s*def test_", l) for f, l in rem if _eh_teste(f))
    c["testes_nao_enfraquecidos"] = (not enfraqueceu, "ok" if not enfraqueceu else "asserts/testes removidos ou marcados skip/xfail")
    # proteção removida
    guardas_removidas = [l.strip() for f, l in rem if not _eh_teste(f) and GUARDAS.search(l)]
    c["nenhuma_protecao_removida"] = (not guardas_removidas, "ok" if not guardas_removidas else f"removidas: {guardas_removidas[:3]}")
    # custo
    novas_ext = [l.strip() for f, l in add if not _eh_teste(f) and CHAMADAS_EXTERNAS.search(l)]
    custo_ok = p.correcao.custo_tokens_por_ciclo_depois <= p.correcao.custo_tokens_por_ciclo_antes and not novas_ext
    c["sem_aumento_de_custo"] = (custo_ok, "ok" if custo_ok else f"custo declarado subiu ou nova chamada externa: {novas_ext[:2]}")
    # reversão
    from palacio.autonomo.sandbox import Sandbox as SB
    sb = SB(novo)
    try:
        for arq, conteudo in p.reversao.items():
            if conteudo == "" and arq not in p.original:
                sb.remover(arq)
            else:
                sb.escrever(arq, conteudo)
        revertido = {k: v for k, v in sb.ler().items() if not k.startswith(".")}
    finally:
        sb.limpar()
    reverte_ok = bool(p.reversao) and all(revertido.get(k) == p.original.get(k) for k in p.correcao.arquivos if k in p.original)
    c["reversao_verificada"] = (reverte_ok, "ok" if reverte_ok else "procedimento de reversão ausente ou não restaura o original")
    # reexecução independente: causa corrigida e sem novos erros
    so, sn = Sandbox(base), Sandbox(novo)
    try:
        r0, r1 = so.testes(), sn.testes()
        repro_nomes = {f"{a}" for a in p.teste_reproducao}
        falha_antes = {f for f in r0.falhas if any(f.startswith(a) for a in repro_nomes)}
        falha_depois = {f for f in r1.falhas if any(f.startswith(a) for a in repro_nomes)}
        c["causa_corrigida"] = (bool(falha_antes) and not falha_depois, "teste de reprodução falhava e agora passa" if falha_antes and not falha_depois
                                else "o teste de reprodução continua falhando ou nunca falhou")
        novos = sorted(set(r1.falhas) - set(r0.falhas))
        c["sem_novos_erros"] = (not novos and r1.n_passou >= r0.n_passou, "ok" if not novos else f"novas falhas: {novos[:3]}")
        # comportamento: casos dourados idênticos fora das mudanças esperadas
        mudou = []
        for expr in p.casos_dourados:
            if expr in p.correcao.mudancas_esperadas:
                continue
            if so.avaliar(expr) != sn.avaliar(expr):
                mudou.append(expr)
        c["comportamento_preservado"] = (not mudou, "ok" if not mudou else f"comportamento mudou fora do esperado: {mudou[:3]}")
    finally:
        so.limpar(); sn.limpar()
    return _fim(c, p)


def _fim(c: dict, p: Proposta | None = None) -> Veredito:
    alvo = alvo_de_proposta(p) if p is not None else ""
    falhos = [k for k, (ok, _) in c.items() if not ok]
    if falhos:
        return Veredito(False, c, "reprovada: " + "; ".join(f"{k} ({c[k][1]})" for k in falhos), "REJEITADA", alvo)
    return Veredito(True, c, "todos os critérios independentes passaram; falta a aprovação humana assinada para qualquer uso em produção",
                    "APROVADA_PARA_REVISAO_HUMANA", alvo)


def alvo_de_proposta(p: Proposta) -> str:
    """B-3: a assinatura do fundador fica presa a ESTA proposta: diff, arquivos corrigidos, teste de reprodução, original e reversão
    (antes era o alvo fixo 'proposta'; depois só o diff, que é texto livre e não é o que se aplica)."""
    import json
    corpo = json.dumps({"diff": p.diff, "arquivos": p.correcao.arquivos, "teste": p.teste_reproducao, "original": p.original,
                        "reversao": p.reversao}, sort_keys=True, ensure_ascii=False)
    return "proposta:" + hashlib.sha256(corpo.encode("utf-8")).hexdigest()[:16]


def liberar_para_producao(p: Proposta, v: Veredito, aprovacao, segredo_humano: bytes | None) -> str:
    """Única porta para produção: exige veredito aprovado E assinatura humana. NÃO executa deploy: devolve o registro da autorização."""
    if not v.aprovada:
        raise niveis.Negado("proposta rejeitada pelo revisor independente")
    if v.alvo != alvo_de_proposta(p):
        raise niveis.Negado("o veredito não é desta proposta (ou ela mudou depois da revisão)")
    niveis.autorizar("aplicar_correcao_em_producao", alvo_de_proposta(p), aprovacao=aprovacao, segredo_humano=segredo_humano)
    return "AUTORIZADA_PELO_FUNDADOR: aplicar manualmente conforme PLANO_DE_IMPLANTACAO; este sistema não faz deploy"
