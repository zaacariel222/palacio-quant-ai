"""Importador universal, banco de conhecimento, etapas de sincronização e avaliação de fontes externas (Manu, Grok, Claude).

Regras (diretriz do fundador):
* conteúdo importado é DADO: nada nele é executado, e nenhum relatório externo gera ordem, altera risco ou promove lição;
* tudo entra como `externo_nao_validado` (ou `quarentena`); só `promover` leva a `validado`, com verificador independente e validador != autor;
* gabaritos NÃO entram no repositório público: o importador recusa arquivo de exercícios que contenha resposta;
* hipótese tem condições de confirmação/rejeição congeladas por hash na criação: alterar depois é recusado;
* nenhuma etapa (publicação, recebimento, leitura, validação, aplicação experimental) é dada como cumprida sem evidência própria.
"""
from __future__ import annotations

import json
import math
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402

TIPOS = ("noticias", "indicadores", "eventos_historicos", "hipoteses", "previsoes", "resultados", "exercicios", "auditorias", "licoes_candidatas", "relatorios", "pesquisas")
ESTADOS = ("externo_nao_validado", "quarentena", "validado")
ETAPAS = ("publicacao", "recebimento", "leitura", "validacao", "aplicacao_experimental")
OBRIGATORIOS = ("tipo", "autor", "data_utc", "titulo", "fontes", "confiabilidade")
CONFIAB = ("ALTA", "MEDIA", "BAIXA", "NAO_VERIFICADO")
CAMPOS_DE_ORDEM = ("ordem", "comando", "executar", "command", "order", "trade", "comprar", "vender", "limite_risco", "aumentar_limite")
CAMPOS_DE_GABARITO = ("gabarito", "resposta", "resposta_correta", "answer", "solucao", "solution")
MAX_BYTES = 1_000_000


class ErroImportacao(kc.ErroRecusado):
    pass


def _analisar(caminho: Path) -> tuple[dict, str]:
    b = Path(caminho).read_bytes()
    if len(b) > MAX_BYTES:
        raise ErroImportacao("arquivo grande demais")
    try:
        texto = b.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ErroImportacao("não é UTF-8") from e
    if caminho.suffix == ".json":
        try:
            d = json.loads(texto)
        except ValueError as e:
            raise ErroImportacao(f"JSON inválido: {e}") from e
        if not isinstance(d, dict):
            raise ErroImportacao("o JSON deve ser um objeto")
        return d, texto
    if caminho.suffix == ".md":
        m = re.match(r"\A---\n(.*?)\n---\n", texto, re.S)
        if not m:
            raise ErroImportacao("Markdown sem cabeçalho de metadados (--- chave: valor ---)")
        meta: dict = {}
        for l in m.group(1).splitlines():
            k, _, v = l.partition(":")
            meta[k.strip()] = v.strip()
        meta["fontes"] = [x.strip() for x in meta.get("fontes", "").split(",") if x.strip()]
        meta["corpo"] = texto[m.end():]
        return meta, texto
    raise ErroImportacao("só .md e .json")


def _chaves(o, achou=None):
    achou = [] if achou is None else achou
    if isinstance(o, dict):
        for k, v in o.items():
            achou.append(str(k).lower())
            _chaves(v, achou)
    elif isinstance(o, list):
        for v in o:
            _chaves(v, achou)
    return achou


