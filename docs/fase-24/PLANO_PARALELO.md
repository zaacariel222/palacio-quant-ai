# Fase 24 — plano de execução paralelo (16/12/2026 → 15/01/2027)

O teste oficial (`docs/fase-24/PRE_REGISTRO.md`) continua sem mudança na estratégia, nos critérios ou na janela. Todo o trabalho abaixo roda **fora** da operação oficial:
- os contêineres são próprios, sem acesso ao banco da produção nem a nenhuma carteira;
- nada é implantado na produção sem autorização;
- dinheiro real continua desligado.

| Fase | Entrega | Situação |
|---|---|---|
| 24-A | Auditoria de agentes, comunicação, falhas e integridade dos dados | ✅ concluída em 16/12 (`AUDITORIA_24A_24B_24E.md`) |
| 24-B | Diagnóstico quantitativo do WAIT | ✅ concluída em 16/12 |
| 24-E | Custos reais e ponto de equilíbrio | ✅ 16/12; módulo isolado de custos e contribuição dos agentes antecipado (`research/fase24/economia_24e/RELATORIO_24E.md`); o dono vai renovar a VPS antes de 14/01 |
| 24-C | Laboratório V2: 7 famílias, walk-forward e confirmação fora da amostra | ✅ concluído em 16/12: **nenhuma família aprovada (WAIT)**; todas as 7 perderam de 84% a 99% na confirmação 2023–2026 (`research/fase24/lab_v2/RESULTADO.md`) |
| 24-D | Quant Arena realista: carteiras virtuais em sombra das famílias aprovadas | ⏸️ sem candidata aprovada: Arena suspensa até um novo pré-registro com dados inéditos aprovar alguma família |
| 24-F | Auditoria independente do motor (segundo motor, casos sintéticos, diagnóstico das perdas) | ✅ 16/12: nenhum erro de contabilidade; perdas explicadas por universo em colapso, exposição permanente e regra de escolha (`research/fase24/auditoria_24f/RELATORIO_24F.md`) |
| 24-G | Inteligência de mercado: condições causais e exposição (exploratório) | ✅ 16/12: amplitude de mercado reduz muito as perdas, mas nenhum filtro torna família positiva em 2023–2026 (`research/fase24/mercado_24g/RELATORIO_24G.md`) |
| 24-H | Laboratório V3: pré-registro, exploração em dados examinados e confirmação prospectiva em sombra | 🟡 exploração concluída (24 configurações, `EXPLORACAO_V3.md`); escolhas congeladas em 27aecb1; job isolado instalado na VPS (timer diário 00:20 UTC, contêiner `palacio-pesquisa` sem credenciais, código só leitura, grava só em `/var/lib/palacio-fase24/v3/sombra`); registro encadeado começa a contar em 04/01/2027; avaliação só após 180 dias e 30 operações |
| 24-I | Viabilidade comercial sem dinheiro real e sem promessa de rentabilidade | ✅ estudo em 16/12 (`VIABILIDADE_COMERCIAL_24I.md`); decisões e revisão jurídica com o dono |
| V4 | Quant Lab V4: auditoria econômica, pré-registro, camada de risco, validação | 🔴 **reprovado** em 17/12 (`research/fase24/lab_v4/RESULTADO_V4.md`): nenhuma das 5 hipóteses cumpriu os critérios; melhor caso B (tendência + peso inverso à vol) com Sharpe 0,76 fora da amostra, queda −18%, p (Holm) 0,23; sem confirmação prospectiva pela regra |
| 25 | Avaliação oficial a partir de 15/01/2027 | ⏳ preservada |

## Cronograma

| Data | Atividade |
|---|---|
| 16 a 20/12 | Laboratório V2: motor de backtest com testes, desenvolvimento em walk-forward (2019–2022), escolha de uma configuração por família e registro dela em commit **antes** da confirmação |
| 21 a 23/12 | Confirmação (2023–2026), relatório com todas as famílias, aprovadas e reprovadas |
| 22/12 | Resumo descritivo do dia 7 do teste oficial (sem conclusão) |
| 24/12 a 05/01 | Quant Arena: motor de carteiras em sombra, métricas e painel na Central (só leitura), com implantação **sob autorização** |
| 29/12 e 05/01 | Resumos descritivos dos dias 14 e 21 |
| 06 a 14/01 | Relatório da 24-E atualizado com custos medidos e roteiro de redução de IA para depois do teste |
| A partir de 15/01 | Fase 25: avaliação oficial, recalculada a partir dos registros |

