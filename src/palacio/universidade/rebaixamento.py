"""Rebaixamento e suspensão EXPERIMENTAIS. Máquina: ativo -> observacao -> rebaixado -> suspenso. SOMENTE recomendação gravada em
arquivo (append-only); nenhum efeito em produção (não há função que aplique algo). Regras pré-declaradas abaixo.
Período ADVERSO: redundante, ou marginal_liquida_pp <= 0, ou falha_medida, ou custo_sem_valor. Período BOM: nenhum sinal adverso e ao
menos uma evidência positiva medida. Período SEM EVIDÊNCIA (tudo None): estado e contadores inalteráveis (NÃO VERIFICADO nem pune nem premia).
Descida: 1 adverso (ativo->observacao); N_REBAIXAMENTO=2 adversos consecutivos além do primeiro (observacao->rebaixado); N_SUSPENSAO=3 (rebaixado->suspenso, contando o período que causou o rebaixamento).
Subida (histerese): N_RECUPERACAO=2 períodos BONS consecutivos, TODOS com reavaliação independente (avaliador diferente do que descreveu o
último período adverso e marca reavaliacao_independente=True); sobe UM degrau por vez; qualquer período adverso zera a sequência."""
import json
from pathlib import Path

ESTADOS = ("ativo", "observacao", "rebaixado", "suspenso")
N_REBAIXAMENTO = 2
N_SUSPENSAO = 3
N_RECUPERACAO = 2
NOME_ARQUIVO = "recomendacoes_universidade.jsonl"


def _adverso(p) -> bool:
    return bool(p.get("redundante")) or bool(p.get("falha_medida")) or bool(p.get("custo_sem_valor")) or \
        (p.get("marginal_liquida_pp") is not None and p["marginal_liquida_pp"] <= 0)


def _sem_evidencia(p) -> bool:
    return all(p.get(k) is None for k in ("redundante", "marginal_liquida_pp", "falha_medida", "custo_sem_valor"))


def _bom(p) -> bool:
    return not _adverso(p) and not _sem_evidencia(p) and ((p.get("marginal_liquida_pp") or 0) > 0 or p.get("redundante") is False)


class MaquinaEstados:
    def __init__(self, pasta):
        self.pasta = Path(pasta)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.arquivo = self.pasta / NOME_ARQUIVO
        self._est = {}            # agente -> dict(estado, adv, bons, avaliador_adverso)
        for r in self._ler():
            self._est[r["agente"]] = r["_interno"]

    def _ler(self) -> list:
        if not self.arquivo.exists():
            return []
        return [json.loads(l) for l in self.arquivo.read_text("utf-8").splitlines() if l.strip()]

    def estado(self, agente: str) -> str:
        return self._est.get(agente, {"estado": "ativo"})["estado"]

    def avaliar_periodo(self, agente, avaliador, redundante=None, marginal_liquida_pp=None, falha_medida=None, custo_sem_valor=None,
                        reavaliacao_independente=False) -> dict:
        p = dict(redundante=redundante, marginal_liquida_pp=marginal_liquida_pp, falha_medida=falha_medida, custo_sem_valor=custo_sem_valor)
        s = dict(self._est.get(agente, {"estado": "ativo", "adv": 0, "bons": 0, "avaliador_adverso": None}))
        antes = s["estado"]
        i = ESTADOS.index(antes)
        if _sem_evidencia(p):
            motivo = "sem evidência: estado mantido"
        elif _adverso(p):
            s["adv"], s["bons"], s["avaliador_adverso"] = s["adv"] + 1, 0, avaliador
            if antes == "ativo":
                s["estado"], s["adv"] = "observacao", 1
            elif antes == "observacao" and s["adv"] >= N_REBAIXAMENTO + 1:      # 1 (entrada) + N_REBAIXAMENTO consecutivos
                s["estado"], s["adv"] = "rebaixado", 1               # o período que causou o rebaixamento já conta
            elif antes == "rebaixado" and s["adv"] >= N_SUSPENSAO:
                s["estado"], s["adv"] = "suspenso", 0
            motivo = "período adverso"
        elif _bom(p):
            indep = reavaliacao_independente and avaliador != s.get("avaliador_adverso")
            if antes != "ativo" and indep:
                s["bons"] += 1
                if s["bons"] >= N_RECUPERACAO:
                    s["estado"], s["bons"], s["adv"] = ESTADOS[i - 1], 0, 0
                motivo = "bom período com reavaliação independente"
            else:
                s["bons"] = 0
                if antes == "ativo":
                    s["adv"] = 0
                motivo = "bom período sem reavaliação independente: não conta para recuperação"
        else:
            motivo = "período neutro"
        self._est[agente] = s
        rec = {"agente": agente, "avaliador": avaliador, "de": antes, "para": s["estado"], "motivo": motivo, "periodo": p,
               "reavaliacao_independente": bool(reavaliacao_independente), "aplicada": False, "efeito_producao": "nenhum",
               "nota": "RECOMENDAÇÃO experimental; produção só muda por decisão humana fora deste módulo", "_interno": s}
        with self.arquivo.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")
        return rec
