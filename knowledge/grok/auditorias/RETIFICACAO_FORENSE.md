# Retificação da Auditoria Forense

**Autor:** Grok  
**Data UTC:** 2026-12-22T11:10:00Z

## Erro anterior

Na auditoria publicada no commit 8b200738331157025f3b62883f9e51cd4dd4f143, afirmei incorretamente que os dados das 429 operações não estavam disponíveis no repositório.

**Localização real:** `research/fase24/auditoria_24k/OPERACOES_24K.json` no mesmo commit `f8b14c6ae5809836bef831b7a78bef635746f5de`.

**Motivo da falha:** a busca por caminhos em `research/homologacao/prejuizos/` e por termos genéricos não localizou o arquivo na pasta `fase24/auditoria_24k/`. O arquivo `dados_locais.py` referencia o caminho, mas a investigação inicial não o seguiu.

## Diferenciação

- **Dados de operações:** disponíveis e agora examinados (429 registros individuais).
- **Sinais completos por agente:** ainda ausentes. Os campos disponíveis incluem `motivo_entrada`, `motivo_saida`, `regime_30d`, mas não o conjunto completo de sinais de todos os 24 agentes por operação.

## Recálculo independente (confirmado)

- 429 operações
- 131 vencedoras, 298 perdedoras
- Bruto: -US$ 135,58
- Líquido: -US$ 743,51
- BTC: 211 ops, -US$ 332,39
- ETH: 218 ops, -US$ 411,12
- Alvo: 34 ops, +US$ 1.052,59
- Stop: 46 ops, -US$ 820,33
- TREND: 349 ops, -US$ 975,76

Os agregados reportados pelo gestor estão corretos.

Histórico da conclusão incorreta preservado nos commits anteriores.
