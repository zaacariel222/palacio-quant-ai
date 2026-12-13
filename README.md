# PALÁCIO QUANT AI

Sistema multiagente de inteligência financeira da **Palácio Digital**: 24 agentes, hierarquia,
motor de risco independente e corretora simulada.

> **Somente simulação.** Não há envio de ordens reais. Nada aqui é recomendação de investimento.
> Ainda não foi executado com dados reais da Binance nem com um modelo de IA real.

```bash
pip install -e ".[server,dev]"
pytest -rs
python scripts/run_simulation.py                        # dados sintéticos
cp .env.example .env && docker compose up -d --build    # API em http://127.0.0.1:8000/docs
```

- [Estado, pendências, custos e execução](PROJECT_STATUS.md)
- [Orientações para quem continuar](CLAUDE.md)
- [Auditoria técnica](TECHNICAL_AUDIT.md) · [Integração](INTEGRATION_REPORT.md)
- [Frontend](docs/FRONTEND_INTEGRATION.md) · [Risco](docs/risco.md)
