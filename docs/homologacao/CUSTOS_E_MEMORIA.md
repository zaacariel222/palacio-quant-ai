# Custos e memória (21/12/2026) — sem nenhuma chamada paga

## Medido agora (PC de desenvolvimento, mercado falso, regras sem IA, 2 ativos, 24 agentes)
| Item | Valor medido |
|---|---|
| Memória do processo antes de criar o serviço | 57 MB |
| Depois de criar o serviço (24 agentes carregados, SQLite) | 94 MB |
| Depois de um ciclo completo de 2 ativos | 105 MB |
| Pico de memória Python alocada no ciclo | 8,2 MB |
| Tempo de um ciclo de 2 ativos (sem IA) | 1,0 s (criação do serviço: 1,3 s) |
| Custo de IA nesse ciclo | US$ 0,00 |
Script: o próprio teste `tests/test_homologacao_integrada.py` usa o mesmo mercado falso. Limite da medida: um ciclo, sem rede,
sem Ollama e sem API; **não prova** o consumo contínuo em Linux/Docker nem o vazamento em dias (NÃO VERIFICADO).

## Limites de memória configurados na VPS (arquivo `infra/docker-compose.vps.yml`, lido, não medido na VPS hoje)
API 1 GB · trabalhador 1 GB · Redis 128 MB · backup 256 MB · backup-contas 256 MB · proxy 256 MB · Prometheus 512 MB ·
PostgreSQL 1,5 GB (1536 MB) e Telegram 384 MB. Soma real dos tetos do arquivo: 5.376 MB (≈ 5,25 GiB) dos 8 GB: sobra pouca folga se todos chegarem ao teto. (Corrigido após revisão independente: a versão anterior atribuía os 1,5 GB a um modelo local e omitia o Telegram.)

## Custos de IA já medidos em produção (fontes existentes, não repetidas)
- 15–18/12: US$ 0,60 no mês até 18/12; Sonnet = 90% do gasto com 48 de 182 chamadas (`docs/fase-24t/CUSTO_REAL.md`).
- Por reunião sem conselho ≈ US$ 0,0005; com conselho ≈ US$ 0,04; média desde 16/12 US$ 0,0015 (`docs/fase-24l/RELATORIO_24L.md`).
- Orçamento: US$ 0,50/dia e US$ 5/mês. **Custo de 15/12 (US$ 0,454) nunca foi explicado.**

## Alavancas de custo e o que se sabe
| Alavanca | Situação |
|---|---|
| IA só em evento/oportunidade (`PALACIO_IA_POR_EVENTO`, `PALACIO_IA_SO_OPORTUNIDADE`) | existe; efeito medido só em 24-J (0 decisões mudadas pela IA) |
| Reaproveitar análise ("reaproveitada") e deduplicar | existe; ganho em US$ não medido separadamente |
| Triagem local (Ollama 3B) | lenta (≈ 130 s por resposta); não serve para ciclo curto |
| Usar Haiku onde Sonnet não mostrou ganho | avaliação 24-T não mostrou diferença significativa entre agentes; decisão é do fundador |
Nenhuma alteração de produção foi feita; nenhuma chamada paga.
