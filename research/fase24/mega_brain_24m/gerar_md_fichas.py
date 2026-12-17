"""Gera docs/fase-24m/FICHAS_24_AGENTES.md a partir de FICHAS_24_AGENTES.json (sem inventar nada: só formata)."""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
f = json.loads((AQUI / "FICHAS_24_AGENTES.json").read_text(encoding="utf-8"))
L = ["# Fichas individuais dos 24 agentes (Fase 24-M)", "",
     "Gerado de `research/fase24/mega_brain_24m/FICHAS_24_AGENTES.json` por `gerar_md_fichas.py`. Regras de classificação fixadas",
     "em `fichas.py` ANTES de ver as classes. **Nenhuma nota foi atribuída**: cada indicador tem teste reproduzível, amostra identificada e critério.",
     "`classe_producao` = código em produção hoje; `classe_com_v2` = se a versão experimental v2 fosse adotada (NÃO adotada; exige autorização).", "",
     "| Agente | Categoria | Produção hoje | Com v2 experimental | Treino v1 (ok/exc/silenc.) | Treino v2 | Evolução |", "|---|---|---|---|---|---|---|"]
for n, d in f.items():
    t1, t2, ev = d.get("centro_de_treinamento_v1") or {}, d.get("centro_de_treinamento_v2") or {}, d.get("evolucao") or {}
    L.append(f"| {n} | {d['categoria']} | {d['classe_producao']} | {d['classe_com_v2']} | "
             f"{t1.get('ok','–')}/{t1.get('excecao','–')}/{t1.get('falha_silenciosa','–')} | "
             f"{t2.get('ok','–')}/{t2.get('excecao','–')}/{t2.get('falha_silenciosa','–')} | {ev.get('veredito','n/a')} |")
L += ["", "## Fichas", ""]
for n, d in f.items():
    p, lat = d.get("producao") or {}, d.get("latencia") or {}
    L += [f"### {n} — {d['categoria']}", "",
          f"- **Função:** {d['funcao']} · decide? {d['influencia_decisao']} · usa modelo de IA: {'sim' if d['usa_modelo'] else 'não'}",
          f"- **Entradas:** {d['entradas']} · **saída usada por:** {d['saida_usada_por']}",
          f"- **Produção (16–17/12):** {p.get('execucoes','–')} execuções, {p.get('erro','–')} erros, taxa de sucesso {p.get('taxa_sucesso','–')}",
          f"- **Replay histórico:** {lat.get('execucoes','–')} execuções, latência mediana {lat.get('latencia_mediana_ms','–')} ms, p95 {lat.get('latencia_p95_ms','–')} ms",
          f"- **Memória:** {d.get('memoria_registros','–')} registros próprios",
          f"- **Classe (produção):** {d['classe_producao']} — {'; '.join(d.get('motivos') or [])}",
          f"- **Classe (com v2):** {d['classe_com_v2']} — {'; '.join(d.get('motivos_v2') or [])}",
          f"- **Plano de melhoria:** {d.get('melhoria_individual','–')}", ""]
(AQUI.parents[2] / "docs" / "fase-24m" / "FICHAS_24_AGENTES.md").write_text("\n".join(L), encoding="utf-8")
print("ok", len(f))
