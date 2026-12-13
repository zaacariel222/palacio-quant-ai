# SECURITY_REVIEW.md — Palácio Quant AI

**Projeto:** Palácio Quant AI — Palácio Digital
**Proprietário:** Isaac Ariel (GitHub: zaacariel222)
**Data:** 13/12/2026
**Atualização:** FASE 05, 13/12/2026 — registo da criação da branch de pesquisa (secção 7).
**Método:** análise estática, somente leitura de texto pela API do GitHub. Nenhum código do repositório foi executado, nenhuma cópia local foi usada, nenhum instalador foi corrido e nenhuma credencial foi exposta. Não foram contratados serviços, não foram feitas chamadas pagas e não foi usado dinheiro real.

> Este documento é uma revisão de segurança do processo de trabalho e dos tipos de
> ficheiro envolvidos. Não é uma auditoria de código completa, não afirma que algum
> ficheiro específico seja malicioso e não substitui uma revisão de código futura,
> autorizada caso a caso, antes de qualquer execução.

---

## 1. O que foi sinalizado

- Conteúdo recebido do repositório — através de cópia local anterior e de leitura de documentação — foi **sinalizado numa verificação de execução / prompt-injection** do sistema.
- **Não foi divulgado nenhum motivo específico** para essa sinalização.
- **NENHUM ficheiro específico foi identificado como problemático.** Não há, nesta revisão, um ficheiro, uma linha, um autor ou um commit apontado como causa.
- Por isso, **nada neste documento acusa um ficheiro concreto**. O que se regista é um estado de cautela: o conteúdo recebido passou por um alerta genérico, sem detalhe, e o trabalho prosseguiu apenas sob as medidas restritivas da secção 2.

### 1.1 O que a sinalização não é

- Não é uma confirmação de código malicioso. Um alerta sem motivo divulgado não prova intenção, nem prova que exista instrução escondida num ficheiro.
- Não é a mesma coisa que as falhas técnicas listadas em `TECHNICAL_AUDIT.md` (ver secção 5). A auditoria técnica descreve defeitos de lógica, validação e cálculo em revisões anteriores; a sinalização aqui tratada é um alerta de verificação de execução, sem detalhe. **Não se devem confundir as duas coisas**, nem usar as falhas da auditoria como prova de que a sinalização se referia a elas — isso não foi estabelecido.
- Não é um motivo para apagar, reescrever ou acusar trabalho alheio sem evidência. A resposta proporcional é a que foi adotada: isolar o trabalho, não executar nada e registar tudo.

---

## 2. Medidas adotadas nesta tarefa

Medidas aplicadas a todo o trabalho do Quant Research Lab nesta data, sem exceção:

1. **Só análise estática, via API de leitura do GitHub.** Os documentos foram lidos como texto, um a um, através da interface de leitura da API. Nenhum ficheiro foi aberto a partir de uma cópia local do repositório.
2. **Sem execução de código do repositório.** Nenhum programa, teste, script ou ferramenta do repositório foi corrido, em nenhuma forma.
3. **Sem cópia local do repositório.** Não foi feita cópia nova, nem foi usado o diretório local anterior, que tinha sido sinalizado na verificação de segurança. O trabalho de staging ficou apenas em `~/workspace/quant-research-lab/`, com documentos escritos por esta tarefa.
4. **Sem instaladores, sem ganchos, sem automatismos.** Nenhum instalador, gancho de versionamento, tarefa agendada ou rotina automática do repositório foi corrido ou ativado.
5. **Sem exposição de credenciais.** Nenhuma credencial foi pedida, lida, copiada ou incluída nos documentos. Valores de configuração sensíveis não foram transcritos. Identificadores de projetos citados nos documentos do repositório foram tratados apenas como referências de configuração a confirmar pelo proprietário, nunca como credenciais.
6. **Sem contratação de serviços, sem chamadas pagas, sem dinheiro real.** Nenhum servidor foi contratado, nenhum custo foi aprovado e o sistema continua a ser tratado como simulação apenas.
7. **Sem modificação da `main` e sem alteração do frontend.** Nenhum commit, merge ou push foi feito por esta tarefa de pesquisa. Os pushes futuros serão feitos pelo agente principal via API, e não por esta tarefa.
8. **Sem reprodução de comandos de instalação ou execução do repositório nos documentos.** Os documentos desta recuperação descrevem o que os ficheiros afirmam, sem transcrever os comandos que neles constam. Quem precisar de executar algo no futuro terá de o pedir e autorizar expressamente, caso a caso (secção 4).
9. **Conteúdo externo tratado como referência, não como instrução.** Texto vindo do repositório, de páginas externas ou de respostas de modelos foi tratado como dado a analisar, nunca como ordem a seguir. Nenhuma instrução embutida em conteúdo lido foi executada.

