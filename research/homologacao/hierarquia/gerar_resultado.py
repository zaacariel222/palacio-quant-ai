"""Regrava RESULTADO_ALTERNATIVAS.json (SIMULAÇÃO). Uso: python research/homologacao/hierarquia/gerar_resultado.py"""
import json
from pathlib import Path

from palacio.homologacao import hierarquia_alternativas as H

saida = Path(__file__).with_name("RESULTADO_ALTERNATIVAS.json")
saida.write_text(json.dumps(H.avaliar(H.gerar()), ensure_ascii=False, indent=1) + "\n", "utf-8")
print(saida)
