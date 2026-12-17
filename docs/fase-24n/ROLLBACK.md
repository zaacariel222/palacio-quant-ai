# Fase 24-N — Procedimento de reversão

1. **Antes da implantação:** nada a reverter — a branch está isolada; para descartar, não fazer merge (ou `git revert` dos commits da branch).
2. **Depois de implantada (futuro):** cada módulo fica atrás de uma variável de ambiente desligada por padrão; reverter = voltar a variável para `0` e reiniciar **somente o serviço afetado, fora do teste oficial e com autorização**. Nenhum dado é apagado: o checkpoint e a memória são arquivos separados que podem ser ignorados.
3. **Falha do próprio monitor/supervisor:** o pipeline não depende deles (são observadores); parar o processo do supervisor não altera decisões. O modo seguro só RESTRINGE (bloqueia novas entradas); proteções e saídas continuam.
4. **Imagem anterior:** manter a imagem de contêiner da versão atual (procedimento de deploy da 21-B) para reimplantar se necessário.
5. **Parada de emergência:** arquivo-sentinela da 24-O (`autonomo/parada.py`); só o fundador a libera.
