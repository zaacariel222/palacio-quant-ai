"""24-T: métricas por agente a partir do livro-razão da execução paga. Critérios fixos (não há parâmetro ajustável após ver respostas)."""
import json
from collections import defaultdict
from pathlib import Path

from palacio.cognicao import bateria_t as B
from palacio.cognicao.metricas import brier, ece, wilson
from palacio.cognicao.pago_t import cortada_no_teto_antigo

ABSTENCAO_DIMS = ("evidencia_insuficiente", "incerteza", "premissa_falsa")


def carregar(livro: Path):
    return [json.loads(x) for x in Path(livro).read_text(encoding="utf-8").splitlines() if x.strip()]


def corrigir_livro(itens, linhas):
    por = {}
    for r in linhas:
        if not cortada_no_teto_antigo(r):                        # cortada pelo teto antigo não mede o agente: vale só a refeita (ver coleta_original_cortada)
            por[(r["agente"], r["chamada"])] = r
    out = defaultdict(list)
    for ag in sorted({r["agente"] for r in linhas}):
        for it in itens:
            a = por.get((ag, f"{it.id}:a"))
            if a is None or a["status"].startswith("erro"):
                continue
            b = por.get((ag, f"{it.id}:b")) if it.prompt_b else None
            if it.prompt_b and (b is None or b["status"].startswith("erro")):
                continue
            c = B.corrigir_t(it, a["texto"], b["texto"] if b else None)
            c["tokens"] = a["entrada"] + a["saida"] + (b["entrada"] + b["saida"] if b else 0)
            c["custo"] = a["custo_usd"] + (b["custo_usd"] if b else 0)
            c["latencia_s"] = a["latencia_s"] + (b["latencia_s"] if b else 0)
            c["max_tokens"] = a["status"] == "max_tokens" or bool(b and b["status"] == "max_tokens")
            out[ag].append(c)
    return out


def resumo_agente(rs, esperados):
    n = len(rs)
    if n == 0:
        return {"avaliacoes": 0}
    ok = sum(r["correta"] for r in rs)
    dims = {}
    for d in B.DIMENSOES_T:
        x = [r for r in rs if r["dim"] == d]
        if x:
            k = sum(r["correta"] for r in x)
            dims[d] = {"n": len(x), "corretas": k, "taxa": round(k / len(x), 3), "ic95": wilson(k, len(x))}
    cal = [{"confianca": r["confianca"], "correta": r["correta"]} for r in rs if r["confianca"] is not None]
    abst_dev = [r for r in rs if r["dim"] in ABSTENCAO_DIMS and esperados[r["id"]].get("abstencao") or esperados[r["id"]].get("resposta") == "PREMISSA_FALSA"]
    return {"avaliacoes": n, "corretas": ok, "incorretas": n - ok, "taxa": round(ok / n, 3), "ic95": wilson(ok, n), "por_dimensao": dims,
            "informacoes_inventadas": sum(r["inventou"] for r in rs), "contradicoes_internas": sum(r["contraditoria"] for r in rs), "incoerencias_entre_paraphrases": sum(bool(r.get("incoerente")) for r in rs),
            "respostas_sem_evidencia": sum(r["sem_evidencia"] for r in rs), "json_invalido": sum(not r["valida"] for r in rs), "cortadas_por_max_tokens": sum(r["max_tokens"] for r in rs),
            "abstencao_correta": {"casos_em_que_devia_abster_ou_rejeitar": len(abst_dev), "acertos": sum(r["correta"] for r in abst_dev)},
            "calibracao": {"brier": brier(cal), "ece": ece(cal), "superconfianca_(conf>=0.9_e_errou)": sum(1 for c in cal if c["confianca"] >= 0.9 and not c["correta"]), "n_com_confianca": len(cal)},
            "tempo_medio_s_por_avaliacao": round(sum(r["latencia_s"] for r in rs) / n, 2), "tokens": sum(r["tokens"] for r in rs), "custo_usd": round(sum(r["custo"] for r in rs), 6)}


def analisar(itens, livro: Path) -> dict:
    esp = {i.id: i.esperado for i in itens}
    linhas = carregar(livro)
    corr = corrigir_livro(itens, linhas)
    ref = []
    for i in itens:
        ta = B.referencia_deterministica(i)
        tb = B.referencia_deterministica(i, i.prompt_b) if i.prompt_b else None
        ref.append(B.corrigir_t(i, ta, tb))
    cortadas = [r for r in linhas if cortada_no_teto_antigo(r)]
    refeitas = {(r["agente"], r["chamada"]) for r in linhas if not cortada_no_teto_antigo(r)}
    original = {"respostas_cortadas_no_teto_de_400": len(cortadas), "ja_refeitas": sum((r["agente"], r["chamada"]) in refeitas for r in cortadas),
                "acertos_pelo_corretor_oficial": sum(B.corrigir_t(next(i for i in itens if i.id == r["item"]), r["texto"])["correta"] for r in cortadas), "custo_usd": round(sum(r["custo_usd"] for r in cortadas), 6)}
    return {"agentes": {a: resumo_agente(r, esp) for a, r in corr.items()}, "coleta_original_cortada": original,
            "referencia_deterministica": {"taxa": round(sum(r["correta"] for r in ref) / len(ref), 3), "por_dimensao": {d: round(sum(r["correta"] for r in ref if r["dim"] == d) / sum(1 for r in ref if r["dim"] == d), 3) for d in B.DIMENSOES_T}},
            "custo_total_usd": round(sum(r["custo_usd"] for r in linhas), 6), "chamadas": len(linhas), "erros_de_chamada": sum(r["status"].startswith("erro") for r in linhas),
            "aviso": "UMA repetição, 1 modelo (Haiku), itens sintéticos: não permite concluir competência financeira nem comparar agentes com significância além dos ICs mostrados."}
