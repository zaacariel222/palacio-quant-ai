# PALÁCIO QUANT AI

Sistema multiagente de inteligência financeira da **Palácio Digital**: 24 agentes, hierarquia,
motor de risco independente e corretora simulada.

> **Somente simulação.** Não há envio de ordens reais. Nada aqui é recomendação de investimento.
> Já roda com dados públicos reais da Binance; ainda não foi usado com um modelo de IA real.

```bash
pip install -e ".[server,dev]"
pytest -rs
python -m palacio validate-binance      # confere a Binance real
python scripts/e2e.py                   # API + trabalhador com dados reais
cp .env.example .env                    # preencha POSTGRES_PASSWORD e SUPABASE_URL
docker compose up -d --build            # API em http://127.0.0.1:8000/docs · painel de IA em /painel
```

- [Implantação passo a passo e consumo estimado](docs/IMPLANTACAO.md)
- [Conectar o Lovable](LOVABLE_CONNECTION_GUIDE.md)
- [Estado, pendências, custos e execução](PROJECT_STATUS.md)
- [Orientações para quem continuar](CLAUDE.md) · [Risco](docs/risco.md)
- [Auditoria técnica](TECHNICAL_AUDIT.md) · [Integração](INTEGRATION_REPORT.md)
