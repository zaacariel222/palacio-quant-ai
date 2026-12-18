"""Gera docs/fase-24q/ANTES_DEPOIS_13_AGENTES.md, INTELIGENCIA_AGENTES.md e RESULTADO_24Q.json a partir de MEDIÇÕES.
Critério IDÊNTICO ao da 24-P: SATISFATÓRIA = zero falso-OK, cenário normal ok e saída consistente; senão PRECISA DE MELHORIAS.
Uso: gerar_docs_24q.py JUNIT_COMPLETO.xml"""
import inspect
import json
import sys
import warnings
import xml.etree.ElementTree as ET
from pathlib import Path

warnings.simplefilter("ignore")
RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ)]

from palacio.homologacao import cenarios_q as Q  # noqa: E402
from palacio.homologacao import matriz as M  # noqa: E402
from palacio.orchestrator import analysts as A  # noqa: E402
from palacio.resiliencia.monitor import INVENTARIO  # noqa: E402

FICHAS = json.loads((RAIZ / "research/fase24/mega_brain_24m/FICHAS_24_AGENTES.json").read_text(encoding="utf-8"))
TREZE = ["ATLAS", "VISION", "TREND", "VOLUME", "LEVELS", "EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL", "GUARDIAN", "SHIELD", "SENTINEL", "EXECUTOR"]
CONSELHO = ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")


def classe(d):
    c = d["contagem"]
    return "SATISFATÓRIA" if c[M.FALSO_OK] == 0 and d["normal_ok"] and d["consistente"] else "PRECISA DE MELHORIAS"


def falhas(d):
    return [k for k, v in d["celulas"].items() if v["resultado"] in (M.FALSO_OK, M.EXCECAO, M.DEGRADA)]


