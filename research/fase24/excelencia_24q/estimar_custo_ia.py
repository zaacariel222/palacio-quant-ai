"""Estimativa de custo de IA por ciclo (24-Q) SEM chamada paga: mede o TAMANHO real dos prompts que o pipeline montaria (provedor simulado
captura o corpo) e aplica os preços de config/models.yaml. Tokens ≈ caracteres/3,5 (aproximação conservadora p/ português+JSON).
É ESTIMATIVA: o gasto real só se conhece com a fatura/uso do provedor."""
import json, sys, tempfile, warnings
from dataclasses import replace
from pathlib import Path
warnings.simplefilter("ignore")
RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ)]
import yaml
from palacio.homologacao import cenarios as C
from palacio.homologacao.ambiente import Ambiente

cfg = yaml.safe_load((RAIZ / "config/models.yaml").read_text(encoding="utf-8"))
capt = []
def post(url, headers, body, timeout):
    capt.append(body)
    return {"content": [{"type": "text", "text": json.dumps({"summary": "x" * 400, "signal": "WAIT", "objections": [], "uncertainties": []})}],
            "usage": {"input_tokens": 1, "output_tokens": 1}}
amb = Ambiente(tempfile.mkdtemp(prefix="custo24q_"), clock=lambda: C.AGORA.timestamp(), post=post, regras=False)
amb.ciclo(replace(C.normal(), portfolio=amb.broker.portfolio))
linhas, total = [], 0.0
for b in capt:
    modelo = b.get("model", "?")
    entrada = len(json.dumps(b, ensure_ascii=False)) / 3.5
    saida = min(cfg["limits"]["max_output_tokens"], 700)                 # teto configurado (pior caso por chamada)
    pin, pout = cfg["prices"].get(modelo, [0, 0])
    custo = entrada * pin / 1e6 + saida * pout / 1e6
    total += custo
    linhas.append((modelo, int(entrada), saida, round(custo, 5)))
print("chamadas no ciclo:", len(capt))
for l in linhas: print("  ", l)
print(f"custo estimado por ciclo com conselho: US$ {total:.4f}")
print(f"ciclos/dia no teto de US$ 0,50: {0.5/total:.0f}   |   ciclos/mês no teto de US$ 5: {5/total:.0f}")
print(f"teto de US$ 5/mês = {5/30:.3f} US$/dia em média (o teto diário de US$ 0,50 sozinho permitiria US$ 15/mês: o mensal é o limite que vale)")
