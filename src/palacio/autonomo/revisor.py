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


@dataclass(frozen=True)
class EntradasRevisor:
    """B-4: o que o REVISOR traz de próprio. Testes e casos dourados escritos/escolhidos por ele (origem == revisor_id), nunca derivados
    do gerador. Sem isso não há independência verificável e a proposta não pode ser aprovada."""
    origem: str
    testes: dict[str, str] = field(default_factory=dict)
    casos_dourados: tuple[str, ...] = ()


def _h(txt: str) -> str:
    return hashlib.sha256(txt.encode("utf-8")).hexdigest()[:16]


def _id(x: str) -> str:
    return " ".join((x or "").split()).casefold()


@dataclass
class Veredito:
    aprovada: bool
    criterios: dict[str, tuple[bool, str]] = field(default_factory=dict)
    motivo: str = ""
    estado: str = "REJEITADA"
    prova: dict = field(default_factory=dict)   # B-4: prova registrada da independência (ids, hashes das entradas, sobreposição, resultados)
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


def _independencia(p: Proposta, revisor_id: str, ent: EntradasRevisor | None) -> tuple[dict[str, tuple[bool, str]], dict]:
    """B-4: independência VERIFICÁVEL: (1) revisor_id não vazio e diferente do autor (comparação normalizada, sem maiúsculas/espaços);
    (2) entradas próprias do revisor, com origem == revisor_id; (3) nenhuma entrada coincide com o que o gerador forneceu."""
    c: dict[str, tuple[bool, str]] = {}
    prova: dict = {"revisor_id": revisor_id, "autor": p.autor}
    id_ok = bool(_id(revisor_id)) and _id(revisor_id) != _id(p.autor)
    c["independencia"] = (id_ok, "revisor diferente do autor" if id_ok else "revisor vazio ou igual ao autor")
    gerador_arqs = {**p.teste_reproducao, **p.correcao.arquivos}
    prova["gerador"] = {"testes_sha": sorted(_h(v) for v in p.teste_reproducao.values()), "casos": sorted(p.casos_dourados)}
    if ent is None or not (ent.testes or ent.casos_dourados):
        c["entradas_independentes"] = (False, "o revisor não trouxe testes/casos próprios: independência apenas nominal")
        prova["entradas"] = None
        return c, prova
    sobre: list[str] = []
    if _id(ent.origem) != _id(revisor_id):
        sobre.append(f"origem das entradas ({ent.origem!r}) não é o revisor")
    sobre += [f"caso igual ao do gerador: {x}" for x in ent.casos_dourados if x in p.casos_dourados]
    ger_hash = {_h(v) for v in gerador_arqs.values()} | {_h(v) for v in p.original.values()}
    for nome, txt in ent.testes.items():
        if nome in gerador_arqs or nome in p.original:
            sobre.append(f"teste com o mesmo nome de arquivo do gerador/projeto: {nome}")
        if _h(txt) in ger_hash:
            sobre.append(f"teste com conteúdo igual ao fornecido pelo gerador: {nome}")
    prova["entradas"] = {"origem": ent.origem, "testes": {n: _h(t) for n, t in sorted(ent.testes.items())},
                         "casos": sorted(ent.casos_dourados), "sobreposicao": sobre}
    c["entradas_independentes"] = (not sobre, "entradas próprias do revisor, sem sobreposição com o gerador" if not sobre else "; ".join(sobre[:3]))
    return c, prova


def revisar(p: Proposta, revisor_id: str = "revisor_independente", entradas: EntradasRevisor | None = None) -> Veredito:
    c, prova = _independencia(p, revisor_id, entradas)
    ent = entradas if c["entradas_independentes"][0] else None
    if not (c["independencia"][0] and c["entradas_independentes"][0]):
        return _fim(c, p, prova)                         # sem independência verificável não há o que reexecutar: reprovada de imediato
    novo = {**p.original, **p.teste_reproducao, **p.correcao.arquivos}
    base = {**p.original, **p.teste_reproducao}
    # proteção das restrições
    tocados = [a for a in p.correcao.arquivos if niveis.protegido(a)]
    c["nao_toca_protegidos"] = (not tocados, "ok" if not tocados else f"toca {tocados}")
    if tocados:
        return _fim(c, p, prova)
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
    prop_t = ent.testes if ent else {}
    so, sn = Sandbox({**base, **prop_t}), Sandbox({**novo, **prop_t})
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
        if ent and ent.testes:
            nomes = set(ent.testes)
            ind_antes = {f for f in r0.falhas if any(f.startswith(a) for a in nomes)}
            ind_depois = {f for f in r1.falhas if any(f.startswith(a) for a in nomes)}
            prova["resultado_testes_do_revisor"] = {"falhas_antes": sorted(ind_antes), "falhas_depois": sorted(ind_depois)}
            c["testes_do_revisor_passam"] = (not ind_depois, "ok" if not ind_depois else f"testes próprios do revisor falham: {sorted(ind_depois)[:3]}")
        mudou = []
        for expr in (*p.casos_dourados, *(ent.casos_dourados if ent else ())):
            if expr in p.correcao.mudancas_esperadas:
                continue
            if so.avaliar(expr) != sn.avaliar(expr):
                mudou.append(expr)
        c["comportamento_preservado"] = (not mudou, "ok" if not mudou else f"comportamento mudou fora do esperado: {mudou[:3]}")
    finally:
        so.limpar(); sn.limpar()
    prova["sandboxes_novos"] = True                      # montados nesta chamada a partir do conteúdo, sem reaproveitar resultados do engenheiro
    return _fim(c, p, prova)


def _fim(c: dict, p: Proposta | None = None, prova: dict | None = None) -> Veredito:
    alvo = alvo_de_proposta(p) if p is not None else ""
    falhos = [k for k, (ok, _) in c.items() if not ok]
    if falhos:
        return Veredito(False, c, "reprovada: " + "; ".join(f"{k} ({c[k][1]})" for k in falhos), "REJEITADA", prova or {}, alvo)
    return Veredito(True, c, "todos os critérios independentes passaram; falta a aprovação humana assinada para qualquer uso em produção",
                    "APROVADA_PARA_REVISAO_HUMANA", prova or {}, alvo)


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