## Protocolo da Quant Arena (24-D)

### Registro de cada estratégia

- Cada estratégia tem **carteira virtual própria** de 10.000 USDT, com histórico completo de ordens.
- São medidos:
  - rentabilidade bruta e líquida;
  - queda máxima;
  - taxa de acerto;
  - profit factor;
  - Sharpe;
  - expectativa matemática por operação;
  - custos pagos (taxa e derrapagem);
  - comparação com caixa e com comprar-e-manter.
- Os dados de entrada são os candles públicos fechados, e a execução acontece na abertura seguinte, com 0,15% por lado.
- Os registros são encadeados por hash, como a auditoria da produção.
- **Nenhuma estratégia da Arena opera na carteira oficial nem na Testnet.**

### Entrada

- Só entram famílias aprovadas na confirmação do Laboratório V2, com parâmetros congelados e com o commit do congelamento anterior à primeira barra na Arena.
- O comprar-e-manter e o caixa correm sempre como referência.

### Eliminação

Uma estratégia é eliminada automaticamente, e o registro fica visível, se acontecer qualquer um destes:
- queda de 20% ou mais;
- profit factor abaixo de 0,9 depois de 30 operações;
- 60 dias abaixo do caixa.

### Classificação

- A ordem é pelo Sharpe líquido. O desempate é pela queda máxima menor.
- Antes de 30 operações, a estratégia aparece como "amostra insuficiente" e não é classificada.

### Promoção

- A Arena nunca promove sozinha.
- A recomendação de promoção é registrada quando a estratégia cumpre tudo isto:
  - pelo menos 90 dias e 30 operações;
  - Sharpe líquido acima do comprar-e-manter;
  - excesso de retorno significativo (bootstrap em blocos, p < 0,05);
  - queda máxima menor que a da referência;
  - profit factor > 1,10.
- Mesmo assim, qualquer uso operacional exige **autorização expressa do proprietário**.

## Fase 25: regra para amostra insuficiente

- Pelo diagnóstico 24-B, a regra oficial gera cerca de 8 operações a cada 30 dias, e o critério F1 exige 20.
- Se em 15/01 houver menos de 20 operações completas, o resultado será **"inconclusivo por amostra"**. A proposta será **estender a mesma janela, sem nenhuma mudança, até chegar a 20 operações (≈ 72 dias)**.
- A extensão depende da autorização do proprietário e da **renovação da VPS, que expira em 14/01/2027**.
- Nenhum sucesso financeiro será declarado sem evidência.
| 24-I (obs. B) | Observação descritiva da hipótese B (reprovada) em sombra | 🟡 instalada em 17/12 (timer palacio-v4-sombra-b, 02:10 UTC); começa em 11/01/2027 |
| 24-I (auditoria) | Agentes de IA, 72 reuniões sem ordens, viabilidade e plano da Fase 25 | ✅ `docs/fase-24/AUDITORIA_24I.md`, `docs/fase-24/PLANO_FASE_25.md`; 8 inconsistências registradas |
| 24-I (emenda 2) | Exclusão de moedas atreladas (U, USDE, RWUSD, KGST, USDSOLD + regra causal) no V3 e na observação B, autorizada pelo dono em 17/12 | ✅ H2 recongelada em K5 L28; demais escolhas iguais; arquivos movidos para `excluidos_emenda2/` (nada apagado) |
| 24-J | Preparação para a conclusão: correções operacionais, núcleo de 6 módulos, validação, verificação diária de integridade, comparação e checklist | ✅ branch `claude/fase-24j-conclusao` (`docs/fase-24/CONCLUSAO_24J.md`); 21 meses com decisões idênticas entre 24 agentes e 6 módulos; estratégia −7,44%; **nada publicado na produção** |
| 24-K | Release Candidate 1.0: auditoria de segurança, núcleo em sombra (18/12 a 17/01), supervisão no Telegram, restauração provada, rollback, auditoria das 429 operações | ✅ branch `claude/fase-24k-rc1` (`docs/rc1/`); estado A perto de concluído, B e C não atingidos; **nada publicado na produção** |
