# Observação descritiva da hipótese B em sombra (Fase 24-I, autorizada pelo dono)

> **A hipótese B continua OFICIALMENTE REPROVADA** (`RESULTADO_V4.md`). A observação não é promoção nem aprovação, e nada que ela registrar muda essa decisão.

- **Configuração:** congelada em `OBSERVACAO_B.json`, igual à escolha final do V4: M = 50, top-20 líquidos, peso inverso à volatilidade, rebalanceamento às segundas, camada de risco com os limites do pré-registro, taxa de 0,15%, deslizamento de 0,05% e impacto. Se o código divergir do arquivo, a execução para sem gravar.
- **Início:** carteira simulada com patrimônio 1,0, primeira decisão no fechamento de 2027-01-11.
- **Isolamento:**
  - timer `palacio-v4-sombra-b` às 02:10 UTC, depois da sombra do V3;
  - contêiner `palacio-pesquisa` com 1 CPU e 2,5 GB, usuário 10001;
  - código congelado em `/var/lib/palacio-v4/codigo_sombra_b`, montado só para leitura;
  - grava apenas em `/var/lib/palacio-v4/sombra_b`;
  - rede só para a API pública de dados; sem credenciais, carteira oficial ou Testnet.
- **Registro diário** (`registro_b.jsonl`, uma linha por dia fechado, encadeada por hash):
  - sinal B, alvo depois do risco, execuções e custos;
  - patrimônio, caixa, exposição e posições;
  - estado do risco e motivos para ficar em caixa ou com exposição reduzida;
  - comparação com caixa, BTC comprar e manter e BTC ajustado ao mesmo risco.

  Se o recálculo mudar um dia já registrado, grava-se uma linha de divergência, nunca uma reescrita.
- **Pendência de decisão do dono:** excluir as stablecoins U e USDE do universo (AUDITORIA_24I §3.1). Isso pode ser feito antes de 11/01 sem contaminar nada.
- **Desinstalar:** `systemctl disable --now palacio-v4-sombra-b.timer`.
- **Testes:** `test_sombra_b.py` (6 testes): congelamento, elegibilidade, coleta sem rede, cadeia de hash, motivos de caixa e diário do motor. A verificação completa em dados reais, com início simulado em 02/11/2026, gerou 44 dias, 4 execuções e os motivos esperados (regime adverso).
