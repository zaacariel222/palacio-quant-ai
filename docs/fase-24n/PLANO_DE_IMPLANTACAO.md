# Fase 24-N — Plano de implantação segura (PROPOSTA; nada foi implantado)

**Pré-condição:** autorização específica do fundador, depois do fim do teste oficial (15/01/2027). Nada abaixo foi executado.

## Etapas
1. **Merge em branch de integração** (nunca direto na principal), suíte completa verde.
2. **Modo observação (sombra) por 72 h**: o monitor e o supervisor independente rodam lendo as tabelas existentes (`agent_state`, `ai_calls`, `audit`) e **apenas registram**; alertas só para arquivo local. Critério pré-fixado: 0 falsos "NÃO CONFIÁVEL" em 72 h; ≤ 2 alertas/dia.
3. **Alertas Telegram** (só envio, sem comandos): ligar após a etapa 2, com o canal existente; limite de 12/hora já implementado.
4. **Relatório diário** 08:00: ligar depois dos alertas.
5. **Blindagens com efeito no comportamento** (SENTINEL blindado, contratos, ORACLE em lote): somente depois de nova autorização, uma por vez, cada uma atrás de variável de ambiente desligada por padrão, com sombra de 72 h comparando decisões.
6. **Monitor externo** (fora da VPS): ver abaixo; decisão do fundador.

## Capacidade da VPS (2 vCPU, 7,9 GB) — medições somente leitura em 17/12/2026
- Memória: usada 4,1 GB, disponível 3,8 GB. Maior consumidor: contêiner Ollama (modelo local de sombra) **2,3 GiB**; núcleo do Palácio (api 111 MB + worker 185 MB + postgres 94 MB + telegram 100 MB + demais) ≈ 0,7 GB. Os módulos novos usam poucos MB: **cabem sem upgrade**.
- CPU: carga média 0,03–0,39 em 2 vCPU; ciclo medido ≈ 0,1 s de CPU por 1.800 s.
- Disco: 26 GB usados de 96 GB; banco ≈ 12 MB total; maior tabela `events` (8,2 MB, ≈ 11 mil linhas em ≈ 3,4 dias ≈ 2,5 MB/dia ≈ 75 MB/mês) → sem risco de disco no horizonte de anos; mesmo assim falta política de retenção/rotação documentada (recomendada).
- Conclusão: **8 GB bastam** para o projeto; o único consumo relevante opcional é o Ollama, que pode ser parado pelo fundador se faltar memória. Nenhum upgrade é necessário nem demonstrado.

## Monitoramento externo independente da VPS (avaliação)
Problema: se a VPS inteira cair (ou expirar em 14/01), nada dentro dela avisa. Modelo recomendado: **heartbeat** — a VPS faz uma requisição de saída periódica; um serviço externo avisa se ela parar. Alternativas sem custo adicional: usar o PC do fundador (só quando ligado) ou serviços com plano gratuito (limites **NÃO VERIFICADOS**). Não foi contratado nem configurado nada.

## Custos adicionais previstos
R$ 0 (código roda nos processos existentes). Monitor externo: opcional, a decidir.
