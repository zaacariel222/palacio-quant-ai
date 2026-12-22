# Relatorio do dry-run E1 fatorial

Modo: DRY-RUN (sem rede, sem chave, 0 chamadas pagas). Protocolo sha256 `f35e0d2308f72de0029e05ab1bef7e2a33a0207b0bc330f41e35a1e7dbca2e7f`. Modelo `claude-haiku-5-5`; tarifa verificada 0.1/0.5 USD/MTok (consulta 2026-12-22T08:55:00-03:00).

| Desenho | Bracos | Pares | Req. | Custo max conserv. (US$) | Se orcamento dividido | Protocolo max | Razao | Dias min. | Veredito |
|---|---|---|---|---|---|---|---|---|---|
| E1_original_A_vs_pacote | A,F | 153 | 306 | 0.3133 | 0.1849 | 0.1685 | 1.86 | 1 | LIBERADO_PARA_AUTORIZACAO |
| PILOTO_A_B_C_F | A,B,C,F | 24 | 96 | 0.0971 | 0.0569 | 0.0525 | 1.85 | 1 | LIBERADO_PARA_AUTORIZACAO |
| PRINCIPAL_COMPLETO_6_BRACOS | A,B,C,BC,D,F | 240 | 1440 | 1.7540 | 0.9487 | 0.8522 | 2.06 | 5 | BLOQUEADO |
| PRINCIPAL_FATORIAL_2x2_A_B_C_BC | A,B,C,BC | 240 | 960 | 0.9706 | 0.5679 | 0.5212 | 1.86 | 3 | BLOQUEADO |

## E1_original_A_vs_pacote
- Aviso: acima da parcela diaria da avaliacao na Guarda (0.1): exigiria >= 4 dias com a Guarda atual

## PRINCIPAL_COMPLETO_6_BRACOS
- BLOQUEIO: custo maximo 1.7540 + producao hoje 0.0000 + margem 0.1 > teto diario 0.5
- Aviso: acima da parcela diaria da avaliacao na Guarda (0.1): exigiria >= 18 dias com a Guarda atual
- Aviso: acima do teto total da avaliacao na Guarda (0.84)

## PRINCIPAL_FATORIAL_2x2_A_B_C_BC
- BLOQUEIO: custo maximo 0.9706 + producao hoje 0.0000 + margem 0.1 > teto diario 0.5
- Aviso: acima da parcela diaria da avaliacao na Guarda (0.1): exigiria >= 10 dias com a Guarda atual
- Aviso: acima do teto total da avaliacao na Guarda (0.84)
