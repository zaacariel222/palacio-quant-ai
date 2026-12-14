import json
from pathlib import Path

from research.fase08 import benchmark_local as bl

EVID = Path(__file__).resolve().parents[2] / "docs/fase-07/evidencia/reunioes_1506.jsonl"


def test_benchmark_reproduz_o_conselho_sem_tocar_producao_e_conta_falhas():
    reunioes = [json.loads(x) for x in EVID.read_text("utf-8").splitlines() if x.startswith("{")][:1]
    vistos = []

    def post(url, headers, body, timeout):
        vistos.append(body["messages"][1]["content"])
        n = len(vistos)
        texto = "isto não é json" if n == 2 else json.dumps({"summary": "inventei 123456.78" if n == 4 else "ok",
                                                            "signal": "BUY" if n == 4 else "WAIT", "objections": [], "uncertainties": []})
        return {"choices": [{"message": {"content": texto}}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}

    r = bl.rodar("modelo-teste", reunioes, post=post)
    assert r["chamadas"] == 4 and r["validas"] == 3                  # CHALLENGER respondeu fora do formato
    magnus = [l for l in r["linhas"] if l["agente"] == "MAGNUS"][0]
    assert magnus["numeros_inventados"] and magnus["sinal"] == "WAIT"  # número sem origem: o gateway rebaixa BUY para WAIT
    assert "ATLAS" in vistos[0] and "SUPERVISOR" in vistos[3]          # cada etapa recebe a anterior, como no pipeline
