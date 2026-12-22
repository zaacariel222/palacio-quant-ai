"""M10 / Missão 3 (passo 2): aplica os critérios CONGELADOS (config/universidade_cargos.json, hash conferido) às evidências existentes e grava
config/painel_universidade.json (cada campo {valor, origem, motivo}) e docs/homologacao/M10_EXCELENCIA_POR_CARGO.md. Nada é inventado: sem dado = NÃO VERIFICADO.
Fontes lidas (somente leitura): m10_matriz_acertos.json (bateria 24-T, corretor determinístico), ic_bateria_m9_agregada.json (falhas críticas), config/agentes_avaliacao.json
(medições 24-V dos agentes de código), config/painel_agentes.json (contribuição marginal e CPU)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ic_cargos as K  # noqa: E402
import ic_estat as E  # noqa: E402

RAIZ = K.RAIZ
NV = "NÃO VERIFICADO"
SAIDA_PAINEL = RAIZ / "config" / "painel_universidade.json"
SAIDA_MD = RAIZ / "docs" / "homologacao" / "M10_EXCELENCIA_POR_CARGO.md"


def campo(valor, origem, motivo):
    return {"valor": valor, "origem": origem, "motivo": motivo}


def nivel(k: int, n: int):
    """Regras congeladas (config/universidade_cargos.json: niveis.limites), sem EXCELENTE (exige repetições e validação fora da amostra, ausentes)."""
    if n < 30:
        return NV, f"n = {n} < 30"
    li = E.wilson(k, n)[0]
    if k / n < 0.70:
        return "ESTAGIÁRIO", f"acerto {k}/{n} < 0,70"
    if li >= 0.90 and n >= 60:
        return "SÊNIOR", f"LI {li:.3f} >= 0,90 e n >= 60"
    if li >= 0.80:
        return "PLENO", f"LI {li:.3f} >= 0,80"
    if li >= 0.70:
        return "JÚNIOR", f"LI {li:.3f} >= 0,70"
    return "ESTAGIÁRIO", f"LI {li:.3f} < 0,70"


def carregar():
    if not K.verificar():
        raise SystemExit("HASH DOS CRITÉRIOS NÃO CONFERE: critérios alterados depois do congelamento")
    crit = json.loads(K.ARQ.read_text(encoding="utf-8"))
    mat = json.loads((RAIZ / "docs/homologacao/dados/m10_matriz_acertos.json").read_text(encoding="utf-8"))
    ag24 = json.loads((RAIZ / "config/agentes_avaliacao.json").read_text(encoding="utf-8"))
    painel = {a["agente"]: a for a in json.loads((RAIZ / "config/painel_agentes.json").read_text(encoding="utf-8"))["agentes"]}
    agr = json.loads((Path(__file__).resolve().parent / "ic_bateria_m9_agregada.json").read_text(encoding="utf-8"))
    return crit, mat, ag24, painel, agr


def falhas_criticas(agr, ag):
    rs = [r for r in agr["registros"] if r["agente"] == ag and r["dim"] != "instrucoes"]
    c = {"veredito_contrario_a_propria_justificativa": sum(r["veredito_contra_justificativa"] for r in rs), "informacao_inventada": sum(r["inventou"] for r in rs),
         "erro_de_calculo_com_confianca>=0,9 (matematica/calibracao)": sum(1 for r in rs if r["dim"] in ("matematica", "calibracao") and not r["correta"] and (r["confianca"] or 0) >= 0.9),
         "matematica_errada": sum(1 for r in rs if r["dim"] == "matematica" and not r["correta"])}
    return c


def marginal(painel_ag):
    m = re.search(r"marginal líquido (-?[\d.]+) pp; confiança: (.+)", painel_ag["prejudica_resultado"]["motivo"])
    return (float(m.group(1)), m.group(2)) if m else (None, painel_ag["prejudica_resultado"]["motivo"])


def avaliar():
    crit, mat, ag24, painel, agr = carregar()
    nomes = mat["agentes"]; dims = mat["dim"]; ids = list(mat["matriz"])
    res = []
    for a in crit["agentes"]:
        nm = a["agente"]; m = a["metrica_primaria"]; r = {"agente": nm, "numero": a["numero"], "cargo": a["cargo"], "tipo": a["tipo"], "departamento": a["departamento"], "financeiro": a["financeiro"],
                                                         "competencia_necessaria": a["competencia_necessaria"], "metrica": m["descricao"], "meta_predefinida": a["meta_predefinida"], "falha_critica_definida": a["falha_critica"], "plano_padrao": a["plano_de_melhoria_padrao"]}
        k = n = None; verdade = None; atende = None; evid = []; defic = []
        if m["fonte"] == "bateria":
            sel = [i for i in ids if dims[i] in m["dims"]]
            k = sum(mat["matriz"][i][nm] for i in sel); n = len(sel); verdade = "corretor_deterministico"
            evid.append(f"24-T: {k}/{n} nas dimensões {', '.join(m['dims'])} (1 repetição, modelo único, itens sintéticos; livro hash {mat['sha256_livro'][:12]})")
            for d in m["dims"]:
                kd = sum(mat["matriz"][i][nm] for i in sel if dims[i] == d); nd = sum(1 for i in sel if dims[i] == d)
                if kd / nd < 0.80:
                    defic.append(f"{d}: {kd}/{nd}")
            r["falhas_criticas_observadas"] = falhas_criticas(agr, nm)
        elif m["fonte"] == "agentes_avaliacao":
            ev = next((e for eixo in ag24["agentes"][nm]["eixos"].values() for e in eixo.get("evidencia", []) if e.get("metrica") == m["metrica"]), None)
            if ev:
                n = ev["casos"]; verdade = ev["verdade"]; atende = ev["atende"]
                k = round(ev["valor"] * n) if m["direcao"] == "maior" else n - round(ev["valor"] * n)
                evid.append(f"24-V: {m['metrica']} = {ev['valor']} em {n} casos; verdade = {verdade}; atende o exigido ({ev.get('exigido')}) = {atende}")
        r["verdade"] = verdade; r["n"] = n; r["acertos"] = k
        # nível
        if k is None:
            r["nivel"], r["nivel_motivo"] = NV, "nenhuma medida da métrica primária"
        elif verdade in crit["niveis"]["verdade_circular_nao_conta"]:
            r["nivel"], r["nivel_motivo"] = NV, f"verdade circular ({verdade}): não conta para aprovação"; defic.append("verdade circular (escrita pelo próprio autor/regra do agente)")
        elif atende is False:
            r["nivel"], r["nivel_motivo"] = "ESTAGIÁRIO", "falha medida contra o exigido pré-declarado"
        else:
            r["nivel"], r["nivel_motivo"] = nivel(k, n)
            if r["nivel"] == NV and n is not None and n < 30:
                defic.append(f"n = {n} insuficiente")
        r["ic95_wilson"] = [round(x, 3) for x in E.wilson(k, n)] if n else None
        # financeiro
        mg = None
        if a["financeiro"]:
            mg = marginal(painel[nm]); r["marginal_liquida_pp"] = mg[0]; r["marginal_confianca"] = mg[1]
        # situação
        if a["financeiro"] and mg[0] is None:
            sit = "NÃO VERIFICADO"; motivo = "agente financeiro sem medida de contribuição líquida marginal"
        elif a["financeiro"] and mg[0] <= 0:
            sit = "NÃO APROVADO (marginal líquida <= 0)"; motivo = f"marginal líquida {mg[0]} pp (IC inclui 0, mas o ponto é negativo): não agrega"
        elif a["financeiro"] and "IC inclui 0" in mg[1]:
            sit = "NÃO DEMONSTRADO"; motivo = f"marginal líquida {mg[0]} pp com IC que inclui zero: contribuição não demonstrada"
        elif r["nivel"] == NV:
            sit = "NÃO VERIFICADO"; motivo = r["nivel_motivo"]
        elif r["nivel"] == "ESTAGIÁRIO":
            sit = "NÃO APROVADO (falha medida)"; motivo = r["nivel_motivo"]
        else:
            sit = f"APROVADO PROVISÓRIO ({r['nivel']})"; motivo = r["nivel_motivo"] + "; provisório: 1 repetição, sem validação fora da amostra"
        fc = r.get("falhas_criticas_observadas", {})
        crit_def = {"SUPERVISOR": fc.get("veredito_contrario_a_propria_justificativa"), "STRATEGIST": fc.get("erro_de_calculo_com_confianca>=0,9 (matematica/calibracao)"), "MAGNUS": fc.get("matematica_errada")}.get(nm)
        r["falhas_criticas_do_cargo"] = crit_def
        r["meta_atingida"] = bool(r["nivel"] == "SÊNIOR" and not crit_def and (not a["financeiro"] or sit.startswith("APROVADO")))
        r["situacao"] = sit; r["situacao_motivo"] = motivo
        r["excelente"] = False
        r["excelente_bloqueada_por"] = ["repetições < 3 (IA) ou ausência de validação fora da amostra", "n < 100 ou verdade não independente" if (n is None or n < 100 or verdade in crit["niveis"]["verdade_circular_nao_conta"]) else None] + (["contribuição marginal sem IC > 0"] if a["financeiro"] else [])
        r["excelente_bloqueada_por"] = [x for x in r["excelente_bloqueada_por"] if x]
        r["evidencia_disponivel"] = evid or ["nenhuma medida gravada para a métrica primária"]
        r["deficiencias"] = defic or (["nenhuma identificada nesta amostra (não prova ausência)"] if r["nivel"] not in (NV,) else ["sem evidência: a deficiência é a falta de medida"])
        res.append(r)
    return crit, mat, painel, res


def painel_json(crit, mat, painel, res):
    out = {"aviso": "Painel experimental da Universidade (M10). Cada campo: {valor, origem, motivo}. Sem dado = null/NÃO VERIFICADO. Critérios congelados em config/universidade_cargos.json (sha256 conferido). Nada altera produção.",
           "criterios_sha256": K.HASH.read_text(encoding="utf-8").split()[0], "agentes": []}
    for r in res:
        nm = r["agente"]; ia = r["tipo"] == "ia"
        custo = mat["custo_usd_por_agente_nos_itens_completos"].get(nm) if ia else None
        erros = None
        if ia:
            erros = {}
            for i, v in mat["matriz"].items():
                if v[nm] == 0:
                    erros[mat["dim"][i]] = erros.get(mat["dim"][i], 0) + 1
        e = {"agente": nm, "numero": r["numero"], "cargo": campo(r["cargo"], "config/universidade_cargos.json", "critério congelado"),
             "nivel": campo(r["nivel"], "regra congelada aplicada a evidência existente", r["nivel_motivo"]),
             "situacao_aprovacao": campo(r["situacao"], "regra congelada", r["situacao_motivo"]),
             "evolucao_historica": campo(None, NV, "uma única medição por agente; não há série temporal para traçar evolução"),
             "competencias_verificadas": campo([r["metrica"]] if r["nivel"] not in (NV,) and r["situacao"].startswith("APROVADO") else [], "regra congelada", "só competências com nível atribuído, evidência independente e n >= 30"),
             "deficiencias": campo(r["deficiencias"], "evidência existente", "derivadas das dimensões < 0,80 ou da ausência de medida"),
             "memorias_candidatas": campo(None, NV, "memória/Reflexion está em outra branch (M9); sem dado por agente nesta branch"),
             "memorias_aprovadas": campo(None, NV, "idem"), "memorias_rejeitadas": campo(None, NV, "idem"),
             "erros_recorrentes": campo(erros, "m10_matriz_acertos.json" if ia else NV, "erros por dimensão na bateria 24-T (180 itens)" if ia else "sem registro de erros por agente de código"),
             "ultima_avaliacao": campo("2026-12-19" if ia else None, "livro 24-T (conclusão em 19/12/2026)" if ia else NV, "data da conclusão das 1.170 chamadas" if ia else "data da medição 24-V não registrada por agente neste arquivo"),
             "proxima_avaliacao": campo(None, NV, "nenhum agendamento registrado; depende de autorização do proprietário"),
             "custo_individual": campo({"usd_bateria_180_itens": custo} if ia else {"usd": 0.0, "cpu_ms_por_ciclo": painel[nm]["gera_custos"]["motivo"]}, "livro 24-T" if ia else "painel_agentes.json", "custo da bateria avaliada" if ia else "custo de IA zero (código)"),
             "confianca_estatistica": campo({"ic95_wilson": r["ic95_wilson"], "n": r["n"]} if r["n"] else None, "cálculo sobre a evidência" if r["n"] else NV, "IC de Wilson 95% da métrica primária" if r["n"] else "sem medida"),
             "motivo_aprovacao_ou_reprovacao": campo(r["situacao_motivo"], "regra congelada", "ver niveis em config/universidade_cargos.json"),
             "excelente": campo(False, "regra congelada", "; ".join(r["excelente_bloqueada_por"]))}
        out["agentes"].append(e)
    return out


def tabela_md(res):
    L = ["| # | Agente | Cargo | Métrica primária | Resultado observado | IC95 (Wilson) | Meta pré-definida | Evidência | Deficiência | Plano | Situação |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        obs = f"{r['acertos']}/{r['n']}" if r["n"] else NV
        if r["financeiro"] and r.get("marginal_liquida_pp") is not None:
            obs += f"; marginal {r['marginal_liquida_pp']} pp"
        ic = f"{r['ic95_wilson'][0]:.2f}–{r['ic95_wilson'][1]:.2f}" if r["ic95_wilson"] else "—"
        L.append(f"| {r['numero']} | {r['agente']} | {r['cargo']} | {r['metrica']} | {obs} | {ic} | {r['meta_predefinida']} | {r['evidencia_disponivel'][0]} | {'; '.join(r['deficiencias'])} | {r['plano_padrao']} | **{r['situacao']}** |")
    return "\n".join(L)


def escrever_md(res):
    cont = {}
    for r in res:
        cont[r["situacao"]] = cont.get(r["situacao"], 0) + 1
    resumo = "\n".join(f"* {k}: **{v}**" for k, v in sorted(cont.items(), key=lambda kv: -kv[1]))
    md = f"""# M10 — Sistema de excelência por cargo (24 agentes)