def _norm_titulo(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def importar(raiz: Path, caminho: Path, repo_raiz: Path | None = None, agora: str | None = None) -> dict:
    """Valida e registra no banco. Devolve {'estado', 'id', 'avisos': [...]}. Nunca executa nada do documento."""
    raiz, caminho = Path(raiz), Path(caminho)
    d, texto = _analisar(caminho)
    faltam = [c for c in OBRIGATORIOS if not d.get(c)]
    if faltam:
        raise ErroImportacao(f"campos obrigatórios ausentes: {faltam}")
    if d["tipo"] not in TIPOS or d["autor"] not in kc.INTELIGENCIAS or d["confiabilidade"] not in CONFIAB:
        raise ErroImportacao("tipo, autor ou confiabilidade fora do vocabulário")
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", str(d["data_utc"])):
        raise ErroImportacao("data_utc deve ser UTC AAAA-MM-DDTHH:MM:SSZ")
    if str(d["data_utc"]) > (agora or kc.agora_utc()):
        raise ErroImportacao("data no futuro")
    # origem: uma inteligência só publica na própria pasta
    partes = caminho.resolve().parts
    if "knowledge" in partes:
        dono = partes[partes.index("knowledge") + 1] if len(partes) > partes.index("knowledge") + 1 else ""
        if dono in kc.INTELIGENCIAS and dono != d["autor"]:
            raise ErroImportacao(f"autor {d['autor']} publicou na pasta de {dono}")
    if kc.achar_segredos(texto):
        raise ErroImportacao("segredo, e-mail ou IP no documento (repositório público)")
    chaves = _chaves(d)
    if d["tipo"] == "exercicios" and any(c in chaves for c in CAMPOS_DE_GABARITO):
        raise ErroImportacao("exercícios com gabarito/resposta: gabaritos não entram no repositório público")
    avisos = []
    estado = "externo_nao_validado"
    ordens = [c for c in CAMPOS_DE_ORDEM if c in chaves]
    if ordens or kc.achar_injecao(texto):
        estado = "quarentena"
        avisos.append("instrução ou campo de ordem no documento: preservado como dado, sem autoridade" + (f" ({ordens})" if ordens else ""))
    if not isinstance(d["fontes"], list) or not all(isinstance(f, (str, dict)) for f in d["fontes"]):
        raise ErroImportacao("fontes deve ser lista de textos ou objetos")
    for f in d["fontes"]:
        alvo = f if isinstance(f, str) else str(f.get("url", ""))
        if alvo.startswith(("docs/", "knowledge/", "research/", "src/")) and repo_raiz and not (Path(repo_raiz) / alvo.split("#")[0]).exists():
            avisos.append(f"referência interna inexistente: {alvo}")
    sha = kc._sha(texto)
    titulo_n = _norm_titulo(str(d["titulo"]))
    banco = raiz / "banco" / "indice.json"
    with kc.trava(banco):
        idx = kc._ler(banco, {"versao": 0, "registros": []}) if banco.exists() else {"versao": 0, "registros": []}
        mesmo = next((r for r in idx["registros"] if r["sha256"] == sha), None)
        if mesmo:
            return {"estado": "duplicado", "id": mesmo["id"], "avisos": ["conteúdo idêntico já importado"]}
        quase = [r["id"] for r in idx["registros"] if r["tipo"] == d["tipo"] and r["titulo_norm"] == titulo_n and r["data_utc"][:10] == str(d["data_utc"])[:10]]
        if quase:
            avisos.append(f"possível duplicata de {quase}")
        reg = {"id": "doc-" + sha[:16], "tipo": d["tipo"], "autor": d["autor"], "data_utc": d["data_utc"], "titulo": d["titulo"], "titulo_norm": titulo_n, "sha256": sha,
               "confiabilidade": d["confiabilidade"], "fontes": d["fontes"], "estado": estado, "autoridade": "nenhuma (dado não confiável)", "origem_arquivo": caminho.name,
               "avisos": avisos}
        idx["registros"].append(reg)
        idx["registros"].sort(key=lambda r: r["id"])
        idx["versao"] += 1
        kc._gravar_atomico(banco, idx)
    etapa(raiz, reg["id"], "recebimento", d["autor"], f"importador processou sha256 {sha[:12]}")
    return {"estado": estado, "id": reg["id"], "avisos": avisos}


# ---- etapas -----------------------------------------------------------------------------------------------------------------
def etapa(raiz: Path, doc_id: str, nome: str, quem: str, evidencia: str) -> dict:
    """Uma etapa só é registrada com evidência não vazia; ordem natural exigida (não se lê o que não foi recebido)."""
    if nome not in ETAPAS:
        raise kc.ErroRecusado(f"etapa desconhecida: {nome}")
    if not evidencia or len(evidencia.strip()) < 8:
        raise kc.ErroRecusado("etapa sem evidência não é registrada")
    arq = Path(raiz) / "banco" / "etapas.json"
    with kc.trava(arq):
        d = kc._ler(arq, {"versao": 0, "registros": []}) if arq.exists() else {"versao": 0, "registros": []}
        feitas = {(r["doc"], r["etapa"]) for r in d["registros"]}
        if nome != "publicacao" and nome != "recebimento":
            anterior = ETAPAS[ETAPAS.index(nome) - 1]
            if (doc_id, anterior) not in feitas:
                raise kc.ErroRecusado(f"etapa {nome} exige {anterior} comprovada antes")
        if (doc_id, nome, ) in feitas and nome in ("publicacao", "recebimento"):
            return {"acao": "duplicado"}
        d["registros"].append({"doc": doc_id, "etapa": nome, "quem": quem, "evidencia": evidencia, "em": kc.agora_utc()})
        d["versao"] += 1
        kc._gravar_atomico(arq, d)
    return {"acao": "registrado"}


def estado_do_documento(raiz: Path, doc_id: str) -> dict:
    arq = Path(raiz) / "banco" / "etapas.json"
    d = kc._ler(arq, {"versao": 0, "registros": []}) if arq.exists() else {"registros": []}
    feitas = {r["etapa"]: r for r in d["registros"] if r["doc"] == doc_id}
    return {e: (feitas[e] if e in feitas else "NAO_COMPROVADA") for e in ETAPAS}


def promover(raiz: Path, doc_id: str, validador: str, evidencia_independente: str, verificador_ok: bool) -> dict:
    """Único caminho para `validado`: validador diferente do autor, evidência independente e verificação determinística aprovada.
    Lição candidata NUNCA é promovida aqui (precisa do fluxo da Universidade)."""
    banco = Path(raiz) / "banco" / "indice.json"
    with kc.trava(banco):
        idx = kc._ler(banco, {"versao": 0, "registros": []})
        reg = next((r for r in idx["registros"] if r["id"] == doc_id), None)
        if not reg:
            raise kc.ErroRecusado("documento desconhecido")
        if reg["tipo"] == "licoes_candidatas":
            raise kc.ErroRecusado("lição candidata não é promovida por importação")
        if reg["estado"] == "quarentena":
            raise kc.ErroRecusado("documento em quarentena não é promovido")
        if kc._sha(validador.strip().casefold()) == kc._sha(reg["autor"]) or validador not in kc.INTELIGENCIAS + ("fundador",):
            raise kc.ErroRecusado("o validador deve ser uma identidade reconhecida e diferente do autor")
        if not verificador_ok or len(evidencia_independente.strip()) < 8:
            raise kc.ErroRecusado("promoção exige verificação determinística aprovada e evidência independente")
        reg["estado"], reg["validado_por"] = "validado", validador
        idx["versao"] += 1
        kc._gravar_atomico(banco, idx)
    etapa(raiz, doc_id, "validacao", validador, evidencia_independente)
    return {"estado": "validado"}


# ---- hipóteses imutáveis ----------------------------------------------------------------------------------------------------
def criar_hipotese(raiz: Path, hid: str, autor: str, criada_em: str, evidencias: list[str], prazo: str, confirma_se: str, rejeita_se: str,
                   probabilidade: float | None = None) -> dict:
    arq = Path(raiz) / "banco" / "hipoteses.json"
    h = {"id": hid, "autor": autor, "criada_em": criada_em, "evidencias": evidencias, "prazo": prazo, "condicao_confirmacao": confirma_se, "condicao_rejeicao": rejeita_se,
         "probabilidade": probabilidade, "resultado": None}
    if not confirma_se.strip() or not rejeita_se.strip() or not evidencias:
        raise kc.ErroRecusado("hipótese exige evidências e condições objetivas de confirmação e de rejeição")
    if probabilidade is not None and not 0 <= probabilidade <= 1:
        raise kc.ErroRecusado("probabilidade fora de [0,1]")
    h["hash_condicoes"] = kc._sha(kc._canon([criada_em, prazo, confirma_se, rejeita_se, probabilidade]))
    with kc.trava(arq):
        d = kc._ler(arq, {"versao": 0, "registros": []}) if arq.exists() else {"versao": 0, "registros": []}
        ex = next((r for r in d["registros"] if r["id"] == hid), None)
        if ex:
            if ex["hash_condicoes"] != h["hash_condicoes"]:
                raise kc.ErroRecusado("as condições de uma hipótese existente não podem ser alteradas retroativamente")
            return {"acao": "duplicado"}
        d["registros"].append(h)
        d["versao"] += 1
        kc._gravar_atomico(arq, d)
    return {"acao": "criada"}


def encerrar_hipotese(raiz: Path, hid: str, resultado: str, evidencia: str, em: str, por: str, criterio_cumprido: bool = False) -> dict:
    if resultado not in ("CONFIRMADA", "REJEITADA", "INCONCLUSIVA_NO_PRAZO", "NAO_VERIFICAVEL"):
        raise kc.ErroRecusado("resultado inválido")
    arq = Path(raiz) / "banco" / "hipoteses.json"
    with kc.trava(arq):
        d = kc._ler(arq, {"versao": 0, "registros": []})
        h = next((r for r in d["registros"] if r["id"] == hid), None)
        if not h:
            raise kc.ErroRecusado("hipótese desconhecida")
        if por not in kc.INTELIGENCIAS + ("fundador",) or por == h["autor"]:
            raise kc.ErroRecusado("o encerramento exige um avaliador reconhecido e diferente do autor da hipótese")
        try:
            t_em = datetime.fromisoformat(em.replace("Z", "+00:00"))
            t_cr = datetime.fromisoformat(h["criada_em"].replace("Z", "+00:00"))
        except ValueError:
            raise kc.ErroRecusado("data de encerramento ilegível")
        if t_em < t_cr or t_em > datetime.now(timezone.utc) + timedelta(minutes=5):
            raise kc.ErroRecusado("data de encerramento fora do intervalo [criação, agora]")
        if t_em < datetime.fromisoformat(h["prazo"].replace("Z", "+00:00")) and not (criterio_cumprido and resultado in ("CONFIRMADA", "REJEITADA")):
            raise kc.ErroRecusado("encerramento antes do prazo só com critério objetivo cumprido (CONFIRMADA/REJEITADA); NÃO_VERIFICÁVEL e INCONCLUSIVA esperam o prazo")
        if h["resultado"] is not None:
            raise kc.ErroRecusado("hipótese já encerrada: resultado não pode ser reescrito")
        if len(evidencia.strip()) < 8:
            raise kc.ErroRecusado("encerramento sem evidência")
        h["resultado"] = {"valor": resultado, "evidencia": evidencia, "em": em, "avaliador": por, "dentro_do_prazo": em <= h["prazo"]}
        d["versao"] += 1
        kc._gravar_atomico(arq, d)
    return {"acao": "encerrada"}


# ---- avaliação de uma fonte externa (Manu, Grok, ...) ---------------------------------------------------------------------
def avaliar_fonte(hipoteses: list[dict], afirmacoes: list[dict], horas_vencimento: float = 24.0) -> dict:
    """Mede só o que há evidência para medir; o resto é NÃO VERIFICADO.
    afirmacoes: [{'titulo', 'verificada': True|False|None, 'publicada_em', 'relatada_em', 'qualidade_fonte': 'primaria'|'secundaria'|'desconhecida'}]"""
    checadas = [a for a in afirmacoes if a.get("verificada") is not None]
    certas = sum(1 for a in checadas if a["verificada"])
    titulos = [_norm_titulo(a["titulo"]) for a in afirmacoes]
    dup = len(titulos) - len(set(titulos))
    vencidas = 0
    for a in afirmacoes:
        try:
            p = datetime.fromisoformat(a["publicada_em"].replace("Z", "+00:00"))
            r = datetime.fromisoformat(a["relatada_em"].replace("Z", "+00:00"))
            if (r - p).total_seconds() > horas_vencimento * 3600:
                vencidas += 1
        except (KeyError, ValueError):
            pass
    enc = [h for h in hipoteses if h.get("resultado")]
    conf = [h for h in enc if h["resultado"]["valor"] == "CONFIRMADA"]
    rej = [h for h in enc if h["resultado"]["valor"] == "REJEITADA"]
    com_p = [h for h in enc if h.get("probabilidade") is not None and h["resultado"]["valor"] in ("CONFIRMADA", "REJEITADA")]
    brier = (sum((h["probabilidade"] - (1.0 if h["resultado"]["valor"] == "CONFIRMADA" else 0.0)) ** 2 for h in com_p) / len(com_p)) if com_p else None
    n = len(afirmacoes)
    q = {k: sum(1 for a in afirmacoes if a.get("qualidade_fonte", "desconhecida") == k) for k in ("primaria", "secundaria", "desconhecida")}
    return {"precisao_factual": (certas / len(checadas)) if checadas else "NAO_VERIFICADO", "afirmacoes_checadas": len(checadas), "afirmacoes_total": n,
            "ic95_precisao_wilson": _wilson(certas, len(checadas)) if checadas else "NAO_VERIFICADO", "qualidade_das_fontes": q,
            "noticias_duplicadas": dup, "informacoes_desatualizadas": vencidas, "hipoteses_confirmadas": len(conf), "hipoteses_rejeitadas": len(rej),
            "hipoteses_abertas": len(hipoteses) - len(enc), "brier": brier if brier is not None else "NAO_VERIFICADO (sem probabilidades em hipóteses encerradas)",
            "calibracao_amostra": len(com_p), "utilidade_incremental": "NAO_VERIFICADO (exige comparação com decisão sem a informação)",
            "aviso": "amostras pequenas: IC largo; não é prova de competência"}


def _wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - m), 4), round(min(1.0, c + m), 4)]


