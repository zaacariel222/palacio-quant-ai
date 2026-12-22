# Matriz dos achados da Manu (A1–A5 e pontos P1–P4)

Fonte: `knowledge/manu/sincronizacao/fiscalizacao_2026-12-22.json` (autoria da Manu, informação sem autoridade). Cada linha foi reproduzida ou verificada pelo Claude.

## A1 — O McNemar conselho x voto depende de como o voto é contado (voto fundido pelo corretor vs voto cego ao gabarito).
- **Gravidade:** média (conclusão estatística)
- **Evidência:** docs/homologacao/dados/m10_investigacao_98_18.json: voto M9 0,9576; voto cego 0,9455; conselho 0,9818 (ambos).
- **Reprodução:** python research/homologacao/inteligencia_coletiva/ic_voto_cego_mcnemar.py (sem chamadas pagas)
- **Correção/resposta:** Achado CONFIRMADO. Pareamento reexecutado: conselho vs voto M9 = 4x0 (p exato 0,125); conselho vs voto cego = 6x0 (p exato bilateral 0,03125). Sem correção para múltiplas comparações; com Holm sobre 5 contrastes o limiar do menor p é 0,01: NÃO atingido. Conclusão revista: efeito sensível à definição do voto; continua in-sample e dependente da calculadora; não é demonstração.
- **Teste:** tests/test_m11_achados_manu.py::test_a1_voto_cego_6x0
- **Situação final:** CONFIRMADO_E_REEXECUTADO (conclusão qualificada, não promovida)

## A2 — O experimento E1 mistura duas variáveis (formato/ordem + calculadora devolvida).
- **Gravidade:** alta (desenho não identifica causa)
- **Evidência:** docs/homologacao/M10_TREINAMENTO_SEM_API_E_ORCAMENTO.md §3 (braço B: ordem + resultado da calculadora).
- **Reprodução:** leitura do desenho; ver E1_FATORIAL
- **Correção/resposta:** Achado CONFIRMADO. Desenho fatorial separado (formato original, ordem, ferramenta, instrução+ferramenta) preparado na branch claude/e1-fatorial; protocolo anterior preservado; nada executado (sem chamadas pagas).
- **Teste:** testes da branch claude/e1-fatorial (hash do protocolo novo)
- **Situação final:** CORRIGIDO_NO_PAPEL (nenhuma execução; exige autorização para custo)

