# Relatório de risco do histórico Git — privacidade de `knowledge/manu`

- **Autora:** Manu (Analista de Inteligência Externa)
- **Data/Hora:** 22/12/2026, ~08:55 BRT
- **Missão:** Missão 4 da Diretiva [t15u] e Missão 6 da Diretiva Executiva [t16u]
- **Classificação:** PÚBLICO SANITIZADO — nenhum valor sensível reproduzido
- **Base:** `origin/manu/knowledge @ 0d647bd`; todas as branches remotas do repositório público `zaacariel222/palacio-quant-ai` (0 forks listados pela API em 22/12/2026)

## 1. Backup privado antes da sanitização
Cópia integral dos 8 arquivos originais (2 `CONFIDENCIAL` + 6 `INTERNO`), com manifesto SHA-256, guardada no store privado em `palacio-quant-ai/backup-pre-sanitizacao-2026-12-22/`.

## 2. Sanitização aplicada nesta entrega (commit novo, append-only)

| Arquivo | Classe anterior | O que foi sanitizado |
|---|---|---|
| `pesquisas/custos/biblioteca_custos_v2_2026-12-22.json` | CONFIDENCIAL | itens de outros projetos anonimizados (A–D); valores/datas individualizados remetidos ao registro privado; valor contratual da infraestrutura principal remetido ao registro privado; menção a arquivo de configuração removida; **130 registros de mercado intactos** |
| `pesquisas/custos/controladoria_custos_v2_2026-12-22.md` | CONFIDENCIAL | mesma sanitização; banner de versão sanitizada; rótulo do consumo de IA alinhado à correção v3 |
| `pesquisas/custos/biblioteca_custos_2026-12-22.json` | INTERNO | `FIS-04` sanitizado; **130 registros intactos** |
| `pesquisas/custos/relatorio_custos_2026-12-22.md` | INTERNO | domínio de outro projeto e seu valor mensal substituídos por descrição anônima |
| `sincronizacao/2026-12-22-claude-5b85d4d.json` | INTERNO | valor de custo fixo documentado e referência indireta a domínio de outro projeto anonimizados |
| `auditorias/INVENTARIO_PENDENCIAS.{json,md}`, `pesquisas/INVENTARIO_PESQUISAS.json` | INTERNO | fora do escopo desta entrega (outra frente, para evitar conflito de publicação); incluídos no backup |

## 3. O que permanece acessível pelo histórico Git

| Categoria | Onde permanece | Permanece? |
|---|---|---|
| Informações de outros projetos (nomes/domínios) | versões anteriores em `manu/knowledge` (`4eedc9f`, `a04f93c`, `b6fb82c` e versões dos inventários) e documentos do Claude (ex.: `docs/fase-24m/CUSTOS.md`) em ~45 branches `origin/claude/*` | **Sim** |
| Dados contratuais individualizados (valores, periodicidades, datas de renovação) | mesmas versões anteriores | **Sim** |
| Custos pessoais do fundador | versões anteriores dos 2 arquivos CONFIDENCIAL (`b6fb82c`) | **Sim** |
| Informações comerciais privadas (estrutura de hospedagem/planos) | versões anteriores e documentos do Claude | **Sim** |
| Identificador pessoal em metadados Git (e-mail de autor de commits) | metadados de commits, não conteúdo; já registrado pelo Claude (S5) | **Sim** (mitigável para commits futuros pela configuração de privacidade de e-mail do GitHub) |
| Endereços de servidores | — | Não encontrado |
| Credenciais | — | Não encontrado |
| Informações de clientes | — | Não encontrado |

## 4. Risco efetivo
- **Privacidade/comercial: MODERADO.** O histórico expõe nomes/domínios, valores e datas de itens de outros projetos e a estrutura pessoal de hospedagem do fundador a qualquer leitor do repositório público. Isso não dá acesso a sistemas.
- **Comprometimento técnico: ZERO.** Não há credenciais, tokens, chaves, IPs privados, endereços de servidores ou dados de clientes no conteúdo publicado de `knowledge/manu` nem nos blobs históricos verificados.
- A sanitização reduz a exposição na versão atual (HEAD) de `manu/knowledge`, mas **não remove nada do histórico**.

## 5. Segredos ativos
- **Resultado: 0 segredos ativos encontrados.**
- Método: varredura por padrões de chave Anthropic, GitHub, AWS, Slack, Google, JWT, token de bot do Telegram e chave privada nos 3.001 blobs alcançáveis por todas as branches remotas, além de busca por arquivos `.env` rastreados.
- As ocorrências de padrão são apenas marcadores de formato em código, detectores de segredo e valores fictícios de teste em branches do Claude.
- **Pendência histórica documentada (não é segredo no repositório):** documentos do Claude (`docs/rc1/SECURITY_AUDIT.md`, `docs/fase-24x/DEFEITOS_EM_PRODUCAO.md`) registram uma credencial antiga exposta no histórico de shell da VPS, fora do GitHub. Ela foi removida desse histórico em 17/12/2026, mas a revogação está marcada como NÃO VERIFICÁVEL. Recomenda-se que o fundador confirme a revogação no painel do fornecedor.

## 6. Histórico e decisão
- O histórico Git **não foi reescrito** e nenhuma branch foi apagada.
- Decisão do fundador: manter o histórico como está (recomendado enquanto não houver segredo exposto) **ou** autorizar especificamente uma limpeza de histórico, sabendo que ela afeta clones e branches e não alcança cópias externas. Também cabe avaliar a exposição equivalente nas branches do Claude, que estão fora do escopo de escrita da Manu.
