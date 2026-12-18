"""24-T: o analisador por agente conta certo (livro SIMULADO só para testar a contabilidade — não é evidência de inteligência)."""
import json

from palacio.cognicao import analise_t as AN, bateria_t as B

ITENS = B.gerar_t("24t-A", 3)


def livro(tmp_path, f_agente):
    L = []
    for ag in ("ORACLE", "MAGNUS"):
        for it in ITENS:
            for suf, pr in [("a", it.prompt)] + ([("b", it.prompt_b)] if it.prompt_b else []):
                L.append({"dia": "d", "agente": ag, "chamada": f"{it.id}:{suf}", "item": it.id, "modelo": "claude-haiku-5-5", "status": "ok", "texto": f_agente(ag, it, pr),
                          "entrada": 1000, "saida": 100, "custo_usd": 0.00015, "latencia_s": 1.5, "stop": "end_turn"})
    p = tmp_path / "l.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in L), encoding="utf-8")
    return p


def test_contabilidade_por_agente(tmp_path):
    def f(ag, it, pr):
        return B.referencia_deterministica(it, pr) if ag == "ORACLE" else '{"resposta": 42, "abstencao": false, "confianca": 0.99, "justificativa": ""}'
    r = AN.analisar(ITENS, livro(tmp_path, f))
    o, m = r["agentes"]["ORACLE"], r["agentes"]["MAGNUS"]
    assert o["avaliacoes"] == m["avaliacoes"] == len(ITENS) and o["taxa"] > 0.8 and m["taxa"] < 0.2
    assert m["respostas_sem_evidencia"] == len(ITENS) and m["calibracao"]["superconfianca_(conf>=0.9_e_errou)"] >= len(ITENS) - 3
    assert m["calibracao"]["ece"] > o["calibracao"]["ece"]
    assert r["custo_total_usd"] == round(0.00015 * sum(2 if i.prompt_b else 1 for i in ITENS) * 2, 6) and "aviso" in r


def test_chamada_com_erro_nao_entra_nas_metricas(tmp_path):
    p = livro(tmp_path, lambda ag, it, pr: B.referencia_deterministica(it, pr))
    L = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
    L[0]["status"] = "erro:TimeoutError"
    p.write_text("\n".join(json.dumps(x) for x in L), encoding="utf-8")
    r = AN.analisar(ITENS, p)
    assert r["erros_de_chamada"] == 1 and r["agentes"]["ORACLE"]["avaliacoes"] == len(ITENS) - 1
