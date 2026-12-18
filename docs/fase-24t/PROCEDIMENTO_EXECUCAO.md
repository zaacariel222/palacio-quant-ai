# Procedimento final da avaliação paga 24-T (mínimo de comandos)

**Limites fixos no código do assistente (não há opção para aumentá-los):** US$ 0,03/dia de avaliação · US$ 0,84 no total · US$ 0,50/dia e US$ 5/mês incluindo a produção · margem de US$ 0,10 para a produção · só Claude Haiku · 1 repetição.

## Um comando por dia
1. Peça ao assistente de código: "consulte o consumo da produção" → ele devolve dois números (hoje e mês, em US$; leitura somente).
2. No PowerShell, na pasta do projeto, rode **um** comando:
```powershell
cd "<pasta do projeto>"; ..\venv24q\Scripts\python.exe research/fase24/excelencia_24t/assistente_24t.py
```
(ou dê duplo clique em `research/fase24/excelencia_24t/Avaliar_24T.bat`).
3. O assistente mostra o progresso e o orçamento, pede os dois números, pede "SIM" e pede a chave por entrada protegida (não aparece na tela, não vai para histórico, arquivo, log nem variável de ambiente). Mostra o andamento a cada 10 chamadas e termina com a verificação do livro.
Repita nos dias seguintes (depois das 21:00 de Brasília = 00:00 UTC) até aparecer "AVALIAÇÃO CONCLUÍDA" (≈ 5–6 dias). Depois avise o assistente de código.
**Ensaio sem custo e sem chave:** acrescente `--ensaio` ao comando.

## Onde ficam os dados
Pasta persistente `C:\Users\<você>\PalacioAvaliacao24T\` (fora de `%TEMP%` e fora do repositório): `livro_pago_t.jsonl` (livro com cadeia de hash, fsync a cada chamada, resposta bruta + tokens + custo real), `progresso.log`. Retomada: o livro é a fonte da verdade; chamadas já feitas são puladas.

## Garantias verificadas por testes (sem rede/sem chave)
Teto diário de US$ 0,03 verificado **antes** (livro existente) e **depois** da execução; parcela diária respeitada e retomada no dia seguinte sem repetir; **virada do dia UTC durante a execução interrompe** (o consumo informado da produção deixa de valer); recusa iniciar a < 10 min da virada; margem da produção e limite mensal bloqueiam; livro adulterado recusa a execução; trava contra duas execuções simultâneas (e limpeza de trava órfã); chave inválida ou cancelamento não gastam nada; a chave não aparece no livro, na saída nem em arquivos.
Se parar por qualquer motivo, nada se perde: rode de novo.

## Atualização 18/12 (após o dia 1)
Teto de saída 700 tokens (o da produção). As respostas cortadas no teto antigo (400) são refeitas primeiro, preservando as originais; a ordem passa a intercalar as dimensões. O comando diário é o mesmo.
