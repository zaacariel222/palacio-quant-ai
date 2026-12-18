# Compatibilidade com a VPS atual — Fase 24-Q

VPS: 8 GB de memória (≈ 4,1 GB em uso), 2 vCPU, disco 26/96 GB usados (leitura feita na 24-N; **não relida nesta fase**: não houve acesso à VPS). Orçamento Anthropic: US$ 0,50/dia e US$ 5/mês. **Nada aqui foi executado na VPS**; os números vêm de simulação local e são extrapolações onde dito.

## Processamento (medido nesta máquina, mercado sintético, sem rede)
- Ciclo completo dos 24 agentes + persistência + monitor + alertas: **média ≈ 0,77 s, p95 ≈ 0,90 s, máx ≈ 1,26 s** em 500 ciclos (um núcleo).
- **Gargalo identificado (perfil de 30 ciclos): E/S de banco, não cálculo.** `store.recall` → `resultados_ate` consome ≈ 8 s dos 13,9 s medidos (≈ 58 %); o restante é dominado por consultas SQLite de `Store.agent_states` / `db.execute` (a recursão infla o tempo acumulado que o perfilador mostra). O custo **cresce com o tamanho do banco**: ≈ 595 ms nos 50 primeiros ciclos → ≈ 830 ms nos 50 últimos (+40 % em 500 ciclos).
- **Extrapolação (linear, NÃO medida):** ≈ 0,5 ms a mais por ciclo acumulado ⇒ ≈ 5 s/ciclo após 1 ano de ciclos horários. Com ciclos a cada 30 min isso continua muito abaixo do intervalo, mas a consulta é candidata a índice/arquivamento antes de operar por anos. **Código de produção (`store.py`) não foi alterado.**
- CPU total estimada para ≈ 48 ciclos/dia: ≈ 40 s de CPU/dia — desprezível para 2 vCPU.

## Memória
Pico do processo Python de homologação: **≈ 18 MB** (500 ciclos); estável (2 → 3 MB entre o ciclo 100 e o 500). Cabe com folga nos ≈ 3,9 GB livres. Cada processo-trabalhador novo é um interpretador Python separado (dezenas de MB); a trava de escritor único impede dois ao mesmo tempo na mesma pasta.

## Disco
≈ 70 KB por ciclo (≈ 35 MB / 500 ciclos) ⇒ ≈ 3,4 MB/dia ⇒ ≈ 1,2 GB/ano com 48 ciclos/dia. Cabe nos ≈ 70 GB livres; precisa de rotina de arquivamento a longo prazo (**não implementada**).

## Orçamento de IA (estimativa, sem chamada paga)
Prompts reais montados pelo pipeline foram medidos em tamanho (provedor simulado) e valorados com `config/models.yaml`, assumindo o **teto** de 700 tokens de saída por chamada (pior caso): ciclo com conselho completo (5 chamadas) ≈ **US$ 0,032**. Logo: ≈ 16 ciclos/dia no teto de US$ 0,50, e ≈ **157 ciclos com conselho por mês** no teto de US$ 5 (≈ 5 por dia em média). O limite mensal é o que vale (US$ 0,50/dia sozinho permitiria ≈ US$ 15/mês). Conclusão: o conselho de IA só cabe **em oportunidades** (como já ocorre), não em todo ciclo. É estimativa; o gasto real só se conhece pelo uso do provedor.

## Conclusão
Processamento, memória e disco são compatíveis com a VPS. O recurso escasso é o **orçamento de IA**, já protegido por limite diário, limite mensal (que sobrevive a reinício) e pausa após falhas. **Pendente:** índice/arquivamento do banco; medição na própria VPS (somente leitura, quando autorizada).
