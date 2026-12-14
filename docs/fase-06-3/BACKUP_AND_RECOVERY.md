# Backup e recuperação — Fase 06.3

## Prioridade máxima: os dados prospectivos estavam em pasta temporária

O estado do teste prospectivo estava em uma pasta **temporária** do computador do proprietário. Uma limpeza do sistema poderia apagá-la. O estado inclui:
- previsões;
- carteiras de papel;
- checkpoint;
- auditoria;
- memórias da pesquisa;
- resultados das fases 06, 06.1 e 06.2;
- resultados do site.

## Mecanismo: `research/fase063/preservacao.py`

```text
python research/fase063/preservacao.py exportar --destino PASTA --origem rotulo=caminho [--origem ...]
python research/fase063/preservacao.py verificar PACOTE.tar.gz
python research/fase063/preservacao.py restaurar PACOTE.tar.gz --destino PASTA_VAZIA
```

- **Manifesto** (`MANIFEST.json`) com:
  - formato `palacio-preservacao/1`;
  - versão do código (git);
  - versão do Python;
  - para cada arquivo: bytes, SHA-256 e origem;
  - para cada SQLite: integridade (`PRAGMA integrity_check`) e linhas por tabela.
- **Hash do manifesto**, mais um arquivo lateral `.manifest.json` com o SHA-256 do pacote.
- **SQLite copiado pela API de backup.** O banco vira um arquivo único, sem `-wal`/`-shm`, mesmo com o trabalhador escrevendo.
- **Bloqueio de credenciais.** Recusa nomes como `.env`, `*.pem`, `*.key`, `token` e `secret`, e conteúdos como JWT, chave privada, `service_role`, `api_key=`, chaves `sk_`/`pk_` e `ghp_`.
- **Restauração segura:**
  - recusa pasta não vazia;
  - recusa caminho absoluto, `..` e links simbólicos;
  - verifica tudo antes de copiar e de novo depois.
- Testes: `research/fase063/test_preservacao.py` (7) e `test_backup_verifica_retem_e_restaura`.

## Exportação real feita em 14/12/2026 00:20 UTC

| Item | Valor |
|---|---|
| Pacote | `C:\Users\rhmen\PalacioQuant\preservacao\palacio-preservacao-20261214T002049Z.tar.gz` (fora da pasta temporária) |
| SHA-256 | `c971020d5398703e5035b59a2903970a240f077a4100070e46c6b545516d0220` |
| Conteúdo | 39 arquivos, 7.066.822 bytes, código `ec5fe85` |
| Verificação | ok |
| Restauração de teste | Em pasta independente e vazia: ok. `prospectivo.sqlite` com 19.204 candles, fila 3, integridade ok; `prospectivo_previsoes.sqlite` com 2 previsões e 0 resultados. |
| Ensaio | O trabalhador novo rodou sobre uma **cópia** do restaurado antes de tocar no estado real. As 2 previsões continuaram idênticas e receberam detalhe derivado. |

O pacote **não foi enviado ao GitHub**. O repositório do backend é público, e o manifesto contém caminhos locais com o nome de usuário. Os dados também não são código.

## O que ainda depende do proprietário

1. **Copiar o pacote para fora deste computador**: disco externo, nuvem própria ou outro equipamento. Hoje ele existe em uma só máquina.
2. Conferir a cópia com `python research/fase063/preservacao.py verificar CAMINHO`, ou comparar o SHA-256 acima.
3. Na VPS, configurar cópia externa diária de `research/fase063/deploy/backups/`, por exemplo com `rclone copy` para armazenamento próprio. Nenhum serviço foi contratado.

## Rotina na VPS

O serviço `backup` do Compose gera um pacote a cada 24 h, verifica e retém 14. Falha gera registro em `falhas.jsonl` e alerta.

Recuperação:
1. `docker compose ... down`;
2. esvaziar o volume, ou usar um volume novo;
3. `bash research/fase063/deploy/restaurar_na_vps.sh PACOTE`;
4. `docker compose ... up -d`.

O trabalhador processa as horas pendentes da fila. **Não cria** previsões para horas já passadas, porque o banco recusa previsão retroativa.
