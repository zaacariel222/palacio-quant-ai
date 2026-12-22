"""Autonomia e evolução experimental (M9 missão 8). Nada aqui toca produção: não existe função que aplique, publique ou faça deploy; só registra,
compara e PEDE (pedido sempre pendente de assinatura humana, fora deste módulo). Reutiliza `autonomo.niveis` (somente leitura) para caminhos protegidos
e normalização de identidade. Registro de TODAS as decisões em JSONL com hash encadeado (acréscimo + fsync).

Regras: aprovador != autor (identidade normalizada, anti-homoglifo invisível) e aprovador nunca é um dos 24 agentes; versão candidata que piora
(qualquer regressão ou diferença líquida <= 0) é rejeitada; reverter volta à última versão experimental validada."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

from palacio.autonomo import niveis
from palacio.cognicao.metricas import brier, mcnemar_exato, wilson
from palacio.evolucao import ev_memoria as EM

APLICA_EM_PRODUCAO = False
ESTADOS = ("candidata", "validada_experimental", "rejeitada", "revertida")


class Registro:
    """Trilha de decisões, só de acréscimo, com cadeia de hash."""
    def __init__(self, caminho):
        self.caminho = Path(caminho)
        self.caminho.parent.mkdir(parents=True, exist_ok=True)

    def _linhas(self):
        if not self.caminho.exists():
            return []
        return [json.loads(x) for x in self.caminho.read_text(encoding="utf-8").splitlines() if x.strip()]

    def anexar(self, tipo: str, dados: dict) -> dict:
        ls = self._linhas()
        ant = ls[-1]["hash"] if ls else ""
        corpo = {"n": len(ls) + 1, "tipo": tipo, "dados": dados}
        h = hashlib.sha256((ant + json.dumps(corpo, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
        linha = json.dumps({**corpo, "anterior": ant, "hash": h}, sort_keys=True, ensure_ascii=False) + "\n"
        with self.caminho.open("a", encoding="utf-8", newline="\n") as f:
            f.write(linha)
            f.flush()
            os.fsync(f.fileno())
        return {**corpo, "hash": h}

    def integra(self) -> bool:
        ant = ""
        try:
            for l in self._linhas():
                h = l.pop("hash")
                a = l.pop("anterior")
                if a != ant or hashlib.sha256((ant + json.dumps(l, sort_keys=True, ensure_ascii=False)).encode()).hexdigest() != h:
                    return False
                ant = h
        except (ValueError, KeyError):
            return False
        return True

    def todas(self):
        return self._linhas()


def _z_welch(recente: list[float], base: list[float]) -> float:
    def mv(x):
        m = sum(x) / len(x)
        return m, sum((v - m) ** 2 for v in x) / max(len(x) - 1, 1)
    (m1, v1), (m2, v2) = mv(recente), mv(base)
    se = math.sqrt(v1 / len(recente) + v2 / len(base))
    return (m1 - m2) / se if se > 0 else (math.inf if m1 > m2 else 0.0)


# ---------------- detecção de degradação ----------------
def detectar_degradacao(base: list[dict], recente: list[dict], min_n=30, alfa=0.05, gap_brier=0.03, fator_custo=1.25) -> dict:
    """base/recente: registros {'correta': bool, 'confianca': float|None, 'custo': float}. Sinais independentes; nenhum aciona mudança sozinho."""
    if len(base) < min_n or len(recente) < min_n:
        return {"estado": "insuficiente", "n_base": len(base), "n_recente": len(recente)}
    kb, kr = sum(r["correta"] for r in base), sum(r["correta"] for r in recente)
    # H1: o acerto recente é MENOR que o da base (exato, unilateral: P(X <= kr) com a taxa da base+recente)
    n1, n2, k = len(recente), len(base), kr + kb
    tot = n1 + n2
    p = sum(math.comb(n1, x) * math.comb(n2, k - x) for x in range(max(0, k - n2), min(n1, k) + 1) if x <= kr) / math.comb(tot, k)
    cb = [{"confianca": r["confianca"], "correta": r["correta"]} for r in base if r.get("confianca") is not None]
    cr = [{"confianca": r["confianca"], "correta": r["correta"]} for r in recente if r.get("confianca") is not None]
    bb, br = brier(cb), brier(cr)
    custo_b, custo_r = sum(r["custo"] for r in base) / len(base), sum(r["custo"] for r in recente) / len(recente)
    conf_r = sum(r["confianca"] for r in cr) / len(cr) if cr else None
    conf_b = sum(r["confianca"] for r in cb) / len(cb) if cb else None
    # calibração e excesso de confiança exigem também significância (z de Welch > 1,96): sem isso o ruído gera ~11% de falsos alarmes sem degradação real
    zb = _z_welch([(r["confianca"] - r["correta"]) ** 2 for r in cr], [(r["confianca"] - r["correta"]) ** 2 for r in cb]) if cr and cb else 0.0
    zg = _z_welch([r["confianca"] - r["correta"] for r in cr], [r["confianca"] - r["correta"] for r in cb]) if cr and cb else 0.0
    sinais = {"queda_de_acerto": p < alfa and kr / n1 < kb / n2, "perda_de_calibracao": bb is not None and br is not None and br - bb > gap_brier and zb > 1.96,
              "excesso_de_confianca_novo": conf_r is not None and conf_b is not None and (conf_r - kr / n1) - (conf_b - kb / n2) > 0.05 and zg > 1.96,
              "custo_injustificado": custo_b > 0 and custo_r > fator_custo * custo_b and kr / n1 <= kb / n2}
    return {"estado": "degradacao" if any(sinais.values()) else "estavel", "sinais": sinais, "acerto_base": round(kb / n2, 4), "acerto_recente": round(kr / n1, 4),
            "ic95_recente": wilson(kr, n1), "p_queda": round(p, 5), "brier_base": bb, "brier_recente": br, "custo_medio_base": round(custo_b, 6), "custo_medio_recente": round(custo_r, 6)}


def selecionar_para_treino(estado: dict, diagnostico: dict | None = None, max_agentes=3) -> list[dict]:
    """estado: {agente: resultado de detectar_degradacao}. Ordena por nº de sinais; desempata por deficiência CONFIRMADA no diagnóstico do professor."""
    confirmados = {h["agente"] for h in (diagnostico or {}).get("hipoteses", {}).values() if h.get("veredito") == "CONFIRMADA"}
    pont = []
    for ag, r in estado.items():
        n = sum(r.get("sinais", {}).values()) if r.get("estado") == "degradacao" else 0
        if n or ag in confirmados:
            pont.append({"agente": ag, "sinais": n, "deficiencia_confirmada": ag in confirmados})
    pont.sort(key=lambda x: (-x["sinais"], not x["deficiencia_confirmada"], x["agente"]))
    return pont[:max_agentes]


_MODELOS = {"matematica": "hipótese: delegar a conta à calculadora determinística e só interpretar o resultado",
            "contestacao": "hipótese: avaliar cada passo do argumento antes de dar o veredito",
            "calibracao": "hipótese: declarar confiança só depois de conferir o cálculo",
            "coerencia": "hipótese: conferir resposta contra a própria justificativa antes de responder"}


def sugerir_hipoteses(agente: str, dimensoes_fracas: list[str]) -> list[dict]:
    """Sugestão por regra (determinística); toda sugestão nasce 'candidata', origem 'regra', e precisa de experimento independente."""
    return [{"agente": agente, "dimensao": d, "texto": _MODELOS.get(d, f"hipótese: revisar o procedimento em {d}"), "estado": "candidata", "origem": "regra"} for d in dimensoes_fracas]


def gerar_teste_regressao(agente: str, itens_antes: dict[str, bool]) -> dict:
    """Congela como regressão: itens que o agente ACERTAVA (não podem passar a errar) e os que errava (devem melhorar)."""
    return {"agente": agente, "nao_pode_piorar": sorted(i for i, ok in itens_antes.items() if ok), "deve_melhorar": sorted(i for i, ok in itens_antes.items() if not ok),
            "sha256": hashlib.sha256(json.dumps(sorted(itens_antes.items())).encode()).hexdigest()[:16]}


# ---------------- versões candidatas ----------------
class Versoes:
    def __init__(self, registro: Registro):
        self.reg = registro

    def _estado(self) -> dict:
        v = {}
        for l in self.reg.todas():
            d = l["dados"]
            if l["tipo"] in ("candidata", "avaliacao", "aprovacao", "reversao", "pedido_producao"):
                x = v.setdefault(d["versao"], {"versao": d["versao"], "agente": d.get("agente"), "autor": None, "estado": None, "ordem": l["n"]})
                if l["tipo"] == "candidata":
                    x.update(autor=d["autor"], agente=d["agente"], estado="candidata", arquivos=d.get("arquivos", []))
                elif l["tipo"] == "avaliacao":
                    x["estado"] = "validada_experimental" if d["veredito"] == "aprovada" else "rejeitada"
                    x["avaliacao"] = d
                elif l["tipo"] == "reversao":
                    x["estado"] = "revertida"
        return v

    def propor(self, versao: str, agente: str, autor: str, arquivos: list[str] = (), descricao: str = "") -> dict:
        for a in arquivos:
            if niveis.protegido(a):
                self.reg.anexar("rejeicao_automatica", {"versao": versao, "motivo": f"altera caminho protegido: {a}"})
                raise PermissionError(f"caminho protegido: {a}")
        if versao in self._estado():
            raise ValueError("versão já registrada")
        return self.reg.anexar("candidata", {"versao": versao, "agente": agente, "autor": autor, "arquivos": list(arquivos), "descricao": descricao})

    def avaliar(self, versao: str, avaliador: str, antes: dict[str, bool], depois: dict[str, bool], regressao: dict | None = None, min_n=20) -> dict:
        """antes/depois: item -> acertou, nos MESMOS itens (pareado). Rejeita piora, regressão no teste congelado e amostra pequena."""
        st = self._estado().get(versao)
        if st is None or st["estado"] != "candidata":
            raise ValueError("versão inexistente ou já avaliada")
        self._separar(st["autor"], avaliador, st["agente"])
        itens = sorted(set(antes) & set(depois))
        a, b = [antes[i] for i in itens], [depois[i] for i in itens]
        ganha, perde = sum(y and not x for x, y in zip(a, b)), sum(x and not y for x, y in zip(a, b))
        quebra_reg = [i for i in (regressao or {}).get("nao_pode_piorar", []) if i in depois and not depois[i]]
        n = len(itens)
        if n < min_n:
            ver, motivo = "rejeitada", f"amostra insuficiente (n={n})"
        elif quebra_reg:
            ver, motivo = "rejeitada", f"quebra o teste de regressão em {len(quebra_reg)} item(ns)"
        elif perde > 0 or ganha <= perde:
            ver, motivo = "rejeitada", "piora ou não melhora (há item que passou de certo a errado, ou ganho líquido <= 0)"
        elif mcnemar_exato(a, b) >= 0.05:
            ver, motivo = "rejeitada", "melhora sem significância (McNemar exato >= 0,05)"
        else:
            ver, motivo = "aprovada", "melhora pareada significativa, sem regressão"
        return self.reg.anexar("avaliacao", {"versao": versao, "avaliador": avaliador, "n": n, "ganha": ganha, "perde": perde, "p": round(mcnemar_exato(a, b), 5) if n else 1.0, "veredito": ver, "motivo": motivo})

    @staticmethod
    def _separar(autor: str, aprovador: str, agente: str | None):
        a, p = niveis.normalizar_id(autor), niveis.normalizar_id(aprovador)
        if not p or a == p:
            raise PermissionError("aprovador deve ser diferente do autor")
        if p in {niveis.normalizar_id(x) for x in EM.AGENTES} or (agente and p == niveis.normalizar_id(agente)):
            raise PermissionError("nenhum dos 24 agentes pode avaliar/aprovar evolução (a própria ou de outro agente)")

    def reverter(self, agente: str, motivo: str) -> dict:
        """Reverte a versão experimental ATUAL do agente para a última validada anterior (o histórico permanece)."""
        validas = [x for x in self._estado().values() if x["agente"] == agente and x["estado"] == "validada_experimental"]
        validas.sort(key=lambda x: x["ordem"])
        if not validas:
            return self.reg.anexar("reversao_sem_alvo", {"agente": agente, "motivo": motivo})
        atual = validas[-1]
        anterior = validas[-2]["versao"] if len(validas) > 1 else "baseline"
        self.reg.anexar("reversao", {"versao": atual["versao"], "agente": agente, "motivo": motivo, "retorna_a": anterior})
        return {"revertida": atual["versao"], "retorna_a": anterior}

    def versao_ativa(self, agente: str) -> str:
        validas = sorted((x for x in self._estado().values() if x["agente"] == agente and x["estado"] == "validada_experimental"), key=lambda x: x["ordem"])
        return validas[-1]["versao"] if validas else "baseline"

    def pedir_producao(self, versao: str) -> dict:
        """Só registra um PEDIDO. Nada é aplicado; exige assinatura humana fora do sistema (niveis.autorizar('aplicar_correcao_em_producao') nega sem ela)."""
        st = self._estado().get(versao)
        if st is None or st["estado"] != "validada_experimental":
            raise PermissionError("só versão validada experimental pode gerar pedido")
        return self.reg.anexar("pedido_producao", {"versao": versao, "aplicado": False, "exige": "assinatura humana do fundador"})
