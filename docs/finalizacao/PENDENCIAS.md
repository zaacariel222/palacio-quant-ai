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
| 7 | Reauditar no Grok o código `47cb3d3` (`RESPOSTA_AUDITORIA_GROK.md`, com os riscos em aberto) | Revisor (Grok) | 31/12/2026 | — |
| 8 | Frontend: PR para `main`, decidir publicação no Lovable | Dono; Gestor revisa | 31/12/2026 | sim |
| 9 | Rollback com reversão dos bancos: **ensaiado no CI (Docker, 5 cenários, verde)**; falta ensaiar `release.yml` e a imagem final | Executor | 10/01/2027 | ambiente a definir |
| 10 | Avaliar o teste oficial (menos de 20 operações: inconclusivo, estender ≈72 dias) | Gestor e dono | a partir de 15/01/2027 | — |
| 11 | Encerrar a sombra do núcleo | Executor | 17/01/2027 | — |
| 12 | Implantar backend e frontend (`PACOTE_IMPLANTACAO.md`) | Executor | depois de 17/01/2027; se o teste for estendido, depois de ≈26/02 | sim |
| 13 | Ensaiar recuperação em servidor novo e medir o tempo | Executor | fevereiro/2027 | sim (custo de servidor) |
| 14 | Sombra B (observação) | Executor lê o resultado | ≈12/03/2027 | — |
| 15 | Sombra V3: avaliação mínima | Gestor e dono | ≈03/07/2027 ou depois | — |
| 16 | Decidir se a parada do sistema deve liquidar a Testnet | Dono | antes do item 12 | — |
| 17 | Localizar o SaveFlow e a cópia dele | Dono | 31/12/2026 | — |
| 18 | Vigia externo da VPS (`INSTALACAO_MONITOR_E_BACKUP.md`): criar conta gratuita e instalar o batimento | Dono cria; Executor instala | 31/12/2026 | sim (conta de terceiro, VPS) |
| 19 | Trabalhador travado: **feito e testado na branch** (vigia com limite); falta instalar | Executor | com o item 12 | sim |
| 20 | Proteção nativa na corretora (`AUTONOMIA.md`) | Executor avalia na Testnet; Gestor decide | depois de 17/01/2027 | sim |
| 21 | Conferir o painel da Central num celular, depois de publicado | Dono | com o item 8 | — |

Dependências do fundador acordado ou com o PC ligado: `DEPENDENCIAS_DO_FUNDADOR.md`.
**Enquanto o item 12 não acontecer, a produção mantém os defeitos de parada e de stop-loss.**

## O que impede o sistema de funcionar 24 h sem o seu computador

A operação em si (teste oficial, sombras, dumps) roda na VPS e **não depende do PC**. O que falta:
1. **A VPS vence em 14/01/2027** sem renovação automática (item 1). É o único item que para tudo.
2. **Nada fora da VPS avisa se ela cair** (item 18).
3. **A cópia dos backups para fora depende do PC ligado** (itens 4 e 5).
4. **Na produção, só o ciclo principal travado é reiniciado**, sem limite; a thread do stop-loss não é vigiada (item 19).

## Situações que ainda exigem você
- Ordem que a corretora nunca mostra: conferir e liberar com 2FA, aceitando o risco de executar duas vezes; até lá o
  stop-loss daquele ativo fica suspenso.
- Posição que o histórico gravado não explica (banco restaurado ou incompleto): a conta para e não vende sozinha.
- Conta de Testnet parada (divergência, cópia restaurada, limite diário): conferir e retomar.
- Retomar o sistema depois de uma parada (`python -m palacio resume` no servidor).
- Restaurar um backup ou montar servidor novo.
- Saldo e limites de IA, renovações, publicações, implantação e mudança de credenciais.
- Trocar a chave da Testnet com ordem em aberto quando a chave nova não mostra as ordens antigas: não há saída pela tela.