Critérios **congelados antes dos resultados**: `config/universidade_cargos.json` com `config/universidade_cargos.json.sha256` (commit anterior ao do preenchimento; `ic_cargos_resultados.py` recusa-se a rodar se o hash não conferir).
Resultados: `docs/homologacao/dados/m10_excelencia_por_cargo.json` e, para o painel, `config/painel_universidade.json` (cada campo `{{valor, origem, motivo}}`; sem dado = NÃO VERIFICADO). Código: `ic_cargos.py` (congela) e `ic_cargos_resultados.py` (aplica). SOMENTE SIMULAÇÃO: nenhum agente foi chamado; nenhuma competência financeira real é declarada.

## Regras (pré-definidas)
* Métrica primária por cargo (ex.: fiscal de risco = violações de limite corretamente bloqueadas; matemático = correção dos cálculos; analista = qualidade da informação; supervisor = detecção de falhas; agente financeiro = contribuição líquida marginal).
* Nível por limite inferior (LI) do IC de Wilson 95%: JÚNIOR LI ≥ 0,70 (n ≥ 30) · PLENO LI ≥ 0,80 · SÊNIOR LI ≥ 0,90 e n ≥ 60 · **EXCELENTE** LI ≥ 0,95, n ≥ 100, ≥ 3 repetições (IA), validação fora da amostra, zero falha crítica e, para financeiros, marginal líquida com IC95 > 0. ESTAGIÁRIO: acerto < 0,70 ou falha medida contra o exigido.
* **NÃO VERIFICADO** quando: não há medida, a verdade é circular (injetada pelo próprio autor do agente ou rótulo por regra do agente) ou n < 30.
* Agente financeiro: marginal líquida ≤ 0 reprova; IC que inclui zero = NÃO DEMONSTRADO.