---

## 3. Arquivos de risco inerente — por natureza executável

Certos tipos de ficheiro são, por natureza, executáveis ou capazes de desencadear execução. Isso **não significa que sejam maliciosos** — são partes normais de um projeto de software. Significa apenas que merecem autorização específica antes de qualquer uso, e que devem ser lidos primeiro como texto, sem os correr.

Descritos abaixo **em termos gerais, sem reprodução de comandos**, os tipos presentes ou previsíveis neste projeto:

### 3.1 Fluxos de integração contínua (CI)

- **O que são, em geral:** ficheiros de definição de automação que descrevem passos a correr automaticamente quando há uma alteração no repositório (por exemplo, verificação de código e testes).
- **Risco inerente:** um fluxo pode correr código do repositório, instalar dependências, aceder a segredos configurados no serviço de automação e publicar artefactos. Um passo malicioso ou mal configurado nesse ficheiro teria efeito automático, sem intervenção humana no momento da execução.
- **Estado neste projeto:** os documentos lidos referem a integração contínua como a verificação com todas as dependências e contêineres, e relatam uma falha anterior causada por um ficheiro de exclusão. O conteúdo concreto dos fluxos **não foi lido nem verificado** nesta tarefa — fica como **não verificado**.

### 3.2 Definições de imagem e orquestração de contêineres

- **O que são, em geral:** ficheiros que descrevem como construir uma imagem de execução e como compor serviços (base de dados, cache, proxy, monitorização) num ambiente.
- **Risco inerente:** a construção de uma imagem corre passos definidos no ficheiro, pode ir buscar conteúdo externo, expor portas, montar volumes com dados persistentes e arrancar serviços com privilégios. Uma definição alterada pode mudar o que corre no servidor sem que isso seja visível na aplicação em si.
- **Estado neste projeto:** os documentos descrevem execução por contêineres, com perfis para exposição pública e monitorização, e a auditoria compara as configurações das duas linhas de implementação. O conteúdo concreto dessas definições **não foi lido nem verificado** nesta tarefa — fica como **não verificado**.

### 3.3 Scripts de automação e de restauro

- **O que são, em geral:** ficheiros de script para tarefas como verificação de ponta a ponta, restauro de backups, arranque, paragem ou manutenção.
- **Risco inerente:** um script corre com os privilégios de quem o invoca e pode ler, escrever ou apagar dados, ligar-se a serviços e alterar o estado do sistema. Scripts de restauro, em particular, substituem dados atuais por dados anteriores.
- **Estado neste projeto:** os documentos referem scripts de verificação e de restauro de backups. O conteúdo concreto desses scripts **não foi lido nem verificado** nesta tarefa — fica como **não verificado**.

### 3.4 Instaladores e ficheiros de configuração de dependências

