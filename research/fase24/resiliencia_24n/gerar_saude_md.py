"""Gera docs/fase-24n/SAUDE_24_AGENTES.md executando as verificações reais (nada escrito à mão)."""
import json, sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.resiliencia import monitor as M, verificacao as V  # noqa: E402

res = V.verificar_todos()
L = ["# Saúde individual dos 24 agentes (Fase 24-N)", "",
     "Gerado por `research/fase24/resiliencia_24n/gerar_saude_md.py` (executa `palacio.resiliencia.verificacao`). Ambiente de teste, relógio simulado;",
     "**não é medição da produção**. `NAO_EXERCITADO` = a função real não roda isolada ou não tem versão endurecida; não foi inventado resultado.", "",
     "## Inventário de execução (como cada agente roda)", "",
     "| Agente | Tipo | Frequência esperada | Dependências | Crítico | Usa IA |", "|---|---|---|---|---|---|"]
for a, p in M.INVENTARIO.items():
    L.append(f"| {a} | {'agendado a cada ciclo' if p.tipo == 'ciclo' else 'sob demanda (oportunidade)'} | "
             f"{'1 ciclo ≈ 30 min (parâmetro)' if p.intervalo_s else 'quando há oportunidade'} | {', '.join(p.dependencias)} | {'sim' if p.critico else 'não'} | {'sim' if p.usa_ia else 'não'} |")
L += ["", "Não há 24 processos permanentes: os agentes são etapas de um pipeline executado por ciclo; 4 só rodam sob demanda. "
      "A frequência de ciclo (≈ 2 reuniões/hora) vem de 162 reuniões em ≈ 80 h observadas em 14–17/12/2026; é um parâmetro configurável.", "",
      "## Resultado por agente", "", "| Agente | Ciclo de vida | Contrato de saída | Cenários adversos (endurecido) | Contrato de entrada |", "|---|---|---|---|---|"]
tot = {"OK": 0, "FALHOU": 0, "NAO_EXERCITADO": 0}
for a, r in res.items():
    for v in r.values():
        tot[v[0]] += 1
    L.append(f"| {a} | " + " | ".join(f"{v[0]}" for v in r.values()) + " |")
L += ["", f"Total de verificações: {sum(tot.values())} — OK {tot['OK']}, FALHOU {tot['FALHOU']}, NAO_EXERCITADO {tot['NAO_EXERCITADO']}.", "",
      "## Detalhes", ""]
for a, r in res.items():
    L.append(f"- **{a}**: " + "; ".join(f"{k}: {v[1]}" for k, v in r.items()))
(RAIZ / "docs" / "fase-24n" / "SAUDE_24_AGENTES.md").write_text("\n".join(L), encoding="utf-8")
print(tot, [a for a, r in res.items() if any(v[0] == "NAO_EXERCITADO" for v in r.values())])
