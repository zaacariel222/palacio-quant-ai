"""Gera as tabelas de docs/homologacao/M10_CALCULADORA_AMOSTRA.md a partir do JSON (nada digitado à mão)."""
import json
from pathlib import Path

import ic_amostra as A

RAIZ = Path(__file__).resolve().parents[3]
J = json.loads((RAIZ / "docs/homologacao/dados/m10_calculadora_amostra.json").read_text(encoding="utf-8"))
COLS = ["D_min", "2%", "5%", "10%", "20%", "D_max"]


def tabela(alvo, teste):
    L = ["| acc. inicial | melhoria | D possível (min–max) | " + " | ".join(COLS) + " |", "|---|---|---|" + "---|" * len(COLS)]
    for c in J["cenarios"]:
        if c["poder_alvo"] != alvo:
            continue
        lim = c["limites"]
        if not lim["viavel"]:
            L.append(f"| {c['acc0']:.0%} | {c['delta']*100:.0f} pp | inviável (acc+melhoria > 100%) |" + " — |" * len(COLS)); continue
        d = {l["D_rotulo"]: l[teste]["n_min"] for l in c["por_discordancia"]}
        L.append(f"| {c['acc0']:.0%} | {c['delta']*100:.0f} pp | {lim['D_min']*100:.0f}%–{lim['D_max']*100:.0f}% | " + " | ".join(str(d.get(k, "—")) for k in COLS) + " |")
    return "\n".join(L)


def tabela_formula(alvo=0.8):
    L = ["| melhoria | D | n da fórmula padrão | discordâncias esperadas | poder real (teste exato) | poder real (McNemar assint.) | tamanho real do McNemar assint. | n exato necessário |", "|---|---|---|---|---|---|---|---|"]
    vistos = set()
    for c in J["cenarios"]:
        if c["poder_alvo"] != alvo or not c["limites"]["viavel"]:
            continue
        for l in c["por_discordancia"]:
            chave = (c["delta"], l["D"])
            if chave in vistos or l["D_rotulo"] in ("D_max",) or l["D"] > 0.1:
                continue
            vistos.add(chave); f = l["na_formula_padrao"]
            L.append(f"| {c['delta']*100:.0f} pp | {l['D']:.0%} | {f['n']} | {f['discordancias_esperadas']} | {f['poder_exato_do_teste_exato']:.3f} | {f['poder_do_assintotico']:.3f} | {f['tamanho_real_do_assintotico']:.3f} | {l['exato']['n_min']} |")
    return "\n".join(L)


def mc_resumo():
    p, t = [], []
    for c in J["cenarios"]:
        for l in c.get("por_discordancia", []):
            for te in A.TESTES:
                p.append((te, abs(l[te]["mc_poder"] - l[te]["poder_em_n_min"]), l[te]["mc_poder"])); t.append((te, l[te]["mc_tamanho_sob_H0"], l[te]["tamanho_exato_sob_H0"]))
    out = []
    for te in A.TESTES:
        d = [x[1] for x in p if x[0] == te]; s = [x for x in t if x[0] == te]
        out.append(f"| {te} | {len(d)} | {max(d):.4f} | {sum(d)/len(d):.4f} | {min(x[1] for x in s):.4f}–{max(x[1] for x in s):.4f} | {min(x[2] for x in s):.4f}–{max(x[2] for x in s):.4f} |")
    return "| teste | pontos | maior |MC − exato| no poder | média | tamanho MC (H0) | tamanho exato (enumeração) |\n|---|---|---|---|---|---|\n" + "\n".join(out)


def piloto():
    L = ["| melhoria δ | poder (fonte: PILOTO_AE_TETO_050.md) | poder recalculado (exato, n=86, D=30%) | poder recalculado (assintótico) |", "|---|---|---|---|"]
    for dl, ref in ((0.05, 0.09), (0.10, 0.32), (0.15, 0.67), (0.20, 0.93)):
        L.append(f"| {dl:.2f} | {ref:.2f} | {A.poder(86, 0.8, dl, 0.30, 'exato'):.3f} | {A.poder(86, 0.8, dl, 0.30, 'assint'):.3f} |")
    return "\n".join(L)


