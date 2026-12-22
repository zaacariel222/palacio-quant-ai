"""Divergências entre inteligências sobre uma hipótese: o parecer externo é uma OBJEÇÃO registrada, nunca um encerramento.

* A hipótese original mantém autor, prazo e critérios (hash das condições intacto); a objeção vai para banco/objecoes.json (só acrescenta).
* Uma retificação NÃO apaga a objeção anterior: a anterior fica marcada como retificada e continua no histórico.
* Quem objeta precisa ser outra inteligência; o texto passa por `kc.sanear`; a objeção não muda o estado da hipótese.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402

PARECERES = ("NAO_VERIFICAVEL_PRELIMINAR", "DISCORDA_CRITERIO", "FONTE_AMBIGUA", "EVIDENCIA_INSUFICIENTE", "OUTRO")


def _t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def _hip(raiz: Path, hid: str) -> dict:
    d = kc._ler(Path(raiz) / "banco" / "hipoteses.json", {"versao": 0, "registros": []})
    h = next((r for r in d["registros"] if r["id"] == hid), None)
    if not h:
        raise kc.ErroRecusado(f"hipótese desconhecida: {hid}")
    return h


def registrar_objecao(raiz: Path, hid: str, autor: str, parecer: str, fundamento: str, evidencia: str, em: str, retifica: str | None = None) -> dict:
    if parecer not in PARECERES:
        raise kc.ErroRecusado("parecer inválido")
    if autor not in kc.INTELIGENCIAS:
        raise kc.ErroRecusado("autor desconhecido")
    h = _hip(raiz, hid)
    if autor == h["autor"]:
        raise kc.ErroRecusado("o autor da hipótese não registra objeção contra a própria hipótese (use nova hipótese)")
    if len(fundamento.strip()) < 8 or len(evidencia.strip()) < 4:
        raise kc.ErroRecusado("objeção sem fundamento ou evidência")
    agora = datetime.now(timezone.utc)
    if _t(em) < _t(h["criada_em"]) or _t(em) > agora + timedelta(minutes=5):
        raise kc.ErroRecusado("data da objeção fora do intervalo [criação da hipótese, agora]")
    arq = Path(raiz) / "banco" / "objecoes.json"
    with kc.trava(arq):
        d = kc._ler(arq, {"versao": 0, "registros": []})
        n = sum(1 for r in d["registros"] if r["hipotese"] == hid) + 1
        oid = f"OBJ-{hid}-{n:02d}"
        if retifica:
            ant = next((r for r in d["registros"] if r["id"] == retifica and r["hipotese"] == hid), None)
            if not ant or ant["autor"] != autor or ant.get("retificada_por"):
                raise kc.ErroRecusado("só o próprio autor retifica uma objeção sua ainda vigente")
            ant["retificada_por"] = oid
        reg = kc.sanear({"id": oid, "hipotese": hid, "autor": autor, "parecer": parecer, "fundamento": fundamento, "evidencia": evidencia, "em": em,
                         "retifica": retifica, "efeito_sobre_a_hipotese": "nenhum (prazo e critérios originais preservados)"})
        d["registros"].append(reg)
        d["versao"] += 1
        kc._gravar_atomico(arq, d)
    return {"id": oid}


def situacao(raiz: Path, hid: str, agora: str | None = None) -> dict:
    h = _hip(raiz, hid)
    d = kc._ler(Path(raiz) / "banco" / "objecoes.json", {"versao": 0, "registros": []})
    todas = [r for r in d["registros"] if r["hipotese"] == hid]
    vigentes = [r for r in todas if not r.get("retificada_por")]
    agora_t = _t(agora or kc.agora_utc())
    aberta = h["resultado"] is None
    return {"hipotese": hid, "autor": h["autor"], "estado": "ABERTA" if aberta else h["resultado"]["valor"], "prazo": h["prazo"],
            "prazo_vencido": agora_t >= _t(h["prazo"]), "hash_condicoes": h["hash_condicoes"],
            "pode_encerrar_por_prazo": aberta and agora_t >= _t(h["prazo"]), "objecoes_vigentes": vigentes, "historico_de_objecoes": todas,
            "divergencia_ativa": aberta and bool(vigentes),
            "leitura": ("objeção registrada; a hipótese segue aberta com o prazo e os critérios originais" if aberta and vigentes else "sem objeção vigente")}
