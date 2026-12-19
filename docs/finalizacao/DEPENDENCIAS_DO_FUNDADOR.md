# O que ainda depende do fundador acordado ou do PC ligado (19/12/2026, somente simulação)

## Já roda sozinho na VPS (não depende do PC)

Teste oficial (trabalhador e reuniões), sombras V3 (conta a partir de 04/01/2027), B (11/01/2027) e do núcleo,
dumps diários, prova semanal de restauração, integridade, alertas e supervisão, relatórios, pesquisa e laboratório.
Tudo isso para se a VPS parar, e **nada fora dela avisa** (item 2).

## Dependências

| # | Dependência | Motivo | Solução | Custo | Risco se ficar como está | Autorização |
|---|---|---|---|---|---|---|
| 1 | Renovar a VPS até **14/01/2027 13:24 UTC** | está sem renovação automática; vence antes do fim do teste (15/01) | o dono renova (disse que vai) ou liga a renovação automática; depois atualizar `VPS_VENCE` na supervisão | preço da renovação (pago em 2026: R$ 108,99/mês; valor futuro NÃO VERIFICADO) | perde tudo que não foi copiado e o teste | sim (compra é do dono) |
| 2 | Saber que a VPS caiu | os alertas saem da própria VPS | monitor externo de ausência (`BACKUP_24H.md`) | grátis | queda percebida só por acaso | sim (terceiro e mudança na VPS) |
| 3 | Cópia externa (tarefa "Palacio - copia dos backups", 16:00) | roda no PC, com usuário conectado, sem aviso de falha | `BACKUP_24H.md`; enquanto isso, `BACKUP_AUTONOMO.md` | US$ 0 esperado até 10 GB | perda de mais de um dia de dados | sim |
| 4 | Teste de restauração do backup externo | a chave privada não pode ficar na VPS | rotina mensal de poucos minutos, cobrada pelo monitor | grátis | backup que não restaura | não (ação do dono) |
| 5 | `.env` e chave de cifragem só na VPS | nunca foram guardados fora | dono copia para o gerenciador de senhas | grátis | credenciais irrecuperáveis | ação do próprio dono |
| 6 | Chave SSH só neste PC | uma única chave vista | segunda chave do dono, cadastrada no painel | grátis | sem acesso se o PC se perder | sim |
| 7 | Piloto do experimento 24-U | roda no PC, com a chave de avaliação digitada, "SIM" e o consumo da produção informado à mão | manter manual (são poucas execuções); levar para a VPS exigiria guardar chave nela | esperado US$ 0,374, pior caso 0,88; teto autorizado 0,50 | não roda sozinho; o livro `~/PalacioExperimento24U` ainda não existe (não iniciado neste PC) e fica só no PC | gasto já autorizado; mudar limite ou mover chave, sim |
| 8 | Parcela diária do 24-U, por **dia UTC** (US$ 0,25) | o limite vira às 00:00 UTC (21h de Brasília); o gasto esperado passa de uma parcela | o dono roda após as 21h, em pelo menos dois dias; o script recusa sem folga e nos 10 min antes da virada | — | piloto atrasado | não |
| 9 | Código do 24-U em pasta temporária (`S\fase24u`, scratchpad) | a pasta Temp pode ser limpa | antes de rodar, clonar a branch `claude/fase-24u-mega-brain-evolution` numa pasta durável | grátis | pasta sumir; rodar código errado | não |
| 10 | Sessões do Claude (auditorias, correções, conferir CI, relatórios) | só existem com o PC e o aplicativo abertos | usar sessões na nuvem para trabalho de repositório; nada operacional deve depender delas | conforme o plano (NÃO VERIFICADO) | ninguém olha se o dono não abrir | sim |
| 11 | Ler e agir sobre alertas do Telegram | o bot é só leitura; a supervisão não corrige nada | manter assim; combinar um horário diário de conferência | grátis | falha à noite espera o dono acordar; o motor de risco e o stop continuam | não |
| 12 | Retomar após parada | só `python -m palacio resume` no servidor | pelo PC (SSH) ou terminal do painel (uso pelo celular NÃO VERIFICADO) | grátis | sistema parado até alguém agir (falha para o lado seguro) | ação do dono |
| 13 | Parar o sistema à distância | o botão "Parar sistema" publicado **só para o navegador** (`CHECKLIST_E_PARECER.md`) | publicar o frontend corrigido; o backend corrigido após o teste | grátis | o dono acredita que parou | sim |
| 14 | Liquidar ou retomar a Testnet | ações da conta, com 2FA | manter manual | grátis | posição simulada da Testnet aberta até o dono agir; parada do sistema não a liquida | decisão do dono |
| 15 | Publicações e implantação do backend | proibidas sem autorização e, no backend, antes do fim do teste | agendar decisão para depois de 15/01 | grátis | defeitos conhecidos seguem em produção | sim |
| 16 | Orçamento e saldo da IA | recarga e limites são da conta do dono; o sistema pausa após 3 falhas pagas seguidas | conferir saldo antes de 14/01 (saldo NÃO VERIFICADO) | até US$ 0,50/dia e 5/mês (tetos atuais) | reuniões sem IA | sim para mudar limites |
| 17 | Renovações de domínio e outros serviços | datas do domínio NÃO VERIFICADAS; "Ecommerce Growth" renova sozinho em 14/01 | conferir no painel; renovação automática no domínio | preço NÃO VERIFICADO | site e API fora do ar | ação do dono |
| 18 | Tarefa "Instagram Palácio Digital" (3x ao dia) | agendada no aplicativo do PC (outro produto da marca) | mover para agendamento na nuvem, se for viável | NÃO VERIFICADO | não publica com o PC desligado | sim |

## Ordem sugerida

1. Antes de 14/01: itens 1, 5, 6 e 16.
2. Esta semana: 2, 3, 4 e 9.
3. Quando o dono quiser rodar o piloto: 7 e 8.
4. Depois de 15/01: 13 e 15.