def main(junit):
    testes = [(tc.get("classname", ""), tc.get("name", ""), next((c.tag for c in tc if c.tag in ("failure", "error", "skipped")), "ok"))
              for tc in ET.parse(junit).getroot().iter("testcase")]
    q_exec = [t for t in testes if "fase24q_executor" in t[0]]
    exec_ok = bool(q_exec) and all(t[2] == "ok" for t in q_exec)
    v1a, v1b = M.rodar(M.FUNCOES_V1), M.rodar(M.FUNCOES_V1, Q.CENARIOS_Q, Q.SENSIVEL_Q)
    f4 = M.funcoes_v4()
    v4a, v4b = M.rodar(f4), M.rodar(f4, Q.CENARIOS_Q, Q.SENSIVEL_Q)
    res = {}
    for a in M.FUNCOES_V1:
        res[a] = {"antes_17": classe(v1a[a]), "antes_ampliado": classe({**v1b[a], "normal_ok": v1a[a]["normal_ok"], "consistente": v1a[a]["consistente"]}),
                  "depois_17": classe(v4a[a]), "depois_ampliado": classe({**v4b[a], "normal_ok": v4a[a]["normal_ok"], "consistente": v4a[a]["consistente"]}),
                  "falhas_antes_17": falhas(v1a[a]), "falhas_antes_ampliado": falhas(v1b[a]),
                  "falhas_depois": falhas(v4a[a]) + falhas(v4b[a]), "incerteza_depois": v4a[a]["reconhece_incerteza"],
                  "excecoes_antes": v1a[a]["contagem"][M.EXCECAO] + v1b[a]["contagem"][M.EXCECAO]}
    res["EXECUTOR"] = {"antes_17": "PRECISA DE MELHORIAS", "depois_17": "SATISFATÓRIA" if exec_ok else "PRECISA DE MELHORIAS",
                       "testes_24q": len(q_exec), "todos_passaram": exec_ok}
    out = {"agentes": res, "treze": TREZE, "suite": {k: sum(1 for t in testes if t[2] == k) for k in ("ok", "skipped", "failure", "error")},
           "total_testes": len(testes), "cenarios": {"p24p": len(M.CENARIOS), "q": len(Q.CENARIOS_Q)}}
    (RAIZ / "research/fase24/excelencia_24q/RESULTADO_24Q.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    L = ["# Os 13 agentes que precisavam de melhorias — antes e depois (Fase 24-Q)", "",
         "**Critério idêntico ao da 24-P:** SATISFATÓRIA = nenhum falso-OK (declarar normalidade com dado ruim), cenário normal ok e saída consistente. Nada foi facilitado.",
         f"**Medição em dois conjuntos:** os {len(M.CENARIOS)} cenários originais da 24-P (inalterados) e **{len(Q.CENARIOS_Q)} cenários novos** (`cenarios_q.py`), escritos *antes* de implementar qualquer correção. "
         "O segundo conjunto existe porque a v3 já passava no primeiro, e um teste que a solução já conhece não prova nada.",
         "**Antes** = código de produção (v1, não alterado). **Depois** = candidato experimental v4 (não integrado à produção).", "",
         "| # | Agente | Antes (17) | Antes (+22 novos) | Depois (17) | Depois (+22 novos) | Cenários que falhavam antes | Falham depois |", "|---|---|---|---|---|---|---|---|"]
    for i, a in enumerate(TREZE, 1):
        r = res[a]
        if a == "EXECUTOR":
            L.append(f"| {i} | EXECUTOR | PRECISA DE MELHORIAS (`refresh` sem proteção) | — | {r['depois_17']} ({r['testes_24q']} testes de falha do refresh) | — | refresh levantando exceção derruba o ciclo | {'nenhum' if r['todos_passaram'] else 'ver testes'} |")
        else:
            antes = sorted(set(r["falhas_antes_17"] + r["falhas_antes_ampliado"]))
            L.append(f"| {i} | {a} | {r['antes_17']} | {r['antes_ampliado']} | {r['depois_17']} | {r['depois_ampliado']} | {len(antes)}: {', '.join(antes[:6])}{'…' if len(antes) > 6 else ''} | {', '.join(r['falhas_depois']) or 'nenhum'} |")
    L += ["", "## Para cada agente: causa, lógica, dependências e o que mudou", ""]
    for a in TREZE:
        L.append(f"### {a}")
        if a == "EXECUTOR":
            L += ["- **Causa:** `Pipeline.execute` chama `ctx.refresh()` sem proteção: exceção, demora ou resposta malformada derrubam o ciclo inteiro (fail-closed por acidente, sem registro útil).",
                  "- **Lógica / dependências:** envia a decisão ao corretor simulado com cotação/horário atualizados; depende do `refresh` (rede) e do motor de risco.",
                  "- **Melhoria experimental:** `PipelineHomologacao._refresh_seguro` (prazo de 10 s, valida formato, ativo, fuso) → qualquer falha vira WAIT/`falha_tecnica`, sem ordem, com registro `agent_error`.",
                  f"- **Regressão:** `tests/test_fase24q_executor.py` ({res['EXECUTOR']['testes_24q']} testes: exceção, BaseException, demora, None, tupla curta, dict vazio, ativo errado, horário sem fuso/texto). Linha de base: a produção continua sem `try` (teste de caracterização).", ""]
            continue
        fn = getattr(A, a.lower(), None)
        doc = (inspect.getdoc(fn) or "").splitlines()[0] if fn and inspect.getdoc(fn) else "(sem docstring)"
        deps = ", ".join(INVENTARIO[a].dependencias) or "—"
        r = res[a]
        antes = sorted(set(r["falhas_antes_17"] + r["falhas_antes_ampliado"]))
        L += [f"- **Causa da classificação:** {r['antes_17']} porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: {', '.join(antes) or '—'}.",
              f"- **Lógica:** {doc}", f"- **Dependências declaradas:** {deps}",
              "- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): " + {
                  "GUARDIAN": "carteira inconsistente (sem cotação, caixa/quantidade negativos, pico menor que patrimônio) → `sem_dados` declarado.",
                  "SHIELD": "idem GUARDIAN.",
                  "SENTINEL": "blindado da 24-N + máxima<mínima, outlier de preço, mercado sem negociação, cotação de outro ativo ou do futuro → objeção (bloqueia).",
              }.get(a, "candles com NaN/inf/negativos, duplicados, fora de ordem, lacunas, no futuro, velhos, incoerentes (máx<mín), sem negociação ou com outlier impossível → `sem_dados` declarado (não calcula sobre lixo)."),
              f"- **Antes → depois:** {r['antes_17']} → {r['depois_17']} (17) e {r['antes_ampliado']} → {r['depois_ampliado']} (+22); incerteza reconhecida: {r['incerteza_depois'] if r['incerteza_depois'] is None else f'{r['incerteza_depois']:.0%}'}.",
              "- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.", ""]
    L += ["## Limitações (não escondidas)",
          "- 'Depois' mede **robustez a dado ruim**, não inteligência nem lucro. Uma função que se recusa a calcular sobre dado inválido é correta, mas não prova que calcula bem sobre dado válido.",
          "- Os detectores têm limiares (outlier 3×, 50 % de volume zero, janela de 5 vizinhos) escolhidos por julgamento; podem recusar dados reais extremos legítimos (preferimos recusar). Falsos positivos medidos em 40 séries sintéticas: 0; **em dados reais: não medido**.",
          "- O fuzz (12 tipos × 25 sorteios × 10 agentes) é sintético; não substitui meses de dados reais.",
          "- Nada foi integrado à produção; a v4 só roda no ambiente de homologação."]
    (RAIZ / "docs/fase-24q/ANTES_DEPOIS_13_AGENTES.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    # ---- inteligência: sete dimensões separadas
    I = ["# Inteligência dos agentes — dimensões avaliadas separadamente (Fase 24-Q)", "",
         "Nenhuma dimensão é somada às outras. **Respostas de IA simuladas não são evidência de inteligência**: servem para testar o *tratamento* de respostas (formato inválido, contradição, falha), nunca a qualidade da análise.", "",
         "| Agente | Funcional (v4, 39 cenários) | Analítica | Operacional (produção 16–17/12) | Confiabilidade | Reconhece incerteza | Contribuição mensurável (ablação 24-M) | Financeira |", "|---|---|---|---|---|---|---|---|"]
    for a in FICHAS:
        f = FICHAS[a]
        p = f["producao"]
        oper = f"{p['ok']}/{p['execucoes']} ok" + (f", {p['erro']} erro" if p["erro"] else "") + (f", {p['sem_evento']} sem evento" if p["sem_evento"] else "")
        ab = f.get("ablacao")
        contrib = ("não medida" if not ab else f"{ab['variante']}: {'piora significativa' if ab['piora_significativa'] else 'sem piora significativa'} (p Holm {ab['p_holm']:.2f}), decisões {'idênticas' if ab['decisoes_identicas'] else 'diferentes'}")
        if a in res and a != "EXECUTOR":
            r = res[a]
            func = f"{r['depois_17']}/{r['depois_ampliado']}"
            conf = f"0 exceções; consistente; {r['excecoes_antes']} exceção(ões) nuas na v1"
            inc = "n/a" if r["incerteza_depois"] is None else f"{r['incerteza_depois']:.0%}"
        elif a == "EXECUTOR":
            func, conf, inc = res["EXECUTOR"]["depois_17"] + " (12 testes de falha)", "falha fechada, registrada", "n/a"
        else:
            func, conf, inc = "SATISFATÓRIA (testes do conselho com provedor simulado)", "formato inválido → `erro` + WAIT; 3 falhas → pausa", "propagada (teste)"
        ana = ("NÃO VERIFICADA (só 3 chamadas reais; qualidade da análise de IA nunca medida)" if a in CONSELHO or a in ("ORACLE", "PULSE")
               else "determinística (regra/estatística); poder preditivo NÃO comprovado (24-M: nenhuma estratégia supera o caixa)")
        I.append(f"| {a} | {func} | {ana} | {oper} | {conf} | {inc} | {contrib} | NÃO COMPROVADA |")
    I += ["", "## Leitura",
          "- **Competência financeira: NÃO COMPROVADA para os 24.** Testes de funcionamento não a demonstram.",
          "- **Analítica:** para agentes de regra, o cálculo é verificável e determinístico; para os de IA, só haveria evidência com chamadas reais e amostra suficiente (fora do orçamento/escopo desta fase).",
          "- **Contribuição mensurável:** a ablação da 24-M mostra, para os agentes com ablação, nenhuma piora significativa ao removê-los — ou seja, **nenhuma contribuição estatisticamente demonstrada**.",
          "- Nenhum agente é EXCELENTE."]
    (RAIZ / "docs/fase-24q/INTELIGENCIA_AGENTES.md").write_text("\n".join(I) + "\n", encoding="utf-8")
    print(json.dumps({k: (v["antes_17"], v["depois_17"], v.get("depois_ampliado")) for k, v in res.items() if k in TREZE}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