# ---- exercícios: gabarito fisicamente separado ----------------------------------------------------------------------------
def validar_exercicios(arquivo_publico: Path, arquivo_gabarito_privado: Path, repo_raiz: Path | None = None) -> dict:
    """O arquivo privado DEVE estar fora do repositório. Recalcula com Python os itens que trazem `calculo` (expressão aritmética segura),
    sinaliza ambiguidade e possível contaminação (evento famoso/data identificável), sem expor gabarito."""
    pub, priv = Path(arquivo_publico), Path(arquivo_gabarito_privado).resolve()
    if repo_raiz and Path(repo_raiz).resolve() in priv.parents:
        raise ErroImportacao("o gabarito está dentro do repositório: mova-o para fora (privado)")
    itens = json.loads(pub.read_text(encoding="utf-8"))["itens"]
    gab = json.loads(priv.read_text(encoding="utf-8"))
    relatorio = {"total": len(itens), "calculo_confere": 0, "calculo_diverge": [], "sem_gabarito": [], "ambiguos": [], "contaminados": []}
    eventos = ("terra", "luna", "ftx", "covid", "lehman", "mt. gox", "black thursday", "2008", "2020", "2022")
    for it in itens:
        iid = it["id"]
        enun = it.get("enunciado", "")
        if iid not in gab:
            relatorio["sem_gabarito"].append(iid)
        if enun.count("?") > 1 or len(enun) < 25 or not re.search(r"\d", enun) and it.get("tipo") == "calculo":
            relatorio["ambiguos"].append(iid)
        if any(e in enun.lower() for e in eventos) or re.search(r"\b20(1\d|2\d)-\d\d-\d\d\b", enun):
            relatorio["contaminados"].append(iid)
        if "calculo" in it and iid in gab:
            esperado = _avaliar_expr(it["calculo"])
            if math.isclose(float(gab[iid]), esperado, rel_tol=1e-6, abs_tol=1e-9):
                relatorio["calculo_confere"] += 1
            else:
                relatorio["calculo_diverge"].append(iid)
    return relatorio