## A3 — conhecimento-sync.yml não cobre a Manu (não existe em main nem nas branches dela; cron só roda na branch padrão).
- **Gravidade:** média
- **Evidência:** Nenhum evento 'schedule' em 30 execuções do workflow (apenas push); workflow existe só em branches claude/*.
- **Reprodução:** API de Actions: eventos por workflow (script /tmp/ci7.py na sessão)
- **Correção/resposta:** Parcial e estrutural: o push dispara o workflow da branch enviada, logo push em manu/** só dispara se o arquivo existir ali. Solução sem a main: mecanismo sob demanda (kc_central/atualizacao_para) e leitura por `git fetch` pelos participantes. Solução completa exige o workflow na main (decisão do fundador).
- **Teste:** tests/test_m11_gatilho.py::test_workflow_usa_arquivos_e_nao_so_a_mensagem_do_commit
- **Situação final:** LIMITACAO_ESTRUTURAL (depende do fundador)

## A4 — Horário declarado no futuro em ESTADO_ATUAL.json do Claude (03:15Z posterior ao commit).
- **Gravidade:** baixa
- **Evidência:** knowledge/claude/ESTADO_ATUAL.json @0ea5115: ultima_sincronizacao_utc 03:15:00Z; commit f7a06ba 03:09:51Z.
- **Reprodução:** grok_verifica.verificar (checagem de horário) ou comparar com `git log -1 --format=%cI`
- **Correção/resposta:** Confirmado. O ESTADO_ATUAL.json do Claude agora é GERADO (kc_central.estado_json) com o relógio da geração, sempre anterior ao commit; nenhum horário é digitado. Observação: o mesmo defeito foi encontrado e registrado no ESTADO do Grok (10:45Z em commit de 10:43Z).
- **Teste:** tests/test_m11_achados_manu.py::test_a4_estado_gerado_sem_horario_futuro
- **Situação final:** CORRIGIDO

## A5 — M9 e M10 divergem sobre o papel da calculadora ('o benefício vem da calculadora' vs calculadora x conselho sem calculadora 3x0, p 0,25).
- **Gravidade:** média
- **Evidência:** M9_EVOLUCAO_COGNITIVA.md (resultados negativos) e M10_INVESTIGACAO_98_18.md §3.
- **Reprodução:** docs/homologacao/dados/m10_investigacao_98_18.json: calculadora.mcnemar_com_vs_sem
- **Correção/resposta:** Reconciliação: os dois descrevem os mesmos 3 itens (matematica-02, matematica-07, calibracao-00). A frase do M9 é uma ATRIBUIÇÃO não demonstrada: os 3 ganhos vêm da calculadora, mas 3x0 tem p exato 0,25. Redação válida: 'o ganho observado coincide com itens decididos pela calculadora; não significativo'. Nota de reconciliação anexada ao M9 (original preservado).
- **Teste:** tests/test_m11_achados_manu.py::test_a5_nota_de_reconciliacao_no_m9
- **Situação final:** CORRIGIDO (nota anexada; conclusão qualificada)

## P1 — Filtro indiscriminado [skip-sync] no workflow (runs 50964620569 e 50964718137 ignorados).
- **Gravidade:** alta
- **Evidência:** Workflow pulava o job pela mensagem do commit de cabeça; aa0c742 alterava tests/test_fase24p_integracao.py.
- **Reprodução:** pytest tests/test_m11_gatilho.py
- **Correção/resposta:** kc_gatilho decide pelos arquivos de TODOS os commits do push; [skip-sync] só vale sem arquivo relevante; próprios ignorados (anti-laço); concorrência sem cancelamento.
- **Teste:** tests/test_m11_gatilho.py (11)
- **Situação final:** CORRIGIDO

## P2 — Divergência entre leitura.json, sincronizacao.json e ESTADO (820bc5e / cea406b / aa4416b).
- **Gravidade:** média
- **Evidência:** Registros do Claude apontavam SHAs diferentes; marcar_leitura usava um único 'último commit' para qualquer ref (defeito encontrado nesta rodada: atribuiu o SHA da Manu ao Grok).
- **Reprodução:** pytest tests/test_m11_importador_sync.py tests/test_m11_central_tripla.py
- **Correção/resposta:** Fonte canônica = ref de cada participante; ESTADO_ATUAL.md e ESTADO_ATUAL.json gerados do Git; histórico anterior arquivado; marcação de leitura por ref exige SHA ancestral e hash igual.
- **Teste:** tests/test_m11_central_tripla.py::test_memoria_canonica_*
- **Situação final:** CORRIGIDO

## P3 — Contradições do ESTADO_ATUAL.md (volta confirmada vs NÃO CONFIRMADA).
- **Gravidade:** baixa
- **Evidência:** Linhas 5/12 vs 15 do ESTADO; INTEGRACOES_E_LIMITES.md linha 8.
- **Reprodução:** leitura dos arquivos
- **Correção/resposta:** ESTADO regenerado; INTEGRACOES_E_LIMITES.md atualizado; original em knowledge/historico/.
- **Teste:** idem P2
- **Situação final:** CORRIGIDO

## P4 — Compatibilidade CRLF/LF no Windows (hash de arquivos congelados).
- **Gravidade:** média
- **Evidência:** 3 falhas em test_m10_cargos no Windows: hash do working tree 96cd53c1… vs 2864b3e2… registrado.
- **Reprodução:** pytest tests/test_eol_congelados.py (checkout limpo com autocrlf=true)
- **Correção/resposta:** .gitattributes com eol=lf nos congelados e em knowledge/; bytes versionados inalterados (hash original preservado); verificação de hash NÃO enfraquecida.
- **Teste:** tests/test_eol_congelados.py
- **Situação final:** CORRIGIDO (CI Linux e checkout Windows simulado)
