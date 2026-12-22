# Auditoria Independente — Experimento E1 Fatorial (`claude/e1-fatorial` @ `3dc949c`)

- **Data da auditoria:** `2026-12-22T08:27:00-03:00` (`2026-12-22T11:27:00Z`)
- **Commit auditado:** `3dc949c` (publicado em `2026-12-22 08:14:09 BRT`; mesclado em `claude/integracao-m9-m10-m11` @ `20b5402` às `08:14:48 BRT`)
- **SHA-256 de `e1f_protocolo.json` conferido:** `SIM` (`f35e0d23...2e7f`)
- **Chamadas pagas executadas:** `0`
- **Parecer:** `DESENHO_APROVADO_METODOLOGICAMENTE_COM_PENDENCIAS_PRE_EXECUCAO`

## Verificação dos 11 Critérios

- **1_quantidade_exercicios** (`CONFIRMADA`): Piloto: 24 itens inéditos (12 matemática + 12 calibração). Principal: 80 itens inéditos (40 matemática + 40 calibração), disjuntos do piloto e de 24t-A / 24t-HOLDOUT (semente e1f-2026-12-22).
- **2_quantidade_agentes** (`CONFIRMADA_COM_RESSALVA`): Piloto: 1 agente (MAGNUS). Principal: 3 agentes (MAGNUS, CHALLENGER, SUPERVISOR — pior acerto aritmético na 24-T: 55/90 = 61,1%). Ressalva: em produção (config/models.yaml), MAGNUS e CHALLENGER usam claude-sonnet-5-5, mas o experimento testa todos em claude-haiku-5-5 (limitação científica declarada na seção 3).
- **3_quantidade_chamadas** (`CONFIRMADA`): Piloto (24×1×4 braços A,B,C,F): 144 esperadas (1+1+2+2 = 6/item), 192 máximo (1+1+3+3 = 8/item). Principal 2×2 (80×3×4 braços A,B,C,BC): 1.440 esperadas / 1.920 máx. Principal completo (6 braços): 2.400 esperadas / 3.360 máx.
- **4_modelo_utilizado** (`CONFIRMADA_COM_RESSALVA`): claude-haiku-5-5 constante em todos os braços (mesmo da 24-T). Preço interno em config/models.yaml = US$ 0,10 entrada / US$ 0,50 saída por 1M tokens. Ressalva crítica: validar tarifário real cobrado pela API Anthropic para o ID exato do modelo antes de autorizar gasto.
- **5_independencia_variaveis** (`CONFIRMADA`): Corrige a mistura de 3 variáveis do E1 original. A, B, C, BC formam 2×2 puro (Ordem × Ferramenta), isolando H_ordem (P1: B−A) e H_ferramenta (P2: C−A); D−C (P3) isola H_instrução condicionada à ferramenta; F−A (P4) replica o pacote original. Limitações científicas declaradas: não testa instrução sem ferramenta (braço G), mantém limite de 30 palavras em B, e P3 está subpotente com 80 itens (poder 0,16 para +6 pp; 0,47 para +10 pp).
- **6_separacao_grupos** (`CONFIRMADA`): Desenho pareado intra-item×agente (mesmos itens nos 6 braços), com braços embaralhados dentro de cada item×agente (semente fixa) para evitar confusão com deriva temporal. Piloto (primeiros 12/dim) e principal (40 seguintes/dim) são estritamente disjuntos.
- **7_criterios_interrupcao** (`CONFIRMADA_COM_RESSALVA`): Protocolo exige conferência de e1f_protocolo.sha256 antes de qualquer chamada, reserva do custo máximo via Guarda (pago_t.py, teto diário padrão US$ 0,10), parada após 5 falhas consecutivas de rede (retomável via livro append-only) e critérios operacionais de passagem do piloto (JSON inválido <= 10% em B/C/F, ferramenta chamada >= 80% em F, tokens/chamadas <= 1,5× premissas). Ressalva: o executor de chamadas ainda não existe no commit 3dc949c.
- **8_orcamento_esperado** (`CONFIRMADA_MATEMATICAMENTE_COM_RESSALVA_TARIFA`): Recálculo independente reproduz exatamente os números sob config/models.yaml (0,10/0,50 USD/MTok): Piloto = US$ 0,0261 (arredondado US$ 0,026); Principal 2×2 = US$ 0,2452; Principal 6 braços = US$ 0,4439; E1 original corrigido para 2 chamadas no pacote = US$ 0,0881. Premissas dos braços com ferramenta ainda não medidas (objetivo do piloto). Sensibilidade 10× (US$ 1,00/US$ 5,00): piloto = US$ 0,2608.
- **9_orcamento_maximo** (`CONFIRMADA_MATEMATICAMENTE_COM_RESSALVA_TARIFA`): Recálculo independente reproduz exatamente o pior caso sob config/models.yaml (entrada +30%, 700 tokens saída/item×braço, 3 chamadas nos braços com ferramenta): Piloto = US$ 0,0525 (arredondado US$ 0,053); Principal 2×2 = US$ 0,5212; Principal 6 braços = US$ 0,8522; E1 original = US$ 0,1685. Sensibilidade 10× (US$ 1,00/US$ 5,00): pior caso do piloto = US$ 0,5249.
- **10_existencia_autorizacao** (`CONFIRMADA`): Estado explícito no protocolo e no MD: PREPARADO, NÃO EXECUTADO, 0 chamadas pagas. Exige nova autorização formal e chave do fundador (o orçamento 24-T de US$ 0,84 foi para outra avaliação).
- **11_possibilidade_contaminacao** (`CONTROLADA_COM_RESSALVAS`): Itens inéditos disjuntos de 24t-A e 24t-HOLDOUT; piloto disjunto do principal; só hashes dos itens no protocolo (sem gabaritos); protocolos anteriores congelados e protegidos por SHA-256; calculadora AST genérica sem acesso ao enunciado; ordem dos braços embaralhada. Ressalvas para o futuro executor: garantir isolamento stateless total de histórico/memória entre braços e nunca reutilizar os 24 itens do piloto na análise confirmatória do principal.

## Recálculo Independente de Orçamentos

Sob `config/models.yaml` (`claude-haiku-5-5`: US$ 0,10 entrada / US$ 0,50 saída por milhão de tokens; base 24-T: 473,95 entrada / 229,05 saída):

| Desenho | Pares | Chamadas esp. (máx) | Custo esperado | Custo máximo |
|---|---:|---:|---:|---:|
| `PILOTO_A_B_C_F` | 24 | 144 (192) | **US$ 0.0261** | **US$ 0.0525** |
| `E1_original_A_vs_pacote` | 153 | 459 (612) | **US$ 0.0881** | **US$ 0.1685** |
| `PRINCIPAL_FATORIAL_2x2_A_B_C_BC` | 240 | 1440 (1920) | **US$ 0.2452** | **US$ 0.5212** |
| `PRINCIPAL_COMPLETO_6_BRACOS` | 240 | 2400 (3360) | **US$ 0.4439** | **US$ 0.8522** |

### Alerta de Sensibilidade Tarifária (`PEND-CLD-010`)
- Caso o tarifário real cobrado pela API Anthropic para o modelo seja **US$ 1,00 entrada / US$ 5,00 saída por milhão de tokens** (10× o valor de `config/models.yaml`), o piloto passa para **US$ 0.2608** esperado e **US$ 0.5249** no pior caso.
- Validar o tarifário real da conta Anthropic e implementar o executor com `Guarda` (`PEND-CLD-011`) antes de qualquer autorização paga.
