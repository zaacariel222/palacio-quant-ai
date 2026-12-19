# Lista fechada de pendências (19/12/2026)

Substitui a lista de `PARECER_DEFINITIVO.md`. Datas são **prazos propostos**, não compromissos já assumidos.
"Dono" = fundador. "Gestor" = ChatGPT. "Revisor" = Grok ou subagente independente. "Executor" = Claude Code.

| # | Pendência | Responsável | Prazo | Precisa de autorização |
|---|---|---|---|---|
| 1 | Renovar a VPS, com validade **até pelo menos julho/2027** (sombra V3) | Dono (decidido) | 10/01/2027; vence 14/01 13:24 UTC | é compra do dono |
| 2 | Guardar `.env` e a chave de cifragem fora da VPS | Dono | 22/12/2026 | — |
| 3 | Revogar a chave antiga de IA exposta | Dono | 22/12/2026 | — |
| 4 | Instalar a cópia retomável no PC (`BACKUP_AUTONOMO.md`) | Executor prepara, dono instala | 22/12/2026 | sim |
| 5 | Backup 24 h (`BACKUP_24H.md`): provedor, chave pública, monitor externo, instalação | Dono decide; Executor instala | 31/12/2026 | sim (conta, dados a terceiro, VPS) |
| 6 | Guardar cópia da imagem das sombras fora da VPS | Executor, com o dono | 31/12/2026 | sim |
| 7 | Reler as últimas correções do reenvio | Revisor (Grok) | 31/12/2026 | — |
| 8 | Frontend: PR para `main`, decidir publicação no Lovable | Dono; Gestor revisa | 31/12/2026 | sim |
| 9 | Ensaiar imagem pronta + `release.yml` em ambiente descartável com Docker | Executor | 10/01/2027 | ambiente a definir |
| 10 | Avaliar o teste oficial (menos de 20 operações: inconclusivo, estender ≈72 dias) | Gestor e dono | a partir de 15/01/2027 | — |
| 11 | Encerrar a sombra do núcleo | Executor | 17/01/2027 | — |
| 12 | Implantar backend e frontend (`PACOTE_IMPLANTACAO.md`) | Executor | depois de 17/01/2027; se o teste for estendido, depois de ≈26/02 | sim |
| 13 | Ensaiar recuperação em servidor novo e medir o tempo | Executor | fevereiro/2027 | sim (custo de servidor) |
| 14 | Sombra B (observação) | Executor lê o resultado | ≈12/03/2027 | — |
| 15 | Sombra V3: avaliação mínima | Gestor e dono | ≈03/07/2027 ou depois | — |
| 16 | Decidir se a parada do sistema deve liquidar a Testnet | Dono | antes do item 12 | — |
| 17 | Localizar o SaveFlow e a cópia dele | Dono | 31/12/2026 | — |

Dependências do fundador acordado ou com o PC ligado: `DEPENDENCIAS_DO_FUNDADOR.md`.
**Enquanto o item 12 não acontecer, a produção mantém os defeitos de parada e de stop-loss.**