def _avaliar_expr(expr: str) -> float:
    import ast
    import operator as op
    ops = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Pow: op.pow, ast.USub: op.neg}

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.operand))
        raise ErroImportacao("expressão não permitida (só aritmética)")
    return float(ev(ast.parse(expr, mode="eval")))


# ---- adaptadores para o esquema publicado pela Manu (dado externo; nada é executado) -----------------------------------------
def _urls(o, achou=None):
    achou = [] if achou is None else achou
    if isinstance(o, dict):
        for v in o.values():
            _urls(v, achou)
    elif isinstance(o, list):
        for v in o:
            _urls(v, achou)
    elif isinstance(o, str):
        achou.extend(re.findall(r"https?://[^\s)\]\"']+", o))
    return achou


def adaptar_relatorio_manu(bruto: dict) -> dict:
    """Relatório diário da Manu -> esquema do importador. A confiabilidade vira NAO_VERIFICADO: o que a fonte diz sobre si mesma é declaração."""
    d = {k: v for k, v in bruto.items()}
    d.update({"tipo": "relatorios", "autor": "manu", "data_utc": bruto.get("gerado_em_utc"), "titulo": f"Relatório diário {bruto.get('data_relatorio', '')}".strip(),
              "fontes": sorted(set(_urls(bruto))) or ["NAO_INFORMADA"], "confiabilidade": "NAO_VERIFICADO", "declarado_pela_fonte": bruto.get("classificacao_confiabilidade")})
    return d


