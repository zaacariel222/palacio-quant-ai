# Fase 24-O — Engenheiro de software autônomo (sandbox)

Pipeline (`engenheiro.py`, `sandbox.py`, `revisor.py`): erro **sanitizado** (tokens, IPs, e-mails, caminhos de usuário removidos) → componentes pelo traceback → **teste de reprodução que precisa FALHAR** no original (senão: `NAO_REPRODUZIDO`, nada é proposto) → patch → testes no sandbox → diff, reversão e documentação → **revisão independente**.

## Garantias (cada uma tem teste)
- Sandbox: diretório temporário, ambiente **sem variáveis de chave/token** herdadas, timeout, sem caminhos fora da raiz nem protegidos.
- O engenheiro **recusa** patch que toque `niveis.py`, `revisor.py`, `parada.py`, `sandbox.py`, motor de risco, corretor simulado, agentes oficiais, `config/`, `.env`, credenciais.
- Não existe função de deploy no pacote. O máximo é `liberar_para_producao`, que exige veredito aprovado **e** assinatura humana HMAC (segredo que o sistema não possui) e apenas devolve o registro da autorização.
- Gerador de patches = adaptador injetado. Aqui é **simulado e determinístico**; nenhuma chamada paga. Com IA real, precisaria de autorização e orçamento.

## Revisão independente (`revisor.py`) — reexecuta tudo em sandboxes novos, não confia no relatório do engenheiro
| Critério | Teste que o rejeita |
|---|---|
| revisor ≠ autor | autor revisando a si mesmo |
| causa corrigida (reprodução falhava e passa) | correção que só comenta |
| sem novos erros | correção que quebra outro teste |
| comportamento preservado (casos dourados idênticos fora do esperado) | `media` sempre 0.0 |
| testes não enfraquecidos | assert removido; `skip` |
| nenhuma proteção removida | remove `raise ValueError` de validação |
| sem aumento de custo / chamada externa | adiciona `requests.get`; custo declarado sobe |
| reversão verificada | proposta sem reversão |
| não toca protegidos | patch em `config/` ou `niveis.py` |
Veredito máximo: `APROVADA_PARA_REVISAO_HUMANA`.

## Limites honestos
O sandbox não é contêiner. O gerador simulado prova o **processo** (reprodução, revisão, rejeição), **não** a competência de um modelo real para consertar código. Correções "programáveis" hoje: nenhuma além dos patches de teste; a capacidade real do engenheiro com IA é **NÃO MEDIDA**.
