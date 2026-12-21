# Sondas do revisor independente, reexecutadas contra `28a5d0a`

Evidência da reexecução de 20/12/2026 (autorizada pelo fundador). **Não são testes da suíte:** ficam em `docs/` com
sufixo `.txt` para que nenhuma ferramenta os colete nem os execute no CI. Nada aqui altera `src`, `tests` ou `infra`.

- `test_sondas_revisor.py.txt` — as 13 sondas do revisor, **sem alteração**. Convenção do revisor: **PASSED = defeito reproduzido**.
- `test_sondas_adaptadas.py.txt` — as mesmas situações com asserções que dizem o que o código faz hoje (estado final de S4, S6, S7, S8, S9, S11, ativos diferentes).
- `test_sondas_carga.py.txt` — S1 em corrida real (duas instâncias sobre o mesmo arquivo, limite de 1 posição), com e sem carga de CPU.
- `test_sondas_s5_corrida.py.txt` — S5: parada do sistema contra compra por carteira de conta, em corrida.
- `bloqueio_rede.py.txt` — plugin que recusa qualquer conexão fora de 127.0.0.1 (nenhuma sonda saiu para a rede).
- `carga.py.txt` — gerador de carga de CPU (processos).
- `RESULTADOS.txt` — saída real da execução (inclui o controle contra `21c72ca`).

Como repetir, em cópia isolada (`git archive 28a5d0a`): copiar os `.py.txt` para `tests/` tirando o `.txt`, pôr
`bloqueio_rede.py` fora da cópia e rodar
`PYTHONPATH=<pasta do plugin> python -m pytest -p bloqueio_rede -p no:cacheprovider tests/test_sondas_revisor.py -rA`.
Variáveis: `REPS`, `CARGA` (processos de carga), `JANELA` (segundos, S5).