def min_discordancias():
    for N in range(1, 20):
        if A.k_critico(N, "exato", 0.05) >= 0:
            return N
    return None


if __name__ == "__main__":
    print(piloto()); print(min_discordancias())


def escrever():
    md = f"""# M10 — Auditoria matemática do tamanho de amostra para avaliações pareadas (McNemar)

SOMENTE SIMULAÇÃO / análise aritmética. Sem chamadas pagas, sem rede, sem dados de mercado. Código: `research/homologacao/inteligencia_coletiva/ic_amostra.py` (módulo + CLI, só numpy),
dados: `docs/homologacao/dados/m10_calculadora_amostra.json`, tabelas geradas por `ic_doc_amostra.py`, testes: `tests/test_m10_matematica.py`.
Reproduzir: `python research/homologacao/inteligencia_coletiva/ic_amostra.py --gerar` (semente 20261221, {J['n_simulacoes_por_ponto']} simulações por ponto, ~10 min) e `--acc 0.90 --delta 0.03 --poder 0.8 --disc 0.10` para um cenário.

## 1. Modelo e o fator decisivo: a proporção de discordâncias
Os mesmos n itens são respondidos pela versão A (acurácia `acc0`) e pela versão B (`acc0 + δ`). A tabela 2x2 tem q = P(B certa, A errada) e r = P(A certa, B errada), com **q − r = δ**.
O que decide o poder do McNemar não é δ sozinho, e sim **D = q + r** (só os pares discordantes carregam informação). Dadas as marginais, as quatro células precisam ser ≥ 0:

* ambas certas = acc0 − r ≥ 0; ambas erradas = 1 − acc0 − q ≥ 0  ⇒  **0 ≤ r ≤ min(acc0, 1 − acc0 − δ)**.
* Logo **D ∈ [δ, δ + 2·min(acc0, 1 − acc0 − δ)]**. O mínimo D = δ (nenhum item estragado, r = 0) e o máximo dependem só da acurácia inicial.
* Viável apenas se acc0 + δ ≤ 1. Caso degenerado: 95% → 100% (δ = 5 pp) obriga D = 5% exatamente (r = 0 e a B acerta tudo).
* Consequência prática: com 95% de acurácia inicial a discordância não passa de ~9% (δ = 1 pp); com 87%, chega a 25%. **Quanto maior a acurácia inicial, menos discordância é possível e menos amostra é preciso, mas a estimativa de D precisa vir dos dados.**

## 2. Testes comparados (mesma estatística condicional nos N = b + c discordantes)
* `exato`: binomial condicional bilateral (p = min(1, 2·P(X ≤ min(b,c)), X ~ Bin(N, 1/2)). Tamanho garantido ≤ 5%.
* `assint`: McNemar (b − c)²/(b + c) contra qui-quadrado 1 gl (z = 1,96).
* `assint_cc`: McNemar com correção de continuidade (|b − c| − 1)²/(b + c).
* **Poder por enumeração exata** (soma sobre N ~ Bin(n, D) e b ~ Bin(N, q/D)), não por aproximação normal; fórmula padrão = Connor (1987): n = (z_(α/2)·√D + z_β·√(D − δ²))² / δ².
* O poder do teste exato tem dente de serra em n; `n_min` é o menor n com poder ≥ alvo e `n_robusto` (no JSON) o menor n após o qual o poder fica ≥ alvo na janela seguinte.

Mínimo de discordâncias para o teste exato conseguir rejeitar a 5%: **{min_discordancias()}** (6 discordâncias todas a favor da B dão p = 2/64 = 0,031; com 5, o menor p possível é 0,0625). Esta é a razão de fundo pela qual a fórmula padrão falha para D pequeno: ela assume que (b − c) é normal, o que é falso com poucas discordâncias.

## 3. n necessário (teste exato, alfa 5%, poder 80%): pares de itens
Colunas: discordância no mínimo possível (D_min = δ), 2%, 5%, 10%, 20% e no máximo possível (D_max). "—" = o valor não cabe nos limites do cenário.

{tabela(0.8, 'exato')}

### Poder 90% (teste exato)
{tabela(0.9, 'exato')}

### McNemar assintótico sem correção (80%): note os n MENORES para D pequeno, onde o teste é anticonservador
{tabela(0.8, 'assint')}

### McNemar com correção de continuidade (80%)
{tabela(0.8, 'assint_cc')}

(As tabelas de 90% para os dois testes assintóticos estão no JSON: campo `cenarios[*].por_discordancia[*].assint|assint_cc`.)

Comparação com avaliar as versões em itens DIFERENTES (duas proporções independentes) está no JSON (`n_independente_por_grupo`): por exemplo 90% → 93% com 80% de poder exigiria 1.356 itens por grupo; o pareamento com D = 10% exige 920 pares (e com D = 5%, 463). O pareamento só ajuda se D for pequeno; com D = D_max a vantagem diminui.

## 4. Onde a fórmula padrão falha
Poder e tamanho reais no n dado pela fórmula (80% de poder-alvo; amostra: δ e D até 10%):

{tabela_formula(0.8)}

Leitura: (a) com D pequeno a fórmula subestima o n exato em até ~8% (D = δ: 783 contra 790; D = 5% e δ = 1 pp: 3.923 contra 4.086, poder real 0,78; δ = 5 pp e D = 10%: 312 contra 337, poder real 0,76); (b) o McNemar assintótico aprova n menores (ex.: 551 contra 790 em D = δ = 1 pp) porque no regime de ~8 discordâncias o qui-quadrado não vale: o p assintótico é menor que o exato; (c) com D = δ o teste exato é muito conservador (tamanho 1,8% em vez de 5%) e o poder-alvo só é atingido porque todas as discordâncias favorecem a B, hipótese irreal; (d) a pergunta "n para detectar +1 pp" não tem resposta única: de 790 a ~19.800 pares conforme D varie de 1% a 25%.

## 5. Validação Monte Carlo
Para cada ponto (cenário, D, teste) foram simuladas {J['n_simulacoes_por_ponto']} tabelas multinomiais (semente {J['semente']}) no `n_min` encontrado: o poder simulado reproduz o poder exato dentro do erro de Monte Carlo (EP ≈ 0,003), e o tamanho sob H0 (q = r = D/2) confere com a enumeração.

{mc_resumo()}

## 6. Conferência independente de números do repositório
`PILOTO_AE_TETO_050.md` informa, para 86 pares e 30% de discordância, poder 0,09 / 0,32 / 0,67 / 0,93 para δ = 0,05 / 0,10 / 0,15 / 0,20. Recalculado aqui por enumeração exata (confere até a 3ª casa) e, para contraste, pelo McNemar assintótico (superestima o poder):

{piloto()}

## 7. Estimativas do Grok / ChatGPT
**Não há texto nem tabela do Grok sobre tamanho de amostra pareada no repositório** (procurado em `docs/homologacao/*GROK*`, `AUDITORIA_RECOMENDACOES_GROK.md`, `docs/finalizacao/*GROK*`, documentos do piloto A/E); a única estimativa afim é a do `PILOTO_AE_TETO_050.md`, confirmada acima. Portanto **os números do Grok não foram comparados nem inventados: NÃO VERIFICADO**. Para comparar, rode a CLI com os parâmetros da tabela dele e compare `n_min` e o n da fórmula padrão; qualquer célula com n abaixo do `n_min` exato do cenário (ou com D fora de [D_min, D_max]) é inconsistente.
Sinais úteis para detectar inconsistência numa tabela alheia: (i) n igual para todas as acurácias iniciais com o mesmo δ e D (isso só é possível quando D é fixado, caso D = δ); (ii) D menor que δ ou maior que o limite de §1; (iii) n incompatível com a fórmula de Connor dado o D declarado.

## 8. Limites desta auditoria
Itens independentes (sem correlação por molde: com agrupamento por molde, o n efetivo cai); mesma discordância D para todas as dimensões; o D real do projeto não foi medido (NÃO VERIFICADO), por isso o cenário prudente é D_max e o otimista D_min. Duas versões do mesmo modelo avaliadas por 1 repetição ignoram a variabilidade da própria resposta (temperatura): o D real inclui ruído de amostragem do modelo, que aumenta D.
"""
    (RAIZ / "docs/homologacao/M10_CALCULADORA_AMOSTRA.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    escrever()
