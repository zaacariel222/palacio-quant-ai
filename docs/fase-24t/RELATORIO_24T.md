# Fase 24-T — Validação da inteligência real dos agentes

Branch `claude/fase-24t-inteligencia-real` (a partir de 24-S). **Sem alteração de produção, sem aplicar M1/M3/M5, sem merge/deploy, sem agendamento persistente, sem credencial tocada, sem Ollama adicional, sem dinheiro real.**

## Resposta curta
**A etapa paga NÃO foi executada**: o ambiente do assistente não tem credencial Anthropic e não usei a da produção nem a chave exposta. Gasto da avaliação: **US$ 0,00**. **A inteligência dos 6 agentes continua NÃO VERIFICADA.** Tudo o que precisa existir para executá-la com segurança está pronto, testado e congelado; falta apenas a chave no *seu* terminal.

## Entregas
| Missão | Estado | Evidência |
|---|---|---|
| 1 Bateria complementar | **Feita** (12 dimensões, 180 itens inéditos, critérios congelados por hash, holdout disjunto de 180, referência determinística e controles) | `AVALIACAO_COGNITIVA.md`; 29 testes novos |
| 2 Avaliação dos 6 agentes | **Pronta, não executada** (sem credencial) | `INTELIGENCIA_6_AGENTES.md`; runner e analisador testados |
| 3 Melhoria das instruções | **Hipóteses v2 escritas, não validadas** (sem respostas para basear); holdout preservado | `prompts_t.py`, 8 testes |
| 4 Prontidão da sombra | **Feita** (consumo, isolamento, interrupção, critérios, custos, riscos) | `PRONTIDAO_SOMBRA.md` |
| 5 Viabilidade econômica | **Feita** (custos de pesquisa/compartilhados/atribuíveis; alternativas) | `CUSTO_REAL.md` |

## Achados verificáveis
1. **Orçamento existe:** produção usou US$ 0,60 no mês (limite US$ 5) e US$ 0,007 hoje (limite US$ 0,50) — medido em leitura de `ai_calls`. Mas **15/12 chegou a US$ 0,454** (91% do teto diário) sozinha: avaliação paga só em dia de produção baixa.
2. **Sonnet responde por 90% do gasto de IA da produção** (48 de 182 chamadas) — o maior alvo de redução de custo, sujeito a avaliação de qualidade que esta fase não autoriza (só Haiku).
3. **A bateria nova ainda é resolvida em 94% por software determinístico** (só "contestação" resiste: 33%). Ela mede confiabilidade/honestidade/grounding, **não** bom julgamento de mercado. Limitação registrada sem maquiagem.
4. **Controle de gastos da avaliação testado:** só Haiku; sem chave ⇒ zero chamada; reserva do custo máximo antes de cada chamada; limites diário/mensal incluem o consumo da produção; retomada sem repetir; pior caso total US$ 0,305 < 0,84.

## O que você precisa fazer para liberar a execução (ou o que escolher)
Rodar no **seu** PowerShell (a chave nunca passa por mim nem vai para arquivo):
```powershell
$env:ANTHROPIC_API_KEY = "<chave Anthropic de uso desta avaliação>"
python research/fase24/excelencia_24t/rodar_pago_t.py --autorizado-24t --producao-hoje-usd <X> --producao-mes-usd <Y>
```
com X e Y = consumo da produção hoje/mês (hoje: 0,0066 / 0,6027 às 18/12). Repetir em dias seguintes até o runner informar conclusão. Depois, devolva o resultado (`livro_pago_t.jsonl`) e eu analiso e atualizo os documentos. Atenção: a chave exposta anteriormente deve ser considerada comprometida e **não** deve ser reutilizada; use uma chave nova.

## Limites vigentes respeitados
US$ 0,84 adicional; US$ 0,50/dia e US$ 5/mês totais; apenas Haiku; uma repetição; nenhum limite aumentado.

## Evidência de testes
Ver rodapé "Testes" (preenchido após a execução da suíte completa).

## Testes
Local (Windows, PostgreSQL 16 + Redis 5 descartáveis): **833 passed, 0 skipped, 0 falhas** (804 de 24-S + 29 novos).
- Linux CI (run 50238591502, commit `35978ef`; PostgreSQL 17 + Redis 7): **833 passed, 0 ignorados, 0 falhas**; contêiner 16/16.
