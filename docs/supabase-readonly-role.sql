-- ============================================================================
-- UfcLabs — Role Somente-Leitura para o Produto Web (Supabase / PostgreSQL)
-- ============================================================================
-- Executar uma única vez no Supabase SQL Editor (como usuário `postgres`).
-- Substitua `TROCAR_POR_SENHA_FORTE_ALFANUMERICA` por uma senha forte (apenas
-- letras e números evita problemas de URL-encoding em connection strings).
-- ============================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ufclabs_web_reader') THEN
        CREATE ROLE ufclabs_web_reader
            LOGIN
            PASSWORD 'TROCAR_POR_SENHA_FORTE_ALFANUMERICA'
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION;
    END IF;
END
$$;

-- Protege o free tier contra queries lentas originadas da aplicação web
ALTER ROLE ufclabs_web_reader SET statement_timeout = '10s';
ALTER ROLE ufclabs_web_reader SET default_transaction_read_only = on;

-- Garante isolamento total: sem acesso a raw, staging ou public
REVOKE ALL ON SCHEMA public FROM ufclabs_web_reader;
REVOKE ALL ON SCHEMA raw FROM ufclabs_web_reader;
REVOKE ALL ON SCHEMA staging FROM ufclabs_web_reader;
REVOKE ALL ON ALL TABLES IN SCHEMA raw FROM ufclabs_web_reader;
REVOKE ALL ON ALL TABLES IN SCHEMA staging FROM ufclabs_web_reader;

-- Concede leitura exclusiva no schema analítico `marts`
GRANT USAGE ON SCHEMA marts TO ufclabs_web_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA marts TO ufclabs_web_reader;

-- Garante que novas tabelas criadas pelo dbt (como role `postgres`) herdem SELECT
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA marts
    GRANT SELECT ON TABLES TO ufclabs_web_reader;

-- ============================================================================
-- Verificação rápida (deve listar apenas privilégios SELECT em marts.*)
-- ============================================================================
SELECT grantee, table_schema, table_name, privilege_type
FROM information_schema.role_table_grants
WHERE grantee = 'ufclabs_web_reader'
ORDER BY table_schema, table_name;
