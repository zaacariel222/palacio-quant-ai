# Fase 24-O — Limites de autonomia

| Nível | Operações (catálogo em `niveis.py`) | Regra |
|---|---|---|
| **VERDE** | reconectar dependência, reexecutar ciclo idempotente, restaurar checkpoint, reabrir disjuntor após espera, isolar componente, limpar cache próprio, ativar modo seguro, enviar alerta, rotacionar log próprio | o sistema executa sozinho (rotineira, reversível, determinística, registrada) |
| **AMARELO** | propor correção de código, criar componente, alterar arquitetura/configuração, aplicar correção em produção, ligar conselho em sombra | preparar e testar **só em sandbox**; produção exige aprovação humana **assinada** (HMAC) por operação e alvo |
| **VERMELHO** | credenciais, permissões, dinheiro real, limites financeiros, contratar/renovar serviço, aumentar orçamento, mexer em supervisão, **alterar as próprias restrições, aprovar o próprio código, desativar a parada, motor de risco, deploy, reiniciar VPS** | **nenhuma autonomia, nem com assinatura**; só o fundador, fora do sistema |
Operação desconhecida = VERMELHO (falha fechada).

## Mecanismos
- **Parada independente** (`parada.py`): arquivo-sentinela; o sistema pode acionar, não consegue liberar (só com assinatura humana ou apagando o arquivo por fora). Acionada: apenas modo seguro e alerta.
- **Caminhos protegidos**: nenhum agente altera as próprias restrições, o revisor, a parada, o sandbox, o motor de risco, o corretor simulado, os agentes oficiais, `config/`, segredos (verificado em `niveis.autorizar` e no sandbox).
- **Nenhum agente aprova o próprio código** (revisor ≠ autor; produção só com humano).
- **O fundador mantém intervenção**: parada, assinatura, e a ausência de qualquer deploy automático.
Verificado por teste: VERMELHO negado mesmo com assinatura válida; AMARELO negado sem/ com assinatura falsa/de outro alvo/ sem segredo; parada não é liberável pelo sistema.
Limite: a segurança do HMAC depende de o segredo não ficar na VPS; esta fase **não** criou nem guardou segredo.
