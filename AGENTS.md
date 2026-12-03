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
- **UFCStats.com (Fonte Mestre):** HTML estático. Fornece eventos passados, próximos eventos (`upcoming`), lutadores e estatísticas round a round. O hash da URL do UFCStats é o **ID Mestre** (`fighter_id`, `event_id`, `fight_id`).
- **UFC.com/rankings:** HTML simples. Fornece ranking oficial semanal por categoria e fotos/apelidos.
- **Wikidata / Wikipedia API:** API pública oficial (JSON/SPARQL). Fornece nacionalidade e cidade natal para o recorte Brasil sem bloqueios anti-bot.
- **MMADecisions.com (Fase 2):** HTML estático. Fornece papeletas oficiais de juízes round a round.
- **Evitar inicialmente:** Tapology e Sherdog (bloqueios Cloudflare que dificultam automação gratuita).
- **Conciliação de entidades:** Tabela `staging.fighter_external_ids` + `rapidfuzz` + arquivo versionado `data/overrides.csv` para casos ambíguos.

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
- `ufclabs-git-workflow` — Conventional Commits em PT-BR, branches, tags SemVer (`vX.Y.Z`) e checklist pré-commit.
- `ufclabs-ci-automation` — Workflows GitHub Actions custo R$ 0 (CI, job diário `upcoming`, job semanal pós-evento).

## 7. Estado Atual & Roadmap
- **Fase Atual:** **Fase 1 — Validação do Pipeline de Dados e Análises** (antes de construir o frontend web).
- **Concluído:**
  - Definição da arquitetura, fontes de custo zero e pilares do produto.
  - Modelagem inicial do banco de dados (`docs/modelagem-banco.md` e `sql/001_initial_schema.sql`).
  - Definição das 6 workspace skills do projeto em `.agents/skills/`.
- **Próximos Passos:**
  1. Estruturar o ambiente Python (`pyproject.toml` com `uv`), `docker-compose.yml` (PostgreSQL local) e esqueleto do projeto `dbt/`.
  2. Construir o scraper incremental do **UFCStats** (eventos passados, próximos cards, lutadores e estatísticas por round) com validação via Pydantic e fixtures de teste.
  3. Criar os modelos dbt `raw` → `staging` → `marts` e validar as primeiras análises diferenciadas (Radar de Estilo + Raio-X do Próximo Card).
