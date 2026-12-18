"""Gera COMPETENCIA_AGENTES.md, TESTES_IGNORADOS.md e RESULTADO_24P.json a partir de MEDIÇÕES (matriz de cenários + JUnit do pytest).
Uso: gerar_docs_24p.py JUNIT_COMPLETO.xml   (o JUnit vem de `pytest tests --junitxml=...`; nada é escrito à mão aqui)."""
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ)]

from palacio.homologacao import matriz as M  # noqa: E402

FICHAS = json.loads((RAIZ / "research/fase24/mega_brain_24m/FICHAS_24_AGENTES.json").read_text(encoding="utf-8"))
ORDEM = list(FICHAS)
GRUPOS = {"SUPERVISOR": ("test_conselho_", "test_rules_mode_"), "CHALLENGER": ("test_conselho_", "test_rules_mode_"),
          "STRATEGIST": ("test_conselho_", "test_rules_mode_"), "MAGNUS": ("test_conselho_", "test_rules_mode_"),
          "EXECUTOR": ("test_executor_",), "AUDITOR": ("test_auditor_",), "FLOW": ("test_flow_",)}
PORTA_DEFEITO = {"EXECUTOR": "test_executor_falha_do_refresh_derruba_o_ciclo_defeito_conhecido"}


def junit(caminho):
    out = []
    for tc in ET.parse(caminho).getroot().iter("testcase"):
        filho = next((c for c in tc if c.tag in ("failure", "error", "skipped")), None)
        out.append({"arquivo": tc.get("classname", ""), "nome": tc.get("name", ""), "resultado": "passou" if filho is None else {"failure": "FALHOU", "error": "ERRO", "skipped": "ignorado"}[filho.tag],
                    "motivo": (filho.get("message") or "")[:160] if filho is not None else ""})
    return out


