-- PALÁCIO QUANT AI — PROPOSTA (não executada): fechar a chamada pública de public.rls_auto_enable().
-- Onde: Supabase → SQL Editor do projeto oixtjkcognixmnlqncrr. Só rode com autorização do proprietário.
--
-- Situação lida em 2026-12-13 (somente leitura):
--   dono postgres, SECURITY DEFINER, search_path=pg_catalog, retorna event_trigger;
--   EXECUTE concedido a PUBLIC, anon, authenticated, service_role e postgres;
--   gatilho de evento ensure_rls (ddl_command_end; CREATE TABLE, CREATE TABLE AS, SELECT INTO), habilitado.
--   Avisos do Supabase: lints 0028 e 0029 (função SECURITY DEFINER exposta em /rest/v1/rpc/rls_auto_enable).
--
-- O gatilho de evento chama a função diretamente, sem checar EXECUTE dos papéis da API; por isso a proteção
-- ensure_rls continua funcionando. Nada aqui altera, desativa ou apaga o gatilho.

-- PASSO 1 — Aplicar (somente a retirada de EXECUTE dos papéis da API).
revoke execute on function public.rls_auto_enable() from public, anon, authenticated;

-- PASSO 2 — Conferir: permissões e gatilho.
select p.proacl::text as permissoes,
       (select e.evtenabled::text from pg_event_trigger e where e.evtname = 'ensure_rls') as ensure_rls_habilitado
  from pg_proc p join pg_namespace n on n.oid = p.pronamespace
 where n.nspname = 'public' and p.proname = 'rls_auto_enable';
-- Esperado: permissoes sem "=X", "anon=X" e "authenticated=X"; ensure_rls_habilitado = O.

-- PASSO 3 — Teste do gatilho (cria e apaga uma tabela vazia; deve mostrar rls_ligado = true).
create table public._teste_rls (id int);
select relrowsecurity as rls_ligado from pg_class where oid = 'public._teste_rls'::regclass;
drop table public._teste_rls;

-- Para desfazer o PASSO 1:
--   grant execute on function public.rls_auto_enable() to anon, authenticated;
