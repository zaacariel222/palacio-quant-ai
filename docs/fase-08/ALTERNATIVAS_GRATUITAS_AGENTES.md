# Alternativas gratuitas para os 4 agentes desconectados — Fase 08 (estudo; nada ativado)

**Agentes:** SUPERVISOR, CHALLENGER, STRATEGIST e MAGNUS. Hoje ficam `desconectado` porque não há chave paga, e a decisão é sempre WAIT, com 0 ordens.

**Regra:** nenhuma alternativa pode inventar inteligência. Cada relatório precisa declarar o modo usado (`ia`, `regras` ou `local`), e o motor de risco continua soberano.

| Opção | Custo | O que muda | Riscos e limites | Estado |
|---|---|---|---|---|
| **A. Modo por regras** (`PALACIO_RULES_FALLBACK=1`), já existe no código | US$ 0 | CHALLENGER junta as objeções de todos os analistas. MAGNUS decide por regra fixa sobre os sinais do campo. SUPERVISOR e STRATEGIST continuam desconectados | Passa a gerar decisões BUY/SELL **simuladas** por regra determinística, não por IA. Precisa ser rotulado como "regras" em todas as telas. No beta local, 12 de 14 reuniões usaram esse modo | Desligado no VPS, por decisão anterior de segurança. **Requer sua aprovação** |
| **B. Modelo local na VPS** (Ollama + modelo aberto de 1,5–3 bilhões de parâmetros, via `PALACIO_LOCAL_URL`); o gateway já suporta, rota `local` em `config/models.yaml` | US$ 0 (usa a VPS) | Os 4 agentes passam a produzir texto com um modelo pequeno, marcado como `local` e com custo zero no painel | ~2–2,5 GB de RAM, que cabem: hoje usamos ~1 GB de 7,9 GB. Na CPU de 2 núcleos, cada resposta leva de **1 a 3 minutos**, e o limite atual por chamada (30 s) precisaria subir. A qualidade de um modelo pequeno é **muito inferior** e precisa ser medida antes de influenciar decisões. Exige baixar a imagem (~1 GB) e o modelo (~2 GB) na VPS | **Requer sua aprovação** (novo serviço e downloads) |
| **C. Cotas gratuitas de provedores** | US$ 0 dentro da cota | Chamadas reais a um modelo grande | Exige criar conta e chave em serviço externo. As cotas mudam sem aviso, e os termos de uso dos dados precisam ser lidos. **Não verificado**: não criei conta nem consultei preços | Não feito: criar conta exige sua ação |
| **D. Manter desconectado** | US$ 0 | Nada | Nenhuma decisão de mercado é tomada; a pesquisa e os 20 analistas seguem rodando | **Estado atual** |

**Recomendação técnica**
- Testar B **em sombra**: o modelo local responde, mas a decisão oficial continua WAIT. Medir por 7 dias, com `research/fase07/avaliacao_decisoes.py`, se as respostas teriam sido melhores que WAIT. Só depois decidir se elas entram no conselho.
- A ativa decisões por regra imediatamente e deve ser escolhida conscientemente, não como atalho.