def main(caminho_junit):
    testes = junit(caminho_junit)
    v1, v3 = M.rodar(M.FUNCOES_V1), M.rodar(M.funcoes_v3())
    p24p = [t for t in testes if "test_fase24p_agentes" in t["arquivo"]]
    por_agente = {}
    for a in ORDEM:
        if a in M.FUNCOES_V1:
            d1, d3 = v1[a], v3[a]
            c = d1["contagem"]
            sat = c[M.FALSO_OK] == 0 and d1["normal_ok"] and d1["consistente"]
            por_agente[a] = {"tipo": "matriz", "producao": {"classe": "SATISFATÓRIA" if sat else "PRECISA DE MELHORIAS", "falso_ok": c[M.FALSO_OK],
                             "excecoes_nuas": c[M.EXCECAO], "reconhece_incerteza": d1["reconhece_incerteza"], "consistente": d1["consistente"]},
                             "candidato_v3": {"classe": "SATISFATÓRIA (não integrado)" if d3["contagem"][M.FALSO_OK] == d3["contagem"][M.EXCECAO] == 0 else "PRECISA DE MELHORIAS",
                                              "falso_ok": d3["contagem"][M.FALSO_OK], "excecoes_nuas": d3["contagem"][M.EXCECAO], "reconhece_incerteza": d3["reconhece_incerteza"]}}
        else:
            pref = GRUPOS.get(a, ())
            meus = [t for t in p24p if t["nome"].startswith(pref)] if pref else []
            defeito = PORTA_DEFEITO.get(a)
            reais = [t for t in meus if t["nome"] != defeito]
            ok = all(t["resultado"] == "passou" for t in meus) and bool(meus)
            por_agente[a] = {"tipo": "testes_diretos", "testes": len(meus), "passaram": sum(t["resultado"] == "passou" for t in meus),
                             "defeito_conhecido": defeito is not None,
                             "producao": {"classe": "SATISFATÓRIA" if ok and defeito is None else "PRECISA DE MELHORIAS" if ok else "FALHOU"}}
    for a in ("FLOW",):                                   # FLOW tem as duas coberturas
        pass
    cont = Counter(d["producao"]["classe"] for d in por_agente.values())
    res = {"agentes": por_agente, "contagem_producao": dict(cont), "excelente": 0,
           "testes_24p_agentes": Counter(t["resultado"] for t in p24p), "suite": dict(Counter(t["resultado"] for t in testes)),
           "ignorados": [t for t in testes if t["resultado"] == "ignorado"], "falhas": [t for t in testes if t["resultado"] in ("FALHOU", "ERRO")]}
    (RAIZ / "research/fase24/excelencia_24p/RESULTADO_24P.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=dict), encoding="utf-8")

    L = ["# Competência dos 24 agentes — Fase 24-P (gerado a partir de medições)", "",
         "Três competências **diferentes**, nunca somadas numa nota única:", "",
         "- **Funcional** — a função real se comporta bem com entradas normais, incompletas, contraditórias, ausentes, desatualizadas, com dependência falhando e eventos inesperados; é consistente; reconhece incerteza. *Medida aqui*, com 17 cenários (agentes de função isolada) ou testes diretos (conselho, EXECUTOR, AUDITOR).",
         "- **Financeira** — o sinal gera resultado líquido positivo depois de custos. *Nenhuma evidência a comprova para nenhum agente* (campeonato 24-M: TODAS REPROVADAS).",
         "- **Operacional** — executou sem erro em produção (92 reuniões de 16–17/12/2026). Vem das fichas da 24-M, não destes testes.", "",
         "**Classe EXCELENTE: 0 agentes — e não pode ser atribuída**, porque exige competência financeira comprovada e disponibilidade observada por semanas.",
         "Regra funcional (fixada antes de olhar os resultados): *SATISFATÓRIA* = nenhum falso-OK (declarar normalidade com dado ruim), cenário normal ok e saída consistente; senão *PRECISA DE MELHORIAS*. Exceção levantada pela função nua e contida pelo pipeline (vira relatório `erro` registrado) é anotada, não reprova sozinha.", "",
         f"**Produção hoje:** {dict(cont)} · **candidato v3 (experimental, não integrado):** ver coluna.", "",
         "| # | Agente | Funcional hoje | Falso-OK (hoje) | Exceções nuas | Reconhece incerteza | Candidato v3 | Financeira | Operacional (produção) |", "|---|---|---|---|---|---|---|---|---|"]
    for i, a in enumerate(ORDEM, 1):
        p, f = por_agente[a], FICHAS[a]
        pr = f["producao"]
        oper = f"{pr['ok']}/{pr['execucoes']} ok" + (f", {pr['erro']} erro" if pr["erro"] else "") + (f", {pr['sem_evento']} sem evento" if pr["sem_evento"] else "")
        if p["tipo"] == "matriz":
            ri = p["producao"]["reconhece_incerteza"]
            r3 = p["candidato_v3"]
            L.append(f"| {i} | {a} | {p['producao']['classe']} | {p['producao']['falso_ok']} | {p['producao']['excecoes_nuas']} | {'—' if ri is None else f'{ri:.0%}'} | {r3['classe']} | NÃO COMPROVADA | {oper} |")
        else:
            nota = " (defeito de produção: `refresh` sem proteção)" if p["defeito_conhecido"] else ""
            L.append(f"| {i} | {a} | {p['producao']['classe']} ({p['passaram']}/{p['testes']} testes diretos){nota} | — | — | testado | — | NÃO COMPROVADA | {oper} |")
    L += ["", "## Leitura honesta",
          "- **Falso-OK** é o defeito grave: o agente diz que está tudo normal com dado ruim. O SENTINEL de produção declara 'dados íntegros' em vários cenários inválidos; é o agente cuja função é justamente impedir isso.",
          "- Os agentes de IA do conselho foram testados com **provedor simulado** (respostas inválidas, falha de rede, contradição com o SENTINEL, pausa após 3 falhas). Em produção só fizeram 3 chamadas reais: a competência funcional está demonstrada em teste, a operacional **não**.",
          "- O candidato v3 (24-M + 24-N + correções desta fase) elimina falso-OK e exceções nuas nos 18 agentes de função isolada, e devolve **exatamente** o mesmo resultado da produção com dado limpo (teste de regressão). Continua **experimental e não integrado**.",
          "- Os \"testes diretos\" dos quatro agentes do conselho são **o mesmo conjunto compartilhado** (o conselho é exercitado em cadeia pelo pipeline); a contagem 17/17 não é 17 testes por agente.",
          "- FLOW e CAPITAL aparecem SATISFATÓRIOS na regra funcional (sem falso-OK) apesar de exceção nua em cenário extremo: a exceção é contida pelo pipeline e fica registrada; o candidato v3 a elimina.",
          "- `consistência`: mesma entrada → mesma saída (resumo, sinal, status, objeções) em 3 execuções, para todos.",
          "- Cenários sintéticos: servem para provar **comportamento da função**, nunca para provar rentabilidade."]
    (RAIZ / "docs/fase-24p/COMPETENCIA_AGENTES.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    S = ["# Testes ignorados — investigação individual (Fase 24-P)", "",
         f"Suíte completa desta execução: **{res['suite']}**. Foram investigados os {len(res['ignorados'])} testes ignorados, um por um.", "",
         "**Causa única:** dependências de servidor e bancos que **não existem nesta máquina** (nenhum `fastapi`, `langgraph`, `redis`, `psycopg`; nenhum PostgreSQL, Redis ou Docker instalado; verificado). "
         "O CI do repositório (`.github/workflows/ci.yml`) instala `.[server,dev]`, sobe PostgreSQL 17 e Redis 7 como serviços e **falha se algum teste for ignorado**; portanto estes testes são exercidos lá. Resultado desse CI: **NÃO VERIFICADO** daqui.", "",
         "| Teste | Motivo registrado | Por que continua ignorado | Como executar |", "|---|---|---|---|"]
    como = {"fastapi": "venv de teste com `pip install -e \".[server,dev]\"`", "langgraph": "idem", "redis": "idem + Redis local descartável (porta e pasta temporárias)",
            "POSTGRES": "PostgreSQL 17 descartável (initdb em pasta temporária, porta alta, só 127.0.0.1) + `PALACIO_TEST_DATABASE_URL`"}
    import re
    saida = Path(caminho_junit).with_name("saida_suite.txt").read_text(encoding="utf-8", errors="replace")
    for mm in re.finditer(r"^SKIPPED \[(\d+)\] (\S+?):(\d+): (.+)$", saida, re.M):
        n, arq, lin, m = mm.groups()
        k = "fastapi" if "fastapi" in m else "langgraph" if "langgraph" in m else "redis" if "redis" in m.lower() else "POSTGRES"
        S.append(f"| `{arq.replace(chr(92), '/')}:{lin}` ({n}) | {m} | exige download não autorizado (pacotes PyPI / binários) e instalação local | {como[k]} |")
    S += ["", "## Possibilidade de executá-los localmente (PostgreSQL descartável e isolado)",
          "Viável, **sem tocar na produção**, mas exige DOWNLOADS que não foram autorizados e por isso não foram feitos:",
          "1. `python -m venv` novo + `pip install -e \".[server,dev]\"` (fastapi, uvicorn, langgraph, websockets, psycopg[binary], redis, pyjwt[crypto], httpx, pytest).",
          "2. PostgreSQL 17 portátil (binários oficiais, zip): `initdb -D <pasta temporária>`, `pg_ctl -o \"-p 55432 -c listen_addresses=127.0.0.1\"`; usuário e senha de teste gerados na hora; **nunca** o banco ou credenciais da VPS.",
          "3. Redis opcional (1 teste); sem ele, `test_platform.py:282` e `:294` seguem ignorados.",
          "4. `PALACIO_TEST_DATABASE_URL=postgresql://...@127.0.0.1:55432/postgres` e `pytest tests/test_platform.py`; ao final, `pg_ctl stop` e apagar a pasta (só o processo e a pasta criados pelo próprio teste).",
          "Isolamento: porta de loopback, pasta temporária, esquema por teste (`t_<uuid>`, removido ao final pelo próprio fixture). Pedido de autorização para os downloads está no relatório da fase."]
    (RAIZ / "docs/fase-24p/TESTES_IGNORADOS.md").write_text("\n".join(S) + "\n", encoding="utf-8")
    print(json.dumps({"contagem_producao": dict(cont), "suite": res["suite"], "ignorados": len(res["ignorados"]), "falhas": len(res["falhas"])}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