def importar_hipoteses_manu(raiz: Path, bruto: dict) -> dict:
    """Cada hipótese aberta entra no livro imutável com SUAS condições; qualquer alteração futura das condições será recusada."""
    r = {"criadas": [], "duplicadas": [], "recusadas": []}
    for h in bruto.get("abertas", []) if isinstance(bruto, dict) else []:
        if not isinstance(h, dict):
            r["recusadas"].append({"id": None, "motivo": "item de hipótese não é objeto"})
            continue
        txt = json.dumps(h, ensure_ascii=False)
        if kc.achar_segredos(txt) or kc.achar_injecao(txt):
            r["recusadas"].append({"id": str(h.get("id"))[:40], "motivo": "segredo/e-mail/IP ou instrução indevida no texto externo: não gravado"})
            continue
        try:
            ev = [e.get("texto", "") if isinstance(e, dict) else str(e) for e in h.get("evidencias", [])]
            res = criar_hipotese(raiz, h["id"], "manu", h["data_criacao_utc"], [e for e in ev if e], h["prazo_avaliacao_utc"], h["condicao_objetiva_confirmacao"],
                                 h["condicao_objetiva_rejeicao"])
            (r["criadas"] if res["acao"] == "criada" else r["duplicadas"]).append(h["id"])
        except (kc.ErroRecusado, KeyError) as e:
            r["recusadas"].append({"id": h.get("id"), "motivo": str(e)[:160]})
    return r


def verificar_banco(raiz: Path) -> dict:
    """Confere o livro de hipóteses: o hash das condições é recalculado (edição manual do JSON é detectada) e resultados sem avaliador são apontados."""
    arq = Path(raiz) / "banco" / "hipoteses.json"
    erros = []
    if arq.exists():
        for h in kc._ler(arq, {"versao": 0, "registros": []})["registros"]:
            esperado = kc._sha(kc._canon([h["criada_em"], h["prazo"], h["condicao_confirmacao"], h["condicao_rejeicao"], h.get("probabilidade")]))
            if esperado != h.get("hash_condicoes"):
                erros.append(f"{h['id']}: condições alteradas depois da criação")
            if h.get("resultado") and h["resultado"].get("avaliador") in (None, h.get("autor")):
                erros.append(f"{h['id']}: resultado sem avaliador independente")
    return {"ok": not erros, "erros": erros}