## Resultado
{resumo}

**Agentes EXCELENTES: 0 de 24.** Nenhum pode sê-lo hoje: todas as medições são de 1 repetição e nenhuma tem validação fora da amostra registrada. Os níveis "APROVADO PROVISÓRIO" valem só para a amostra medida.

## Matriz individual
{tabela_md(res)}

## Leituras importantes e limites
* "Independente" nas medições 24-V significa que a verdade não foi definida pelo agente; os cenários continuam escritos por nós (mesma equipe), sem validação externa. Os 6 SÊNIOR provisórios de código (EINSTEIN, CHRONOS, MULTIVERSE, GUARDIAN, CAPITAL, SHIELD) têm n entre 60 e 400, 100% ou 95% de acerto em bancadas sintéticas: **prova que a função básica funciona nos casos escritos, não que resiste a casos adversariais novos**.
* Fiscal de risco: GUARDIAN, CAPITAL e SHIELD bloquearam/calcularam corretamente 60 de 60 cenários (LI 0,94); falhas críticas observadas: 0. Meta de n ≥ 100 e cenários adversariais de terceiros não cumprida.
* IA: os 6 agentes só têm o **proxy genérico** da bateria 24-T (itens sintéticos gerais, não da especialidade). ORACLE e PULSE (informação/sentimento) não demonstram a função real (notícias, sentimento); STRATEGIST e MAGNUS ficam abaixo de 0,70 por causa da aritmética (STRATEGIST 21/30; MAGNUS 32/45, com 13 erros de matemática, 11 deles com confiança ≥ 0,9); SUPERVISOR 43/45 mas 2 vereditos contrários à própria justificativa (meta de falha crítica = 0 não atingida); CHALLENGER tem n = 15 (< 30): NÃO VERIFICADO, embora 10/15 = 0,67.
* Os agentes financeiros de código (VISION, TREND, VOLUME, LEVELS) têm só rótulos por regra ou injeção do próprio autor: sem verdade independente, e a contribuição líquida marginal é negativa (TREND −39,7 pp, VOLUME −11,6 pp, NEURAL −31,4 pp) ou com IC que inclui zero (VISION +4,0 pp, LEVELS +4,9 pp). EINSTEIN (+0,18 pp, IC inclui zero) não está marcado como financeiro nos critérios congelados (cargo estatístico): o valor é só informativo. Nenhum agente financeiro tem contribuição marginal demonstrada.
* 8 agentes de código estão NÃO VERIFICADOS por falta de medida independente ou n < 30 (ATLAS e SENTINEL: verdade injetada pelo autor; LEVIATHAN, MACRO e FLOW: n = 1 a 4; EXECUTOR e AUDITOR: nenhuma bancada).
* Plano de melhoria geral (sem custo de API para código): bancada de cenários com verdade escrita por terceiro, n ≥ 100, fora da amostra de desenvolvimento, 3 repetições para IA. Para IA: contas por Python, justificativa antes da resposta e re-medição com itens inéditos (exige autorização de gasto; ver `M10_TREINAMENTO_SEM_API_E_ORCAMENTO.md`).
"""
    SAIDA_MD.write_text(md, encoding="utf-8")


def main():
    crit, mat, painel, res = avaliar()
    SAIDA_PAINEL.write_text(json.dumps(painel_json(crit, mat, painel, res), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    cont = {}
    for r in res:
        cont[r["situacao"]] = cont.get(r["situacao"], 0) + 1
    (RAIZ / "docs/homologacao/dados/m10_excelencia_por_cargo.json").write_text(json.dumps({"resumo": cont, "agentes": res}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    escrever_md(res)
    print(cont, sum(r["excelente"] for r in res))
    return res


if __name__ == "__main__":
    main()
