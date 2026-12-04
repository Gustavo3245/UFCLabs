# UfcLabs — Contexto do Projeto

Este arquivo fornece o contexto completo do projeto **UfcLabs** para sessões do Antigravity / Antigravity CLI (`agy`).

## 1. Visão Geral & Objetivo
- **Nome:** UfcLabs
- **Propósito:** Produto web de dados e análises avançadas sobre o UFC voltado para a **comunidade em português (PT-BR)** — funcionando também como case completo de portfólio em Engenharia de Dados, Analytics e Produto Web.
- **Diferencial:** Conteúdo e métricas em português (unidades métricas: `cm`, `kg`), visualizações interativas modernas e análises pouco exploradas (choque de estilos, radar de perfil de lutador, evolução física/idade por categoria, recorte de lutadores brasileiros e tendências de juízes).

## 2. Os Dois Pilares do Produto
1. **Pilar 1 — Informações Gerais (Hub do UFC):**
   - Perfis completos de lutadores (medidas, cartel, evolução histórica e Radar de Estilo).
   - Histórico de eventos e cards, rankings oficiais e benchmarks por categoria de peso (curvas de idade, vantagem de envergadura, taxa de nocautes/finalizações).
   - Comparador interativo 1v1 e painel dedicado a lutadores brasileiros.
2. **Pilar 2 — Próximo Card (Raio-X Pré-Evento):**
   - Página dedicada às lutas confirmadas do próximo evento do UFC.
   - Análise automática de **Choque de Estilos** (ataque do Lutador A vs. defesa do Lutador B), comparação de momento recente (últimas 3 lutas vs. carreira) e diferenciais físicos/táticos.

## 3. Restrição de Custos (Regra de Ouro)
- **Automação com custo R$ 0:** Não usar ferramentas pagas de automação, proxies ou scrapers comerciais (sem Zapier, Make, Apify, Airflow gerenciado, etc.).
- **Orquestração:** GitHub Actions com agendamentos `cron` (job diário para `upcoming` + job semanal pós-evento para histórico e rankings).
- **Únicos gastos justificáveis (apenas se o projeto escalar):** Banco de dados PostgreSQL (começando no free tier do Supabase ou Neon) e hospedagem web/domínio (Vercel/Cloudflare Pages free tier + domínio `.com.br`).

## 4. Fontes de Dados & Estratégia de União
- **ESPN MMA JSON API (Fonte Mestre — Fase 1 / Custo R$ 0):** Endpoints JSON abertos (`site.api.espn.com` + `sports.core.api.espn.com`), sem chave de API e sem bloqueios anti-bot. Cobre histórico de **1993 até o presente**, eventos futuros (`upcoming`), perfil físico, nacionalidade (`citizenship`), 42 métricas técnicas por luta (striking por alvo/posição, quedas, avanços de posição, tempo de controle) e pontuações dos juízes (`linescores`). O ID da ESPN é o **ID Mestre** da Fase 1 (`raw.espn_*`).
- **Migração futura (ao monetizar o produto):** Arquitetura Medallion (`raw → staging → marts`) mantém a fonte isolada na camada `raw`, permitindo migrar para uma API esportiva licenciada (ex.: API-Sports / SportsDataIO) sem alterar `marts` nem o frontend.
- **Fontes auxiliares (opcionais):** Wikidata / Wikipedia API (enriquecimento biográfico complementar) e UFC.com rankings.
- **Evitar:** Fontes protegidas por desafios anti-bot / Cloudflare / proof-of-work (como `ufcstats.com`, Tapology e Sherdog).
- **Conciliação de entidades:** Tabela `staging.fighter_external_ids` + `rapidfuzz` + arquivo versionado `data/overrides.csv` para mapear fontes auxiliares ao ID mestre.

