"""Recibo de leitura dos documentos publicados por outra inteligência (hoje: Manu) em um commit EXATO.

Lê os blobs do commit (sem checkout), valida estrutura, consistência, horários, fontes e critérios das hipóteses, e grava
knowledge/<autor>/recibos/leitura-<de>-<sha completo>.json + registro de leitura comprovado (kc.registrar_leitura: hash conferido contra o commit).
O recibo NÃO aprova nada: previsões continuam hipóteses, afirmações externas continuam `externo_nao_validado`.
Uso: python tools/conhecimento/recibo_leitura.py --de manu --ref origin/manu/knowledge [--sha <sha completo>]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402

URL = re.compile(r"https?://[^\s)\]\"']+")


def _t(s):
    if not isinstance(s, str):
        return None
    try:
        return datetime.strptime(s.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc)
    except ValueError:
        try:
            return datetime.fromisoformat(s).astimezone(timezone.utc)
        except ValueError:
            return None


def _brt_ok(utc, brt):
    a, b = _t(utc), _t(brt)
    return None if a is None or b is None else a == b


def validar_hipotese(h: dict, agora: datetime) -> list[str]:
    p = []
    for c in ("id", "data_criacao_utc", "evidencias", "prazo_avaliacao_utc", "condicao_objetiva_confirmacao", "condicao_objetiva_rejeicao"):
        if not h.get(c):
            p.append(f"campo obrigatório ausente: {c}")
    cr, pz = _t(h.get("data_criacao_utc")), _t(h.get("prazo_avaliacao_utc"))
    if cr is None or pz is None:
        p.append("data de criação ou prazo ilegível")
    else:
        if pz <= cr:
            p.append("prazo não é posterior à criação")
        if cr > agora + timedelta(minutes=5):
            p.append("criação no futuro")
        if h.get("prazo_avaliacao_brt") and _brt_ok(h.get("prazo_avaliacao_utc"), h.get("prazo_avaliacao_brt")) is False:
            p.append("prazo UTC e BRT divergem")
    conf, rej = str(h.get("condicao_objetiva_confirmacao", "")), str(h.get("condicao_objetiva_rejeicao", ""))
    if conf and conf == rej:
        p.append("condições de confirmação e rejeição idênticas")
    if not (h.get("casos_nao_cobertos")):
        p.append("não define o que acontece se nenhuma condição ocorrer (INCONCLUSIVA/NÃO VERIFICÁVEL)")
    if not URL.search(str(h.get("fonte_de_verificacao", ""))):
        p.append("fonte de verificação sem URL")
    rf = h.get("resultado_final")
    if rf not in (None, "", {}) and str(rf).strip().upper() not in ("EM ABERTO", "ABERTA", "PENDENTE"):
        p.append("já traz resultado_final: verificar se foi decidido depois do prazo")
    if not any(ch.isdigit() for ch in conf) or not any(ch.isdigit() for ch in rej):
        p.append("condição sem limiar numérico (menos objetiva)")
    if re.search(r"série pública e gratuita|fonte pública e gratuita", conf, re.I) and "http" not in conf:
        p.append("condição depende de fonte não identificada de forma única (ambígua)")
    return p


def ler(repo: Path, sha: str, caminho: str) -> tuple[bytes, dict]:
    b = kc._conteudo_em(repo, sha, caminho)
    info = {"caminho": caminho, "sha256": kc._sha(b), "bytes": len(b)}
    try:
        b.decode("utf-8")
        info["utf8_valido"] = True
    except UnicodeDecodeError as e:
        info["utf8_valido"] = False
        info["utf8_erro"] = f"byte inválido na posição {e.start}"
    return b, info


def gerar(raiz: Path, repo: Path, de: str, ref: str, sha: str | None = None, quem: str = "claude", agora: str | None = None) -> dict:
    repo = Path(repo)
    cabeca = kc._git(repo, "rev-parse", "--verify", ref + "^{commit}").strip()
    sha = sha or cabeca
    if len(sha) != 40:
        raise kc.ErroRecusado("o recibo exige o SHA completo (40 caracteres)")
    kc._git(repo, "cat-file", "-e", sha + "^{commit}")
    try:
        kc._git(repo, "merge-base", "--is-ancestor", sha, ref)
    except kc.ErroConhecimento:
        raise kc.ErroRecusado(f"o commit {sha[:12]} não pertence à ref {ref}")
    arquivos = [a for a in kc._git(repo, "ls-tree", "-r", "--name-only", sha, f"knowledge/{de}/").splitlines() if a.endswith((".json", ".md"))]
    if not arquivos:
        raise kc.ErroRecusado(f"nenhum documento de {de} no commit {sha}")
    agora_dt = datetime.now(timezone.utc) if agora is None else _t(agora)
    lidos, infos, divergencias, validacoes = {}, [], [], []
    dados = {}
    for a in sorted(arquivos):
        b, i = ler(repo, sha, a)
        lidos[a] = i["sha256"]
        infos.append(i)
        if not i["utf8_valido"]:
            divergencias.append({"documento": a, "tipo": "codificacao", "detalhe": i["utf8_erro"] + ": texto com caracteres corrompidos; a Manu precisa regravar em UTF-8"})
        if a.endswith(".json"):
            try:
                dados[a] = json.loads(b.decode("utf-8", errors="replace"))
                if not isinstance(dados[a], dict):
                    divergencias.append({"documento": a, "tipo": "json_nao_objeto", "detalhe": "a raiz não é um objeto"})
                    del dados[a]
            except ValueError as e:
                divergencias.append({"documento": a, "tipo": "json_invalido", "detalhe": str(e)[:100]})
    commit_dt = _t(kc._git(repo, "log", "-1", "--format=%cI", sha).strip())
    # --- ESTADO_ATUAL
    est = dados.get(f"knowledge/{de}/ESTADO_ATUAL.json")
    if est:
        if _brt_ok(est.get("ultima_sincronizacao_utc"), est.get("ultima_sincronizacao_brt")) is False:
            divergencias.append({"documento": "ESTADO_ATUAL.json", "tipo": "horario", "detalhe": "UTC e BRT divergem"})
        for nome, info in (est.get("commits_efetivamente_estudados") or {}).items():
            s = (info or {}).get("sha", "")
            try:
                kc._git(repo, "cat-file", "-e", s + "^{commit}")
            except kc.ErroConhecimento:
                divergencias.append({"documento": "ESTADO_ATUAL.json", "tipo": "sha_inexistente", "detalhe": f"{nome}: {s[:12]}"})
        for b in est.get("branches_prioritarias_monitoradas", []):
            try:
                kc._git(repo, "rev-parse", "--verify", f"origin/{b}^{{commit}}")
            except kc.ErroConhecimento:
                divergencias.append({"documento": "ESTADO_ATUAL.json", "tipo": "branch_inexistente", "detalhe": b})
        pol = est.get("politica_seguranca") or {}
        validacoes.append({"item": "política de segurança declarada restritiva", "ok": (pol.get("altera_main_ou_producao") is False and pol.get("publica_gabaritos") is False) if pol else None,
                           **({} if pol else {"nota": "não declarada neste participante (NAO_VERIFICADO)"})})
    # --- relatório
    for a, d in dados.items():
        if "/relatorios/" in a:
            g, ex = _t(d.get("gerado_em_utc")), _t((d.get("auditoria") or {}).get("executada_em_utc"))
            if _brt_ok(d.get("gerado_em_utc"), d.get("gerado_em_brt")) is False:
                divergencias.append({"documento": a, "tipo": "horario", "detalhe": "gerado_em UTC e BRT divergem"})
            if g and ex and ex < g:
                divergencias.append({"documento": a, "tipo": "horario", "detalhe": "auditoria anterior à geração"})
            if g and commit_dt and g > commit_dt + timedelta(minutes=1):
                divergencias.append({"documento": a, "tipo": "horario", "detalhe": "gerado depois do commit que o contém"})
            urls = sorted(set(URL.findall(json.dumps(d, ensure_ascii=False))))
            conf = [c for c in (d.get("informacoes_confirmadas") or []) if isinstance(c, dict)]
            sem_fonte = [str(c.get("informacao", ""))[:50] for c in conf if isinstance(c, dict) and not (URL.search(json.dumps(c, ensure_ascii=False)) or c.get("fonte") or c.get("fontes"))]
            validacoes.append({"item": "informações confirmadas citam fonte", "ok": not sem_fonte, "sem_fonte": sem_fonte[:5], "confirmadas": len(conf)})
            validacoes.append({"item": "o que não foi verificado está separado do confirmado", "ok": bool(d.get("informacoes_nao_verificadas")), "nao_verificadas": len(d.get("informacoes_nao_verificadas") or [])})
            validacoes.append({"item": "urls distintas no relatório", "ok": bool(urls), "quantidade": len(urls)})
            d["_ancoras_externas"] = "valores de mercado são DECLARAÇÕES; Claude não tem como reconferi-los sem acesso às fontes: NAO_VERIFICADO"
    # --- hipóteses
    hip = dados.get(f"knowledge/{de}/hipoteses/hipoteses.json")
    por_hip = {}
    if hip:
        ids = [h.get("id") for h in hip.get("abertas", [])]
        if len(ids) != len(set(ids)):
            divergencias.append({"documento": "hipoteses.json", "tipo": "id_duplicado", "detalhe": "ids repetidos"})
        for h in hip.get("abertas", []):
            pr = validar_hipotese(h, agora_dt)
            por_hip[h.get("id")] = pr
            if pr:
                divergencias.append({"documento": "hipoteses.json", "tipo": "criterio_hipotese", "detalhe": f"{h.get('id')}: " + "; ".join(pr)})
        if hip.get("encerradas"):
            validacoes.append({"item": "hipóteses encerradas exigem evidência e data", "ok": all(x.get("resultado_final") for x in hip["encerradas"])})
    if de == "grok":
        import grok_verifica as GV
        dv, vl = GV.verificar(repo, sha, dados, de)
        divergencias += dv
        validacoes += vl
        rel = f"knowledge/{de}/auditorias/RELATORIO_COMPLEMENTAR_2026-12-22.md"
        if rel in lidos:
            try:
                alvo = next(s for s in json.loads(kc._conteudo_em(repo, sha, f"knowledge/{de}/leitura.json").decode("utf-8")).get("commits_estudados", {}).get("claude/m9-evolucao-cognitiva", []) if len(s) == 40)
                c = GV.conferir_conselho(repo, alvo, kc._conteudo_em(repo, sha, rel).decode("utf-8", "replace"))
                validacoes.append({"item": "números do conselho citados pelo Grok conferem com RESULTADO_CONSELHO.json", "ok": c["todos_conferem"], "detalhe": c["conferem_com_a_fonte"]})
            except (StopIteration, kc.ErroConhecimento, ValueError, KeyError) as e:
                validacoes.append({"item": "conferência do conselho", "ok": None, "nota": f"NAO_VERIFICADO: {str(e)[:80]}"})
    inv = dados.get(f"knowledge/{de}/pesquisas/INVENTARIO_PESQUISAS.json")
    if inv:
        for p in inv.get("pesquisas", []):
            if p.get("participante") in ("Claude", "Grok") and p.get("status", "").startswith("CONCLUIDA"):
                validacoes.append({"item": f"pesquisa {p.get('id')} (de outro participante) citada pela {de}", "ok": None, "nota": "NAO_VERIFICADO: o inventário de outro participante é declaração; só vale o que o autor publicar"})
    estrutura_ok = not any(d["tipo"] in ("json_invalido",) for d in divergencias)
    resultado = "ESTRUTURA_VALIDA_COM_DIVERGENCIAS" if divergencias and estrutura_ok else ("ESTRUTURA_VALIDA" if estrutura_ok else "INVALIDO")
    hora = agora or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # leitura comprovada (commit + documentos + hash) — só depois de ter lido os blobs de verdade
    kc.registrar_leitura(raiz, repo, quem, sha, lidos)
    recibo = {"tipo": "recibo_de_leitura", "autor": quem, "leitura_de": de, "sha_completo_estudado": sha, "ref_de_origem": ref, "cabeca_da_ref_na_hora": cabeca,
              "commit_estudado_e_a_cabeca": sha == cabeca, "documentos_efetivamente_lidos": infos, "horario_utc": hora, "divergencias": divergencias, "validacoes": validacoes,
              "hipoteses_verificadas_por_criterio": {k: ("OK" if not v else v) for k, v in por_hip.items()}, "resultado_da_validacao": resultado,
              "o_que_este_recibo_nao_afirma": ["que previsões ou hipóteses são fatos", "que valores de mercado do relatório foram reconferidos (sem acesso às fontes: NAO_VERIFICADO)",
                                                "que a Manu leu qualquer coisa nossa (só ela pode provar, com o próprio recibo)", "aprovação operacional de qualquer informação"],
              "estado_das_informacoes": "externo_nao_validado (recebida); nenhuma hipótese foi tratada como confirmada", "autoridade": "nenhuma",
              "como_a_outra_encontra": f"knowledge/{quem}/recibos/ e knowledge/{quem}/respostas/ nas branches {quem}/*; procure `sha_completo_estudado` = {sha}"}
    recibo = kc.sanear(recibo)
    dest = Path(raiz) / quem / "recibos" / f"leitura-{de}-{sha}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    kc._gravar_atomico(dest, recibo)
    return recibo


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--de", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--sha")
    ap.add_argument("--raiz", default="knowledge")
    ap.add_argument("--repo", default=".")
    a = ap.parse_args(argv)
    r = gerar(Path(a.raiz), Path(a.repo), a.de, a.ref, a.sha)
    print(json.dumps({k: r[k] for k in ("sha_completo_estudado", "horario_utc", "resultado_da_validacao")}, ensure_ascii=False))
    print(len(r["divergencias"]), "divergência(s)")
    for d in r["divergencias"]:
        print(" -", d["documento"], d["tipo"], d["detalhe"][:200])
    return 0


if __name__ == "__main__":
    sys.exit(main())