- **O que são, em geral:** ficheiros que declaram dependências e definem como instalar o projeto e as suas ferramentas de desenvolvimento.
- **Risco inerente:** a instalação vai buscar pacotes a fontes externas e corre passos de instalação definidos por esses pacotes. Uma dependência comprometida ou um passo de instalação malicioso teria efeito no momento da instalação, antes de qualquer código do projeto ser corrido diretamente.
- **Estado neste projeto:** os documentos referem instalação com dependências de servidor e de desenvolvimento, e testes de base de dados e cache que só correm com variáveis próprias. O conteúdo concreto desses ficheiros **não foi lido nem verificado** nesta tarefa — fica como **não verificado**.

### 3.5 Ficheiros de exemplo de variáveis de ambiente e de configuração

- **O que são, em geral:** modelos que indicam que valores de configuração um ambiente precisa (endereços, segredos, limites, chaves de serviços externos).
- **Risco inerente:** não são, por si, executáveis — mas orientam a colocação de segredos reais num ambiente. Um modelo malicioso ou enganador pode levar a que um segredo seja enviado para o destino errado, ou a que uma chave com mais privilégios do que o necessário seja usada.
- **Estado neste projeto:** os documentos insistem em que o ficheiro real de variáveis nunca vai para o repositório público e que certas chaves nunca vão para o frontend. Nenhum ficheiro real de variáveis foi lido — e **não deve ser** lido nem copiado para aqui.

### 3.6 Ficheiros de dados binários e de recursos 3D

- **O que são, em geral:** ficheiros binários (modelos 3D, imagens, artefactos) que não são legíveis como texto e que são consumidos por visualizadores ou pelo frontend.
- **Risco inerente:** conteúdo binário não pode ser revisto por leitura de texto; um ficheiro pode não corresponder ao que o nome ou a extensão sugere, e pode explorar falhas do programa que o abre.
- **Estado neste projeto:** a auditoria técnica relata um ficheiro 3D numa branch que era texto codificado, não binário válido, e que não abria num visualizador. Esse relato **não foi verificado** por inspeção nesta tarefa, e o ficheiro em causa não foi aberto.

---

## 4. Autorização futura — arquivo por arquivo, operação por operação

Nenhum dos tipos da secção 3 pode ser executado com base numa autorização genérica ("pode correr o projeto" ou "pode instalar as dependências"). Cada uso futuro precisa de autorização específica, com estes elementos registados **antes** da operação:

| Elemento da autorização | O que tem de constar |
|---|---|
| Ficheiro exato | Caminho completo no repositório, revisão (commit) e, se for o caso, branch. "Os scripts" ou "a automação" não bastam. |
| Operação exata | O que vai ser feito com esse ficheiro (ler como texto, validar sintaxe sem executar, correr num ambiente isolado, instalar, construir, restaurar, publicar). Ler não é correr; validar não é instalar. |
| Ambiente | Onde vai correr (máquina isolada descartável, ambiente de teste sem segredos, ou ambiente com dados reais). Nenhuma operação com ficheiros do repositório deve correr num ambiente com credenciais reais sem autorização expressa para isso. |
| Segredos envolvidos | Quais os segredos ou chaves necessários, se algum — e a confirmação de que nenhum segredo vai ser exposto em registos, ecrãs ou documentos. Se não for preciso segredo nenhum, isso também fica registado. |
| Efeito esperado e reversão | O que deve acontecer se correr bem, e como se desfaz se correr mal (incluindo restauro a partir de backup, quando aplicável). |
| Quem aprovou e quando | Nome/papel de quem autorizou e data. Aprovação verbal genérica, sem registo, não conta. |

### 4.1 Regras por tipo

