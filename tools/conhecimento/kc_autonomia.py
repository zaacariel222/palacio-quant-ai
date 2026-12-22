"""Telemetria de autonomia real da comunicação entre inteligências: eventos REAIS separados de SIMULADOS, só acrescenta, nunca inventa.

Campos por evento: participante, branch, sha, publicação, detecção, leitura, recibo, confirmação (UTC), latências, falhas, duplicidade, intervenção humana.
Etapas não cronometradas ficam "NAO_CRONOMETRADO" (nunca estimadas). O veredito NUNCA declara autonomia de 24 h com base em poucos eventos, em janela curta
ou com intervenção humana. O lado do Claude funciona SOB DEMANDA (não há processo residente): toda leitura dele conta como intervenção humana.
"""
from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402

NC = "NAO_CRONOMETRADO"
ETAPAS = ("publicacao_utc", "deteccao_utc", "leitura_utc", "recibo_utc", "confirmacao_utc")


def _t(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def _arq(raiz: Path) -> Path:
    return Path(raiz) / "claude" / "autonomia" / "EVENTOS.json"


def carregar(raiz: Path) -> dict:
    return kc._ler(_arq(raiz), {"versao": 0, "registros": []})


def registrar_evento(raiz: Path, origem: str, sha: str, tipo: str = "real", **etapas) -> dict:
    """Cria o evento (origem, sha, tipo) ou ACRESCENTA etapas ainda vazias; uma etapa já gravada nunca é sobrescrita (duplicidade fica registrada)."""
    if origem not in kc.INTELIGENCIAS or tipo not in ("real", "simulado") or len(sha) != 40:
        raise kc.ErroRecusado("origem, tipo ou SHA inválido")
    for k in etapas:
        if k not in ETAPAS + ("falha", "intervencao_humana", "nota"):
            raise kc.ErroRecusado(f"campo desconhecido: {k}")
    arq = _arq(raiz)
    arq.parent.mkdir(parents=True, exist_ok=True)
    with kc.trava(arq):
        d = kc._ler(arq, {"versao": 0, "registros": []})
        ev = next((e for e in d["registros"] if e["origem"] == origem and e["sha"] == sha and e["tipo"] == tipo), None)
        if ev is None:
            ev = {"origem": origem, "sha": sha, "tipo": tipo, **{e: NC for e in ETAPAS}, "falhas": [], "duplicidades": 0, "intervencao_humana": None, "notas": []}
            d["registros"].append(ev)
        for k, v in etapas.items():
            if k in ETAPAS:
                if ev[k] == NC:
                    ev[k] = v
                elif ev[k] != v:
                    ev["duplicidades"] += 1                          # tentativa de regravar a mesma etapa com outro valor
            elif k == "falha":
                ev["falhas"].append(str(v)[:160])
            elif k == "intervencao_humana":
                ev["intervencao_humana"] = bool(v) if ev["intervencao_humana"] is None else (ev["intervencao_humana"] or bool(v))
            else:
                ev["notas"].append(str(v)[:160])
        d["versao"] += 1
        kc._gravar_atomico(arq, kc.sanear(d))
    return ev


def _seg(a, b):
    ta, tb = _t(a), _t(b)
    return None if ta is None or tb is None else int((tb - ta).total_seconds())


def resumo(raiz: Path, agora: str | None = None) -> dict:
    d = carregar(raiz)
    out = {"gerado_em_utc": agora or kc.agora_utc(), "real": {}, "simulado": {}, "regra": "reais e simulados nunca são somados"}
    for tipo in ("real", "simulado"):
        evs = [e for e in d["registros"] if e["tipo"] == tipo]
        lat_det = [x for x in (_seg(e["publicacao_utc"], e["deteccao_utc"]) for e in evs) if x is not None and x >= 0]
        lat_conf = [x for x in (_seg(e["recibo_utc"], e["confirmacao_utc"]) for e in evs) if x is not None and x >= 0]
        lat_total = [x for x in (_seg(e["publicacao_utc"], e["confirmacao_utc"]) for e in evs) if x is not None and x >= 0]

        def est(v):
            return None if not v else {"n": len(v), "media_s": round(statistics.mean(v)), "mediana_s": round(statistics.median(v)), "max_s": max(v)}
        ts = [x for x in (_t(e["publicacao_utc"]) for e in evs) if x]
        out[tipo] = {"eventos": len(evs), "latencia_publicacao_ate_deteccao": est(lat_det), "latencia_recibo_ate_confirmacao": est(lat_conf), "latencia_publicacao_ate_confirmacao": est(lat_total),
                     "sem_confirmacao": sum(1 for e in evs if e["confirmacao_utc"] == NC), "falhas": sum(len(e["falhas"]) for e in evs), "duplicidades": sum(e["duplicidades"] for e in evs),
                     "intervencoes_humanas": sum(1 for e in evs if e["intervencao_humana"]), "intervencao_nao_informada": sum(1 for e in evs if e["intervencao_humana"] is None),
                     "janela_horas": round((max(ts) - min(ts)).total_seconds() / 3600, 1) if len(ts) > 1 else 0.0}
    return out


def veredito(res: dict, minimo_eventos: int = 20, horas: float = 24.0) -> dict:
    r = res["real"]
    motivos = []
    if r["janela_horas"] < horas:
        motivos.append(f"janela observada de {r['janela_horas']} h < {horas} h")
    if r["eventos"] < minimo_eventos:
        motivos.append(f"{r['eventos']} evento(s) real(is) < {minimo_eventos}")
    if r["intervencoes_humanas"] or r["intervencao_nao_informada"]:
        motivos.append(f"{r['intervencoes_humanas']} intervenção(ões) humana(s) e {r['intervencao_nao_informada']} não informada(s)")
    if r["sem_confirmacao"]:
        motivos.append(f"{r['sem_confirmacao']} evento(s) sem confirmação da outra parte")
    if r["falhas"] or r["duplicidades"]:
        motivos.append(f"{r['falhas']} falha(s) e {r['duplicidades']} duplicidade(s) registradas")
    return {"autonomia_24h": "NAO_DECLARADA" if motivos else "OBSERVADA_NO_PERIODO", "motivos": motivos,
            "nota": "Autonomia exige operação sem intervenção humana por uma janela contínua; uma comunicação bem-sucedida não a comprova."}


def semear_do_git(raiz: Path, repo: Path, recibos_dir: Path, ref_outra: dict[str, str]) -> int:
    """Eventos REAIS a partir dos recibos do Claude já publicados: publicação = hora do commit lido (Git); leitura/recibo = `horario_utc` do recibo (o recibo
    é gerado logo após a leitura); detecção NÃO é cronometrada (o Claude só detecta sob demanda) e a confirmação vem do `registrado_em` do registro da outra parte."""
    n = 0
    for f in sorted(Path(recibos_dir).glob("leitura-*-*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        de, sha = r["leitura_de"], r["sha_completo_estudado"]
        try:
            pub = kc._git(Path(repo), "log", "-1", "--format=%cI", sha).strip()
            pub = _t(pub).strftime("%Y-%m-%dT%H:%M:%SZ")
        except kc.ErroConhecimento:
            continue
        conf = NC
        ref = ref_outra.get(de)
        if ref:
            try:
                lj = json.loads(kc._conteudo_em(Path(repo), ref, f"knowledge/{de}/leitura.json").decode("utf-8"))
                caminho = f"knowledge/claude/recibos/{f.name}"
                conf = ((lj.get("meta") or {}).get("documentos_examinados") or {}).get(caminho, {}).get("registrado_em", NC)
            except (kc.ErroConhecimento, ValueError):
                pass
        registrar_evento(raiz, de, sha, "real", publicacao_utc=pub, leitura_utc=r["horario_utc"], recibo_utc=r["horario_utc"],
                         **({"confirmacao_utc": conf} if conf != NC else {}), intervencao_humana=True, nota="leitura feita sob demanda numa sessão do Claude (sem processo residente)")
        n += 1
    return n


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", default="knowledge")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--semear", action="store_true")
    a = ap.parse_args(argv)
    if a.semear:
        print("eventos semeados:", semear_do_git(Path(a.raiz), Path(a.repo), Path(a.raiz) / "claude" / "recibos", {"manu": "origin/manu/knowledge", "grok": "origin/grok/knowledge"}))
    res = resumo(Path(a.raiz))
    v = veredito(res)
    kc._gravar_atomico(Path(a.raiz) / "claude" / "autonomia" / "RESUMO.json", {"resumo": res, "veredito": v})
    print(json.dumps({"real": res["real"], "veredito": v["autonomia_24h"], "motivos": v["motivos"]}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
