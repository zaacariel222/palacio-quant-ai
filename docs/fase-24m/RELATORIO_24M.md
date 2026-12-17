# Relatório da Fase 24-M — Mega Brain, inteligência e otimização

Branch `claude/fase-24m-mega-brain` (a partir de a767da9). Tudo isolado: nada importado pelo código oficial, nada em produção,
nenhuma chamada paga, nenhum serviço reiniciado.

## Entrega solicitada (17 itens)
1. **Código/branch/arquivos:** `src/palacio/mega_brain/` (15 módulos), `research/fase24/mega_brain_24m/`, `tests/test_fase24m_*.py`, `docs/fase-24m/`.
2. **Commits:** e8d26a6, d507b20, fdfb52e, 67edde4 e os seguintes (ver `git log`).
3. **Testes:** suíte completa 282 passaram, 17 ignorados, 0 falharam (112 s); os 17 já eram ignorados antes da fase.
4. **ORACLE:** replay com 112 reuniões reais reproduz exatamente as 32 falhas de produção; modelo novo 0 falhas, −64,8 % de tokens (estimativa; cenários pessimistas −54,2 % e −30,7 %, pior dia 80.220 < 100.000). Orçamento não foi aumentado.
5. **Economia:** ver `CUSTOS.md`. Custo real ≈ R$ 121/mês (VPS R$ 108,99 + IA ≈ US$ 2,1); IA local pode reduzir tokens, não o custo da VPS.
6. **Agentes:** `AGENTES.md`, `FICHAS_24_AGENTES.md`, `EXCELENCIA_24_AGENTES.md`.
7. **Conselho:** `MEGA_BRAIN.md`; **resultado:** C perde menos que A (−3,70 % × −7,44 %) mas não com significância (p Holm 0,307); caixa vence todos.
8. **IA local:** qwen2.5:3b em sombra na VPS (56 execuções por papel): JSON válido 32–53 de 56, 0–1 números inventados, 88–200 s; inviável para decisão, razoável para triagem. Não se instalou nada.
9. **Custos:** `CUSTOS.md` (cenários US$ 5/10/20/50/100).
10. **Limitações:** abaixo.
11. **Memória experimental:** SQLite só de acréscimo, cadeia de hashes, bloqueio de UPDATE/DELETE, consulta só com dados anteriores ao instante (sem vazamento).
12–15. Ver seções abaixo.
16. **Próximo passo recomendado:** esperar o fim do teste oficial (15/01/2027), decidir a VPS antes de 14/01, depois sombra do ORACLE em lote.
17. **Pesquisa:** critérios pré-registrados (hash b9e72087…) antes das execuções; ver `VALIDACAO.md` e `CAMPEONATO_ARQUITETURAS.md`.

## Limitações
- Período exploratório já examinado; sem fora da amostra (holdout a partir de 16/12/2026 intocado).
- Tokens do ORACLE novo: estimativa. Competência real dos agentes de IA: não medida. B (IA) não reproduzível sem chamadas pagas.
- Conselho calibrado pior que o acaso (Brier 0,2727).
- Nenhuma evidência de rentabilidade líquida.

## 12. Melhorias que exigem autorização (nenhuma foi aplicada)
| # | Melhoria | Quando | Custo | Quem decide |
|---|---|---|---|---|
| 1 | Integrar o ORACLE otimizado no worker (uma chamada por hora para BTC+ETH, só notícias novas, ritmo diário) | depois de 15/01/2027 | zero (reduz tokens) | dono |
| 2 | Medir os tokens reais do prompt em lote (1 dia em sombra, mesmo teto de US$ 0,50/dia) | depois de 15/01 | < US$ 0,02/dia | dono |
| 3 | Desligar a renovação automática do Ecommerce Growth (R$ 24,99/mês) se não servir a outro projeto | antes de 14/01 | economia | dono |
| 4 | Renovar a VPS antes de 14/01 13:24 UTC (o teste oficial termina 15/01) | **até 14/01** | R$ 108,99/mês | dono |
| 5 | Ligar o conselho Mega Brain em sombra no núcleo (só registrar, sem decidir) | depois de 15/01 | zero | dono |
| 6 | Instalar Ollama/um modelo no PC para medir a IA local fora da produção | qualquer momento | zero (download) | dono |
| 7 | Painel executivo no front-end (branch separada, sem substituir telas) | depois da aprovação do layout | zero | dono |

## 13. Riscos de integração
- **ORACLE:** os tokens do lote são estimativa; se o lote real for maior que o cenário pessimista (191,6 mil tokens em
  3 dias), o ritmo diário adia chamadas em vez de estourar a cota — o pior caso é mais horas cobertas por regras.
- **Mudança de formato:** o ORACLE passaria a devolver análise por notícia; o SUPERVISOR lê hoje um resumo por ativo.
  `sintese(symbol)` mantém o formato de resumo, mas precisa de teste de contrato antes da integração.
- **Conselho:** integrá-lo como filtro reduziria operações; isso **não** está autorizado e o resultado exploratório não
  sustenta (ver seção 6). Só sombra.
- **Memória:** SQLite local; na produção, precisaria de volume persistente e de backup (o backup atual não a cobre).
- **Teste oficial:** qualquer integração antes de 15/01 contaminaria a avaliação de 30 dias. Por isso nada foi integrado.

## 14. Plano de integração (proposto, após 15/01 e autorização)
1. Branch nova a partir da main aprovada; ORACLE otimizado atrás de variável `PALACIO_ORACLE_LOTE=0` (desligado).
2. Testes de contrato do formato de saída + suíte completa.
3. Sombra de 72 h: o worker roda o antigo (decide) e o novo (só registra); comparar tokens reais, cobertura e falhas.
4. Critério pré-registrado: 0 falhas por cota, tokens ≤ 100 mil/dia, nenhuma mudança de decisão final.
5. Só então trocar o valor da variável, com o dono presente.

## 15. Plano de reversão
- Toda a 24-M está em `src/palacio/mega_brain/` e `research/fase24/mega_brain_24m/`, sem import pelo código oficial:
  reverter = não fazer merge, ou `git revert` dos commits da branch.
- Na integração futura: voltar `PALACIO_ORACLE_LOTE=0` (sem reiniciar dados), ou reimplantar a imagem anterior
  (procedimento de deploy da 21-B). A memória experimental é separada e pode ser simplesmente ignorada.
