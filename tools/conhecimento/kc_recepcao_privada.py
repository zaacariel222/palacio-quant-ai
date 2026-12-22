"""Recebimento PRIVADO dos exercícios financeiros (até 120) e dos eventos históricos (até 50) da Manu.

* O gabarito fica FORA do repositório (recusa caminho dentro de qualquer worktree/repositório Git ou rastreado); nunca é copiado nem citado.
* Valida sem custo: aritmética recalculada em Python (AST seguro), ambiguidade, duplicidade (exata e quase), cobertura por dimensão, separação enunciado/gabarito,
  vazamento temporal (datas posteriores à data de referência no próprio enunciado/contexto; fonte publicada depois do evento) e itens especiais (ex.: EX-018) para revisão humana.
* Itens ainda não vistos pelos agentes ficam PRESERVADOS: o relatório lista só ids, contagens e hashes; nenhum enunciado de item reservado sai daqui.
* O recibo público (knowledge/claude/recibos/recepcao-privada-*.json) não contém gabarito; o resultado não aprova nada, apenas diz o que está apto para um uso futuro.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402
import kc_importador as IM  # noqa: E402

DATA = re.compile(r"\b((?:19|20)\d\d)-(\d\d)-(\d\d)\b")
ESPERADO_EXERCICIOS, ESPERADO_EVENTOS = 120, 50
PADRAO_ESPECIAIS = ("EX-018",)


class ErroRecepcao(kc.ErroRecusado):
    pass


def _fora_do_repo(caminho: Path, repo: Path) -> None:
    c = caminho.resolve()
    if repo.resolve() == c or repo.resolve() in c.parents:
        raise ErroRecepcao("o gabarito está dentro do repositório: mova-o para fora (privado)")
    pai = c.parent
    while True:                                                # qualquer ancestral que seja um repositório Git também é recusado
        if (pai / ".git").exists():
            raise ErroRecepcao(f"o gabarito está dentro de um repositório Git ({pai.name}): mova-o para fora")
        if pai.parent == pai:
            break
        pai = pai.parent


def _norm(s: str) -> str:
    return " ".join(re.findall(r"\w+", s.lower()))


def _jac(a: str, b: str) -> float:
    x, y = set(_norm(a).split()), set(_norm(b).split())
    return len(x & y) / len(x | y) if x | y else 0.0


def _datas(s: str):
    out = []
    for a, m, d in DATA.findall(s or ""):
        try:
            out.append(datetime(int(a), int(m), int(d), tzinfo=timezone.utc))
        except ValueError:
            continue
    return out


def conferir_hashes(pasta: Path, manifesto: dict, repo: Path) -> dict:
    """Confere o SHA256 de cada pacote privado contra o manifesto {nome: sha256} entregue (fora do repo). Só nomes e veredito saem."""
    pasta = Path(pasta)
    _fora_do_repo(pasta / "x", Path(repo))
    r = {"conferem": [], "divergem": [], "ausentes": [], "sem_manifesto": []}
    for nome, esperado in sorted(manifesto.items()):
        f = pasta / nome
        if not f.is_file():
            r["ausentes"].append(nome)
        elif kc._sha(f.read_bytes()) == str(esperado).lower():
            r["conferem"].append(nome)
        else:
            r["divergem"].append(nome)
    r["sem_manifesto"] = sorted(x.name for x in pasta.iterdir() if x.is_file() and x.name not in manifesto)
    r["integro"] = not (r["divergem"] or r["ausentes"])
    return r


def validar_exercicios(publico: Path, gabarito: Path, repo: Path, minimo_por_dimensao: int = 3) -> dict:
    _fora_do_repo(Path(gabarito), Path(repo))
    pub = json.loads(Path(publico).read_text(encoding="utf-8"))
    itens = pub.get("itens") if isinstance(pub, dict) else None
    if not isinstance(itens, list) or not all(isinstance(i, dict) and isinstance(i.get("id"), str) for i in itens):
        raise ErroRecepcao("arquivo público sem lista `itens` de objetos com `id`")
    gab = json.loads(Path(gabarito).read_text(encoding="utf-8"))
    if not isinstance(gab, dict):
        raise ErroRecepcao("gabarito deve ser um objeto {id: resposta}")
    r = {"total": len(itens), "esperado": ESPERADO_EXERCICIOS, "contagem_confere": len(itens) == ESPERADO_EXERCICIOS, "ids_duplicados": [], "duplicados_exatos": [], "quase_duplicados": [],
         "sem_gabarito": [], "gabarito_sem_item": [], "calculo_confere": 0, "calculo_diverge": [], "calculo_invalido": [], "ambiguos": [], "vazamento_gabarito_no_enunciado": [],
         "vazamento_temporal": [], "especiais_para_revisao_humana": [], "cobertura_por_dimensao": {}, "dimensoes_abaixo_do_minimo": [], "campos_de_resposta_no_publico": []}
    vistos, norm = {}, {}
    for it in itens:
        iid = it["id"]
        if iid in vistos:
            r["ids_duplicados"].append(iid)
        vistos[iid] = it
        enun = str(it.get("enunciado", ""))
        if any(k in it for k in ("gabarito", "resposta", "esperado", "solucao", "resposta_correta")):
            r["campos_de_resposta_no_publico"].append(iid)
        n = _norm(enun)
        if n in norm:
            r["duplicados_exatos"].append([norm[n], iid])
        norm.setdefault(n, iid)
        if iid not in gab:
            r["sem_gabarito"].append(iid)
        elif len(str(gab[iid]).strip()) >= 3 and re.search(r"(?<![\w.,])" + re.escape(str(gab[iid]).strip().lower()) + r"(?![\w])", enun.lower()):
            r["vazamento_gabarito_no_enunciado"].append(iid)
        if enun.count("?") > 1 or len(enun) < 25 or (it.get("tipo") == "calculo" and not re.search(r"\d", enun)) or re.search(r"\b(aproximadamente|cerca de|talvez|depende)\b", enun.lower()):
            r["ambiguos"].append(iid)
        ref = _datas(str(it.get("data_referencia", "")))
        if ref and any(d > ref[0] for d in _datas(enun + " " + str(it.get("contexto", "")))):
            r["vazamento_temporal"].append(iid)
        if "calculo" in it and iid in gab:
            try:
                esp = IM._avaliar_expr(str(it["calculo"]))
                ok = abs(float(gab[iid]) - esp) <= max(1e-9, 1e-6 * abs(esp))
                (r.__setitem__("calculo_confere", r["calculo_confere"] + 1) if ok else r["calculo_diverge"].append(iid))
            except (IM.ErroImportacao, ValueError, TypeError, ZeroDivisionError, SyntaxError):
                r["calculo_invalido"].append(iid)
        if any(iid.upper().startswith(p) or iid.upper() == p for p in PADRAO_ESPECIAIS):
            r["especiais_para_revisao_humana"].append(iid)
        r["cobertura_por_dimensao"][str(it.get("dimensao", "SEM_DIMENSAO"))] = r["cobertura_por_dimensao"].get(str(it.get("dimensao", "SEM_DIMENSAO")), 0) + 1
    ids = list(vistos)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            if _norm(str(vistos[ids[i]].get("enunciado", ""))) != _norm(str(vistos[ids[j]].get("enunciado", ""))) and _jac(str(vistos[ids[i]].get("enunciado", "")), str(vistos[ids[j]].get("enunciado", ""))) >= 0.85:
                r["quase_duplicados"].append([ids[i], ids[j]])
    r["gabarito_sem_item"] = sorted(set(gab) - set(vistos))
    r.update(_qualidade(vistos, gab))
    r["dimensoes_abaixo_do_minimo"] = sorted(d for d, n in r["cobertura_por_dimensao"].items() if n < minimo_por_dimensao)
    return r


PISTAS = ("obviamente", "claramente", "evidentemente", "sempre", "nunca", "todos os", "nenhum dos", "e óbvio", "é óbvio", "certamente", "sem dúvida")


def _qualidade(itens: dict, gab: dict) -> dict:
    """Concentração de respostas, pistas lexicais e vazamento por estrutura. Só contagens/ids; nunca devolve texto de item ou resposta."""
    import math as _m
    out = {"concentracao_respostas": {}, "concentracao_suspeita": False, "pistas_lexicais": [], "enunciados_com_resposta_dentro_de_alternativas": [], "viés_de_tamanho_da_alternativa_correta": None}
    cont: dict[str, int] = {}
    for iid in itens:
        if iid in gab:
            k = str(gab[iid].get("polaridade") if isinstance(gab[iid], dict) else gab[iid]).strip().lower()
            cont[k] = cont.get(k, 0) + 1
    n = sum(cont.values())
    if n:
        top = max(cont.values()) / n
        out["concentracao_respostas"] = {"n": n, "classes": len(cont), "maior_fracao": round(top, 4)}
        if len(cont) <= 4 and n >= 20:                              # classes categóricas: teste qui-quadrado vs uniforme
            esp = n / len(cont)
            chi = sum((v - esp) ** 2 / esp for v in cont.values())
            out["concentracao_respostas"]["qui2"] = round(chi, 3)
            out["concentracao_suspeita"] = top > 0.6 or chi > {1: 3.84, 2: 5.99, 3: 7.81}.get(len(cont) - 1, 7.81) * 1.0
    for iid, it in itens.items():
        e = str(it.get("enunciado", "")).lower()
        if any(p in e for p in PISTAS):
            out["pistas_lexicais"].append(iid)
        alts = it.get("alternativas")
        if isinstance(alts, list) and iid in gab and isinstance(gab[iid], (str, int)) and str(gab[iid]) in [str(a) for a in alts]:
            comp = [len(str(a)) for a in alts]
            if comp and len(str(gab[iid])) == max(comp) and comp.count(max(comp)) == 1:
                out.setdefault("_mais_longa", []).append(iid)
    ml = out.pop("_mais_longa", [])
    com_alt = sum(1 for it in itens.values() if isinstance(it.get("alternativas"), list))
    if com_alt:
        out["viés_de_tamanho_da_alternativa_correta"] = {"itens_com_alternativas": com_alt, "correta_e_a_mais_longa": len(ml), "fracao": round(len(ml) / com_alt, 3)}
    return out


def validar_eventos(arquivo: Path, hoje: datetime | None = None) -> dict:
    d = json.loads(Path(arquivo).read_text(encoding="utf-8"))
    ev = d.get("eventos") if isinstance(d, dict) else d
    if not isinstance(ev, list) or not all(isinstance(e, dict) for e in ev):
        raise ErroRecepcao("arquivo de eventos sem lista de objetos")
    hoje = hoje or datetime.now(timezone.utc)
    r = {"total": len(ev), "esperado": ESPERADO_EVENTOS, "contagem_confere": len(ev) == ESPERADO_EVENTOS, "ids_duplicados": [], "sem_fonte": [], "fonte_sem_url": [], "data_invalida": [],
         "data_no_futuro": [], "fonte_publicada_depois_do_evento_usada_como_contexto": [], "texto_de_contexto_com_data_posterior": [], "sem_desfecho_separado": [], "duplicados": []}
    ids, titulos = set(), {}
    for e in ev:
        eid = str(e.get("id", "?"))
        if eid in ids:
            r["ids_duplicados"].append(eid)
        ids.add(eid)
        t = _datas(str(e.get("data_evento", "")))
        if not t:
            r["data_invalida"].append(eid)
            continue
        if t[0] > hoje:
            r["data_no_futuro"].append(eid)
        fonte = e.get("fonte") or e.get("fontes")
        urls = IM._urls(fonte) if fonte else []
        if not fonte:
            r["sem_fonte"].append(eid)
        elif not urls:
            r["fonte_sem_url"].append(eid)
        if any(d > t[0] for d in _datas(str(e.get("contexto", "")) + " " + str(e.get("descricao", "")))) and not e.get("desfecho"):
            r["texto_de_contexto_com_data_posterior"].append(eid)
        pub = _datas(str(e.get("fonte_publicada_em", "")))
        if pub and pub[0] > t[0] and e.get("contexto"):
            r["fonte_publicada_depois_do_evento_usada_como_contexto"].append(eid)
        if not e.get("desfecho") and not e.get("resultado"):
            r["sem_desfecho_separado"].append(eid)
        k = _norm(str(e.get("titulo", e.get("descricao", ""))))
        if k in titulos:
            r["duplicados"].append([titulos[k], eid])
        titulos.setdefault(k, eid)
    return r


def apto(rel: dict) -> dict:
    graves = {k: v for k, v in rel.items() if isinstance(v, list) and v and k in ("ids_duplicados", "duplicados_exatos", "sem_gabarito", "campos_de_resposta_no_publico", "calculo_diverge", "calculo_invalido",
                                                                               "vazamento_gabarito_no_enunciado", "vazamento_temporal", "data_invalida", "data_no_futuro", "sem_fonte", "fonte_publicada_depois_do_evento_usada_como_contexto")}
    return {"apto_para_uso_futuro": not graves and rel.get("contagem_confere", False), "impedimentos": {k: len(v) for k, v in graves.items()}, "contagem_confere": rel.get("contagem_confere")}


def recibo(raiz: Path, exercicios: dict | None, eventos: dict | None, hash_publico: str, quando: str | None = None) -> Path:
    """Recibo PÚBLICO: só contagens, hashes e ids com problema (nunca enunciado reservado nem gabarito)."""
    corpo = {"tipo": "recibo_recepcao_privada", "autor": "claude", "gerado_em_utc": quando or kc.agora_utc(), "hash_arquivos_publicos": hash_publico,
             "exercicios": ({**{k: (len(v) if isinstance(v, list) else v) for k, v in exercicios.items() if k != "cobertura_por_dimensao"}, "cobertura_por_dimensao": exercicios["cobertura_por_dimensao"], **apto(exercicios)} if exercicios else None),
             "eventos": ({**{k: (len(v) if isinstance(v, list) else v) for k, v in eventos.items()}, **apto(eventos)} if eventos else None),
             "preservacao": "nenhum item foi enviado a agente, modelo ou API; gabarito permanece fora do repositório; ids com problema acima são só contagens",
             "autoridade": "nenhuma (validação estrutural, sem custo)"}
    dest = Path(raiz) / "claude" / "recibos" / f"recepcao-privada-{hash_publico[:12]}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    kc._gravar_atomico(dest, kc.sanear(corpo))
    return dest


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--exercicios")
    ap.add_argument("--gabarito")
    ap.add_argument("--eventos")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--raiz", default="knowledge")
    a = ap.parse_args(argv)
    ex = ev = None
    h = ""
    if a.exercicios:
        ex = validar_exercicios(Path(a.exercicios), Path(a.gabarito), Path(a.repo))
        h += kc._sha(Path(a.exercicios).read_bytes())
    if a.eventos:
        ev = validar_eventos(Path(a.eventos))
        h += kc._sha(Path(a.eventos).read_bytes())
    p = recibo(Path(a.raiz), ex, ev, kc._sha(h))
    print(p, json.dumps({"exercicios": apto(ex) if ex else None, "eventos": apto(ev) if ev else None}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
