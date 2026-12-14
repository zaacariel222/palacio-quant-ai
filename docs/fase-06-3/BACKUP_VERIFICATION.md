# Verificação do backup mais recente — Fase 06.3b (14/12/2026)

## Pacote completo mais recente

| Item | Valor |
|---|---|
| Arquivo | `palacio-preservacao-20261214T013126Z.tar.gz` (na pasta local de preservação do proprietário, fora dos repositórios) |
| **SHA-256 completo** | `30c40c1c7c51d67a76b3530871317cc097747b9d0d814e500ca14808f119158c` |
| Tamanho | 9 301 686 bytes |
| Conteúdo | 48 arquivos |
| Versão do código no pacote | `6c5f097` |
| `verificar` (hash de cada arquivo, `integrity_check` do SQLite, contagens) | **íntegro** |
| Restauração de teste numa pasta vazia | ok |

O pacote inclui:
- banco do trabalhador: candles 19 208; fila 5; passos 2;
- banco de previsões: início 1; previsões 4; resultados 0; detalhes 4;
- memórias e estado da pesquisa contínua;
- resultados das Fases 06 a 06.3 e do laboratório do site.

O pacote **não** vai para nenhum repositório: o manifesto contém caminhos locais.

## Cópia externa — estado: **PENDENTE (não confirmada)**

Nenhuma cópia fora deste computador foi vista até agora. Ela só será registrada como concluída quando três condições forem atendidas:

1. o arquivo existir no destino externo;
2. o SHA-256 completo dele for igual ao de cima;
3. a verificação interna do pacote passar.

A ferramenta faz as três conferências e grava cada uma num registro só de acréscimo. Rodar a partir do destino, ou de uma cópia baixada de lá:

```
python research/fase063/preservacao.py conferir-copia <caminho da cópia externa> \
  --sha256 30c40c1c7c51d67a76b3530871317cc097747b9d0d814e500ca14808f119158c \
  --registro <pasta de preservação>/REGISTRO_VERIFICACOES.jsonl
```

- **Saída 0** e `"estado": "confirmada"`: a cópia está concluída.
- **Qualquer outra saída:** `"nao_confirmada"`, com o motivo (arquivo ausente, hash divergente, hash incompleto ou pacote corrompido).
- Um hash abreviado é recusado: só o SHA-256 completo (64 caracteres hexadecimais) vale.

O teste automatizado `test_copia_externa_so_confirma_com_hash_completo_e_integra` cobre três recusas (arquivo ausente, hash abreviado e hash divergente) e o caso confirmado. A recusa por pacote corrompido usa a mesma `verificar()` testada em `test_preservacao.py`.

A ferramenta também foi rodada no arquivo original, e o resultado foi `confirmada`. Isso **só** prova que ela funciona: não é a cópia externa.