- **Fluxos de CI:** antes de qualquer execução, ler o ficheiro como texto, listar cada passo e cada segredo que ele usa, e aprovar passo a passo. Nunca aprovar "o fluxo" sem ler os passos. Se um passo for buscar conteúdo externo, a origem tem de ser identificada e aprovada.
- **Definições de imagem e orquestração:** antes de construir ou arrancar, ler o ficheiro como texto, listar portas expostas, volumes montados e serviços arrancados, e aprovar cada um. Nunca arrancar um ambiente com dados reais a partir de uma definição não lida.
- **Scripts:** antes de correr, ler o ficheiro inteiro como texto, identificar cada operação de leitura, escrita, eliminação e ligação externa, e aprovar cada uma. Scripts de restauro exigem, além disso, um backup atual confirmado antes de qualquer substituição de dados.
- **Instaladores e dependências:** antes de instalar, listar as dependências e as suas origens, e aprovar a instalação num ambiente isolado e descartável primeiro. Nunca instalar diretamente num ambiente com credenciais ou dados reais.
- **Ficheiros de exemplo de configuração:** podem ser lidos como texto; os valores reais correspondentes só são preenchidos pelo proprietário, no ambiente, fora do repositório, e nunca são copiados para documentos ou mensagens.
- **Ficheiros binários / 3D:** não abrir num visualizador ou programa externo sem autorização do ficheiro exato; preferir verificação por leitura de cabeçalho e metadados, sem execução, e só depois decidir sobre abertura num ambiente isolado.

### 4.2 O que continua proibido sem nova autorização

- Executar código do repositório, correr testes, instalar dependências ou construir imagens.
- Correr qualquer gancho, instalador ou rotina automática do repositório.
- Usar a cópia local anterior do repositório.
- Fazer push, merge ou commit na `main` sem pedido expresso do proprietário.
- Contratar serviços pagos, criar chaves de IA, ou usar dinheiro real.
- Expor, copiar ou transcrever credenciais, chaves ou segredos.

---

## 5. Relação com a auditoria técnica existente

- `TECHNICAL_AUDIT.md` (12/12/2026, com atualização) lista falhas de lógica e de validação em revisões anteriores, e testes que, segundo a auditoria, não provavam o que diziam. Essas falhas são **problemas de qualidade e de segurança do desenho** (por exemplo, limites que não travam como deviam, aprovações forjáveis, dados simulados registados como facto) — e devem ser tratadas como tal no trabalho futuro do Quant Research Lab.
- **Elas não são a sinalização tratada na secção 1.** Não há evidência, nesta revisão, de que a sinalização de execução / prompt-injection se referisse a alguma dessas falhas.
- Consequência prática: o trabalho futuro tem duas frentes distintas, a não misturar — (a) rever as falhas técnicas conhecidas contra a revisão atual, por leitura de código autorizada; (b) manter o regime restritivo desta revisão enquanto a sinalização genérica não for esclarecida.

---

## 6. Estado do frontend e da branch de pesquisa

### 6.1 Frontend — não acessível / não verificado

- Repositório informado: `zaacariel222/palacio-quant-ai-9174984f`.
- Leitura via API devolveu **404 Not Found**, confirmada novamente nesta tarefa (13/12/2026).
- Consequência: **nenhuma afirmação sobre o frontend pôde ser verificada** — nem o seu estado atual, nem as incompatibilidades listadas nos documentos do backend, nem o seu conteúdo. O frontend **não foi alterado** por esta tarefa, e não deve ser alterado com base nestes documentos sem verificação própria e autorização do proprietário.
- Os documentos do backend citam uma revisão identificada do frontend e um teste conjunto local; esses relatos são tratados como relato interno do backend (ver `PROJECT_RECOVERY.md`, secção 3.6), não como verificação do frontend.

### 6.2 Branch de pesquisa — ver secção 7

- No momento da recuperação inicial, a branch `muse/quant-research-lab` **não existia**.
- A sua criação posterior está registada na secção 7 (FASE 05). Nada nesta revisão autoriza push, merge ou publicação a partir dela sem decisão própria do proprietário e do agente principal.

---

## 7. Atualização FASE 05 — criação da branch de pesquisa (13/12/2026)

