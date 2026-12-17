# Auditoria de segurança — Fase 24-K (17/12/2026)

> Prioridade P0. Nenhum segredo é reproduzido neste relatório: as credenciais são identificadas por **impressão** (os 10 primeiros caracteres do sha256 do valor, que não permitem recuperar a chave).
> A varredura só lê dados. Nenhuma credencial foi alterada, revogada ou apagada por mim: revogar é ação do dono.

## 1. Chave Anthropic exposta: tratar como comprometida
| Item | Achado |
|---|---|
| Onde | `/root/.bash_history` da VPS, linhas 2, 6 e 10. São três ocorrências da **mesma** credencial (prefixo `sk-ant-`, impressão `0267acc8db`). |
| Como | As linhas vizinhas mostram um trecho de Python (`client`, `message`, `print(message.content)`) colado no terminal: a chave foi digitada ou colada na sessão do shell, que a gravou no histórico. |
| É a chave da produção? | **Não.** A produção usa outra chave (impressão `9667dbbc79`), a mesma no `.env`, no `.env.bak-fase23` e nos contêineres. |
| Quem pode ter visto | Quem teve acesso de root à VPS; cópias ou snapshots da VPS feitos pela Hostinger; e as transcrições desta assistência. **Em 17/12, durante esta auditoria, um comando meu de inspeção do histórico imprimiu a chave por engano na saída interna das ferramentas.** Ela não foi para o GitHub, para relatórios nem para mensagens. Mesmo assim, é mais um motivo para revogá-la. |
| Uso indevido | Não verificável daqui. O dono deve conferir o consumo dessa chave no painel da Anthropic. |

### Instruções de revogação e substituição (dono)
1. No console da Anthropic, abra **API Keys**. Encontre a chave pelos caracteres parciais que o painel mostra, compare com o início visível no histórico da VPS, e **desative-a ou apague-a**. Se ela não aparecer entre as chaves de API (o prefixo dela não é o usual das chaves de API), trate-a como credencial de usuário: encerre as sessões e troque a senha da conta.
2. Em **Usage**, confira o consumo desde o início de dezembro e procure uso fora do padrão (o Palácio gasta no máximo US$ 0,50 por dia).
3. **Feito em 17/12, com autorização do dono:** as 3 linhas foram removidas do `/root/.bash_history` (16 → 13 linhas; nenhuma ocorrência restante; nenhum outro arquivo na VPS contém a chave). Para você reconhecer a chave no console, ficaram só o início (12 caracteres), o fim (4) e a impressão em `/root/chave-exposta-identificacao.txt` (permissão 600, só root). No momento não havia nenhuma sessão de shell aberta que pudesse regravar o histórico.
4. Daqui para a frente, nunca cole chaves no terminal. Use o `.env` (permissão 600) ou, para comandos pontuais, `read -s VAR`.

### Impacto da rotação sobre o teste oficial
- **Revogar só a chave exposta: nenhum impacto.** A produção não a usa.
- **Trocar também a chave da produção** (precaução opcional, recomendada depois do teste) exige editar o `.env` e recriar `worker`, `api`, `telegram` e `backup-contas`. No código atual da produção (anterior à 24-J), um reinício pode contar como oportunidade: no máximo uma reunião extra da IA por ativo (cerca de US$ 0,04) e uma hora sem reunião se o reinício cair na virada da hora. Se for feita durante o teste: faça por volta do minuto :30 e anote no `ACOMPANHAMENTO.md`. Nenhum parâmetro muda.

## 2. Outros achados
| # | Gravidade | Achado | Recomendação |
|---|---|---|---|
| S2 | Alta | Todos os contêineres da aplicação recebem **todos** os segredos pelo `.env` compartilhado. O bot do Telegram e o `backup-contas` recebem a chave Anthropic e a `PALACIO_CREDENCIAIS_CHAVE`; a API recebe o token do Telegram. | Variáveis por serviço (mínimo privilégio) na RC, publicadas só depois do teste e com autorização. Hoje fica registrado como pendência. |
| S3 | Média | Incidente anterior: a `PALACIO_CREDENCIAIS_CHAVE` (chave mestra do cofre das credenciais da Testnet) foi impressa uma vez numa sessão anterior desta assistência. | Gerar uma chave nova e recifrar as credenciais da Testnet **depois do teste** (a troca recria o cofre e afeta as contas da Testnet). |
| S4 | Média | `.env.bak-fase23` é uma segunda cópia dos segredos (permissão 600, root). | Depois de qualquer rotação, essa cópia guarda valores antigos: apagar com autorização. |
| S5 | Média | O e-mail pessoal do dono aparece como **autor** em 185 commits do repositório **público**. Não aparece no conteúdo dos arquivos. | Ativar no GitHub "Keep my email addresses private" e usar o e-mail `noreply` nos próximos commits. Reescrever o histórico exigiria force-push, que é proibido. |
| S6 | Baixa | O monitor existente (`alertas.sh`) nunca entregou alertas no Telegram: o arquivo `/root/palacio-alertas.env` não existe, então os avisos só iam para o log. | **Corrigido na 24-K:** a supervisão repassa esses problemas pelo bot já vinculado. |
| S7 | Baixa | A imagem de reserva `palacio-quant-ai:reserva-53dc40a` não está em uso por nenhum contêiner, e há um `docker image prune -af` diário no cron. | **Mitigado:** as imagens da produção, da reserva e do frontend foram salvas em `/var/lib/palacio-24k/rollback` (com somas sha256). |

## 3. Varreduras sem achados
- **GitHub, backend (público):** 378 commits de todas as branches procurados por padrões de chave Anthropic, GitHub, Telegram, JWT, AWS, chave privada e pelo IP da VPS: **nenhuma ocorrência.** O único arquivo de ambiente rastreado é o `.env.example`.
- **GitHub, frontend (privado):** 94 commits. As ocorrências de `sb_secret_` e `service_role` são verificações no código (que **rejeitam** chaves secretas) e um valor falso de teste. O `.env` rastreado tem só a URL e a chave **publicável** do Supabase, públicas por definição.
- **Frontend servido:** nenhuma chave secreta nos arquivos do contêiner; os textos `service_role` são da biblioteca do Supabase. O contêiner do frontend não recebe nenhum segredo, e a API só informa se a chave existe (verdadeiro ou falso), nunca o valor.
- **Logs:** logs de todos os contêineres e o journal desde 01/11: **0 ocorrências.**
- **Imagens Docker:** nenhum segredo nas camadas nem nas variáveis de build. `GPG_KEY` é o identificador público da imagem oficial do Python.
- **Cron e systemd:** sem segredos. Remotes git sem credencial embutida.
- **Arquivos com segredo:** só os esperados (`.env`, `.env.bak-fase23` e `/root/palacio-binance.env`, todos 600 root) e as chaves de host do SSH.

## 4. Garantias mantidas
- Nenhum segredo vai para o frontend (verificado no build servido e no código).
- O bot do Telegram só envia avisos e responde consultas. Não compra, não vende, não saca e não muda risco. A supervisão nova envia pelo próprio contêiner do bot, então o token nunca sai do contêiner nem aparece em log.
- A sombra do núcleo roda **sem rede e sem nenhuma variável de ambiente da produção.**