## 5. Stack Tecnológica & Padrões Definidos
- **Ambiente Python:** `uv` (`pyproject.toml` + `uv.lock`), Python 3.11+, `src-layout` (`src/ufclabs/`), `ruff` (lint/format) e `pytest`.
- **Ingestão:** Python 3.11+ (`httpx`, `BeautifulSoup4`/`lxml`, `pydantic` v2, `psycopg`, `rapidfuzz`).
- **Banco de Dados:** PostgreSQL (local via Docker para validação da Fase 1; Supabase/Neon em produção) com arquitetura Medallion em schemas (`raw`, `staging`, `marts`).
- **Transformação:** **dbt Core** (`dbt-postgres`) desde o início para gerenciar `staging` e `marts` com testes automatizados.
- **Idioma padrão:** Código, SQL e identificadores de schema em **inglês**; commits (Conventional Commits), documentação e textos de produto em **PT-BR**.
- **Frontend (Fase futura):** Next.js (React + Tailwind + ECharts/Recharts) com foco em SEO e cache (ISR).

## 6. Workspace Skills (`.agents/skills/`)
Antes de executar tarefas nessas frentes, ativar e seguir a skill correspondente:
- `ufclabs-architecture` — Design arquitetural, árvore canônica de pastas, ADRs e regra de custo R$ 0.
- `ufclabs-python-coding` — Padrões Python (`uv`, Pydantic v2, tipagem, logging, `ruff`, `pytest`).
- `ufclabs-data-modeling` — Modelagem PostgreSQL, dbt Core (`raw → staging → marts`), conversões métricas e traduções PT-BR.
- `ufclabs-scraping-pipeline` — Engenharia de scrapers multi-fonte, rate-limiting, `UPSERT` idempotente e conciliação (`rapidfuzz` + `overrides.csv`).
- `ufclabs-git-workflow` — Conventional Commits em PT-BR (granulares/atômicos), branches, tags SemVer (`X.Y.Z`) e checklist pré-commit.
- `ufclabs-ci-automation` — Workflows GitHub Actions custo R$ 0 (CI, job diário `upcoming`, job semanal pós-evento).

## 7. Estado Atual & Roadmap
- **Fase Atual:** **Fase 1 Concluída — Pipeline de Dados, Análises dbt e Automação Custo R$ 0 validados** (pronto para backfill completo e início da Fase 2 / Frontend Web).
- **Concluído:**
  - Definição da arquitetura, fontes de custo zero e pilares do produto.
  - Modelagem do banco de dados (`docs/modelagem-banco.md`, `sql/001_initial_schema.sql` e `sql/002_espn_raw_schema.sql`).
  - Definição das 6 workspace skills do projeto em `.agents/skills/`.
  - Setup completo: `uv`, `src-layout`, Docker PostgreSQL 16 (porta `5433`), CLI `ufclabs db/ingest`, cliente HTTP educado e coletor incremental **ESPN MMA JSON API** (`upcoming` + `completed`, lutadores, 42 métricas técnicas e papeletas de juízes) com carga `UPSERT` idempotente em `raw.espn_*`.
  - Camada analítica completa em **dbt Core** (`macros` → `staging` → `intermediate` → `marts`: `fighter_profiles` + Radar de Estilo, `weightclass_benchmarks`, `brazilian_fighters_summary` e `upcoming_card_matchups` com Choque de Estilos e `insights_json` em PT-BR) validada com 94 testes de qualidade de dados.
  - Automação custo R$ 0 em `.github/workflows/` (`ci.yml`, `pipeline-daily-upcoming.yml` e `pipeline-weekly-post-event.yml`).
- **Próximos Passos:**
  1. Configurar o banco PostgreSQL gratuito na nuvem (Supabase ou Neon) e cadastrar o secret `DATABASE_URL` no GitHub para ativar os crons diário e semanal.
  2. Executar backfill histórico progressivo por temporada (`ufclabs ingest espn --mode completed --season ...`).
  3. Iniciar a **Fase 2 — Produto Web (`web/`)** em Next.js + Tailwind + gráficos interativos consumindo `marts.*`.
