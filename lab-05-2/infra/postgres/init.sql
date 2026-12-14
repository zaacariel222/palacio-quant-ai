-- postgres/init.sql — EXEMPLO, NÃO EXECUTADO, NÃO APLICADO A NENHUMA BASE
-- Quant Research Lab, Fase 05.2 (P09). Palácio Quant AI.
-- Script de inicialização de EXEMPLO para o PostgreSQL do
-- docker-compose.yml de exemplo. Não foi executado contra nenhuma base.
-- Antes de qualquer uso real: rever nomes, permissões e segredos,
-- e aplicar apenas com aprovação do proprietário.
-- Nota: as credenciais reais vivem no .env do servidor, nunca no Git.

-- Utilizador da aplicação já criado pelo docker-compose via variáveis
-- de ambiente (POSTGRES_USER / POSTGRES_PASSWORD). Aqui apenas se
-- criam extensões e tabelas de EXEMPLO, mínimas, para ilustrar o esquema.
-- Nenhuma tabela aqui representa o esquema real do Palácio Quant AI.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Tabela de exemplo: registo de auditoria (append-only, por desenho).
CREATE TABLE IF NOT EXISTS audit_log_exemplo (
    id          BIGSERIAL PRIMARY KEY,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    evento      TEXT NOT NULL,
    detalhe     JSONB NOT NULL DEFAULT '{}'::jsonb
);

-- Tabela de exemplo: estado de processamento (para retomada/idempotência).
CREATE TABLE IF NOT EXISTS processamento_exemplo (
    id          TEXT PRIMARY KEY,
    hash_sha256 TEXT NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('pending','validated','failed')),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Índices de exemplo.
CREATE INDEX IF NOT EXISTS idx_audit_log_exemplo_created_at
    ON audit_log_exemplo (created_at);
CREATE INDEX IF NOT EXISTS idx_processamento_exemplo_status
    ON processamento_exemplo (status);

-- Princípio: nunca apagar linhas de auditoria por aplicação;
-- retenção/arquivo só por procedimento documentado e aprovado.
