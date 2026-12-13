-- PALÁCIO QUANT AI — torna a SUA conta proprietária (Supabase → SQL Editor).
-- Antes: crie a conta (Authentication → Users → Add user, com "Auto Confirm User"), entre no site e ative o 2FA
-- na tela da sua conta. Depois rode os 3 passos, um de cada vez, trocando o e-mail nos três.
-- O papel fica em app_metadata, que o próprio usuário não consegue alterar. Nada aqui envolve dinheiro real.

-- PASSO 1 — Conferência (não altera nada). Deve aparecer UMA linha, com email_confirmado e tem_2fa = true.
select u.id,
       u.email,
       u.email_confirmed_at is not null as email_confirmado,
       exists (select 1 from auth.mfa_factors f
                where f.user_id = u.id and f.factor_type = 'totp' and f.status = 'verified') as tem_2fa,
       u.banned_until,
       u.deleted_at,
       u.raw_app_meta_data ->> 'palacio_role' as papel_atual
  from auth.users u
 where lower(u.email) = lower('SEU-EMAIL@exemplo.com');

-- PASSO 2 — Aplicar. Só altera se TODAS as verificações passarem; senão mostra o motivo e não muda nada.
do $$
declare
  alvo constant text := 'SEU-EMAIL@exemplo.com';
  n integer;
  u auth.users%rowtype;
begin
  select count(*) into n from auth.users where lower(email) = lower(alvo);
  if n <> 1 then
    raise exception 'Esperava 1 conta com o e-mail %, encontrei %.', alvo, n;
  end if;
  select * into u from auth.users where lower(email) = lower(alvo);
  if u.email_confirmed_at is null then
    raise exception 'O e-mail da conta ainda não foi confirmado.';
  end if;
  if u.deleted_at is not null then
    raise exception 'A conta está apagada.';
  end if;
  if u.banned_until is not null and u.banned_until > now() then
    raise exception 'A conta está bloqueada.';
  end if;
  if not exists (select 1 from auth.mfa_factors f
                  where f.user_id = u.id and f.factor_type = 'totp' and f.status = 'verified') then
    raise exception 'Ative o 2FA (aplicativo autenticador) no site antes de virar proprietário.';
  end if;
  if exists (select 1 from auth.users o
              where o.id <> u.id and o.raw_app_meta_data ->> 'palacio_role' = 'proprietario') then
    raise exception 'Já existe outra conta proprietária. Confira no passo 3 antes de continuar.';
  end if;
  update auth.users
     set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb) || jsonb_build_object('palacio_role', 'proprietario')
   where id = u.id;
  raise notice 'Pronto: % agora é proprietário. Saia do site e entre de novo.', alvo;
end
$$;

-- PASSO 3 — Verificação: todas as contas com papel. Deve haver exatamente um proprietário.
select email, raw_app_meta_data ->> 'palacio_role' as papel
  from auth.users
 where raw_app_meta_data ? 'palacio_role'
 order by papel, email;

-- Outros papéis (visualizador, operador, administrador): no PASSO 2, troque 'proprietario' pelo papel e remova o
-- bloco "Já existe outra conta proprietária". Para tirar o papel de alguém:
--   update auth.users set raw_app_meta_data = raw_app_meta_data - 'palacio_role' where lower(email) = lower('...');
-- e encerre as sessões da pessoa pelo site.
