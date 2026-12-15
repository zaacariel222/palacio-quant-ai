# Correções da auditoria — commit fc802a5

## Problemas corrigidos

| Problema | Correção |
|----------|--------|
| Hash sobrescrito sem comparação | Valida SHA-256 antes de retomar; aborta se divergente |
| Checkpoint não diferencia estratégia | Isolado por task/symbol/strategy/version |
| Gravação não atômica | tempfile + rename |
| Apenas sma_signal | Suporta `--strategy adaptive` |
| Dockerfile sem volume | `VOLUME ["/lab/data"]` |

## Uso

```bash
# Bootstrap SMA
PYTHONPATH=. python batch_runner.py --task bootstrap --symbol BTCUSDT --strategy sma --n 10000

# Bootstrap adaptativo
PYTHONPATH=. python batch_runner.py --task bootstrap --symbol BTCUSDT --strategy adaptive --n 10000

# Retomar (valida hash)
PYTHONPATH=. python batch_runner.py --task bootstrap --symbol BTCUSDT --strategy sma --resume
```

## Docker (limites conservadores)

```bash
docker build -t quant-lab .
docker run --cpus=0.5 --memory=768m -v $(pwd)/data:/lab/data quant-lab
```

## Classificação

Nenhuma estratégia aprovada. Resultados exploratórios. Main preservada. VPS não modificada.