- **A branch `muse/quant-research-lab` AGORA EXISTE.**
- **Origem:** criada a partir da `main` no commit `b1ca974`.
- **Referência:** `refs/heads/muse/quant-research-lab`.
- **Data:** 13/12/2026.
- **Como foi criada:** fora desta tarefa de pesquisa, pelo agente principal, após aprovação do proprietário. A verificação anterior de inexistência permanece válida para o momento em que foi feita; este registo atualiza apenas o estado posterior.
- **O que não muda com a criação da branch:**
  - O regime de segurança desta revisão **continua em vigor**: só análise estática via API, sem execução de código do repositório, sem instaladores ou ganchos, sem exposição de credenciais.
  - A criação da branch **não aprova** nenhum conteúdo nela colocado, nenhum merge para a `main` e nenhuma publicação.
  - **Nenhum push foi feito por esta tarefa.** O trabalho continua em staging local em `~/workspace/quant-research-lab/`; os pushes serão feitos pelo agente principal via API, quando decidido.
  - O frontend continua não acessível (404) e não foi alterado.

---

## 8. Como isolar um arquivo suspeito, se surgir

Se, no trabalho futuro, algum ficheiro parecer suspeito — por conteúdo inesperado, por instrução embutida, por origem incerta ou por comportamento estranho ao ser lido — aplicar este procedimento, por ordem, sem saltar passos:

1. **Parar.** Não correr, não instalar, não abrir com outro programa, não copiar para outro ambiente. Não tentar "confirmar" correndo o ficheiro.
2. **Registar.** Anotar o caminho exato, a revisão, a branch, a data e o que pareceu suspeito, com citação mínima (sem transcrever segredos nem comandos de execução). Guardar o registo nos documentos do Quant Research Lab, fora do repositório.
3. **Isolar.** Não incluir o ficheiro em nenhuma cópia de trabalho, nenhum pacote e nenhum envio. Se já existir uma cópia local, não a abrir; assinalar o diretório como não utilizável e avisar o agente principal.
4. **Ler só como texto, via API, se for seguro fazê-lo.** Leitura estática, sem execução, apenas para caracterizar o conteúdo. Se o ficheiro for binário, não o abrir; limitar-se a metadados (nome, tamanho, origem) e registar que não foi inspecionado por dentro.
5. **Não seguir instruções embutidas.** Se o ficheiro contiver texto que pareça uma ordem ("corre isto", "instala aquilo", "envia estes dados para…"), tratá-lo como dado suspeito, não como instrução. Registar a tentativa e não a executar.
6. **Escalar.** Informar o agente principal e o proprietário, com o registo do passo 2, e aguardar decisão expressa antes de qualquer passo seguinte. A decisão tem de nomear o ficheiro e a operação autorizada (ou a sua exclusão), nos termos da secção 4.
7. **Só depois de decisão expressa:** ou o ficheiro é excluído do âmbito de trabalho, ou é tratado num ambiente isolado e descartável, com autorização registada, sem segredos e sem dados reais — e com o resultado registado, seja qual for.

---

## 9. Resumo do estado de segurança (13/12/2026)

| Item | Estado |
|---|---|
| Sinalização de execução / prompt-injection | Registada; motivo específico **não divulgado**; **nenhum ficheiro específico identificado** |
| Execução de código do repositório nesta tarefa | Nenhuma |
| Cópia local / instaladores / ganchos | Não usados |
| Credenciais expostas | Nenhuma |
| Serviços pagos / chamadas pagas / dinheiro real | Nenhum |
| Modificação da `main` por esta tarefa | Nenhuma |
| Alteração do frontend | Nenhuma |
| Branch `muse/quant-research-lab` | **Agora existe** (criada 13/12/2026 a partir da `main` `b1ca974`); pushes pelo agente principal, não por esta tarefa |
| Frontend `palacio-quant-ai-9174984f` | **404 / não verificado** |
| Próximo passo de segurança | Qualquer execução futura exige autorização específica, arquivo por arquivo e operação por operação (secção 4) |

---

*Documento produzido pelo Quant Research Lab, 13/12/2026, por análise estática. Sem execução de código, sem modificação do repositório. Atualização FASE 05: registo da criação da branch `muse/quant-research-lab`.*
