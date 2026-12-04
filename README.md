# UfcLabs

Pipeline de Engenharia de Dados e camada analítica sobre o UFC voltada para a comunidade em português (**PT-BR**), com medidas no sistema métrico (`cm`, `kg`), automação **custo R$ 0** via GitHub Actions e arquitetura **Medallion** (`raw` → `staging` → `marts`) em PostgreSQL + dbt Core.

---

## Sumário

- [Arquitetura](#arquitetura)
- [Stack Tecnológica](#stack-tecnológica)
- [Estrutura do Repositório](#estrutura-do-repositório)
- [Camadas de Dados](#camadas-de-dados)
- [Executando Localmente](#executando-localmente)
- [Referência da CLI](#referência-da-cli)
- [Qualidade e Testes](#qualidade-e-testes)
- [Automação (GitHub Actions)](#automação-github-actions)
- [Status e Roadmap](#status-e-roadmap)
- [Licença](#licença)

---

## Arquitetura

```text
[ ESPN MMA JSON API (1993–presente + upcoming) ]
                     │
                     ▼
[ Ingestão Python 3.11+ (uv, httpx, Pydantic v2, psycopg v3) ]
  ├── Modo `upcoming`  → cards futuros (sincroniza lutas canceladas)
  └── Modo `completed` → carga incremental por temporada (UPSERT idempotente)
                     │
                     ▼
[ PostgreSQL 16 — Arquitetura Medallion ]
  ├── raw      → espelho fiel da API (raw.espn_*)
  ├── staging  → views limpas, métricas em cm/kg e traduções PT-BR (dbt Core)
  └── marts    → tabelas analíticas indexadas para consulta rápida (dbt Core)
                     │
                     ▼
[ Orquestração Custo R$ 0 — GitHub Actions ]
  ├── CI (push/PR): ruff, mypy, pytest + integração PostgreSQL + dbt build
  ├── Cron diário (06h BRT): atualiza próximo card + Raio-X
  └── Cron semanal (domingo 09h BRT): ingere pós-evento + dbt build completo
```

> **Desacoplamento de fonte:** a fonte externa fica isolada no schema `raw`, permitindo migrar futuramente para uma API esportiva licenciada alterando apenas o coletor e os modelos `staging`, sem quebrar `marts`.

---

## Stack Tecnológica

| Camada | Tecnologias |
| :--- | :--- |
| **Linguagem & Ambiente** | Python 3.11+, `uv` (`pyproject.toml` + `uv.lock`), `src-layout` |
| **Ingestão & CLI** | `httpx`, `Pydantic v2`, `pydantic-settings`, `psycopg` v3, `typer`, `structlog` |
| **Banco de Dados** | PostgreSQL 16 (local via Docker Compose na porta `5433`; Supabase/Neon em produção) |
| **Transformação & Qualidade** | dbt Core (`dbt-postgres`), `dbt_utils`, 94 testes de dados (schema + invariantes singulares) |
| **Qualidade de Código** | `ruff` (lint + format), `mypy --strict`, `pytest`, `respx` (testes offline com fixtures) |
| **CI/CD & Orquestração** | GitHub Actions (`ci.yml`, cron diário `upcoming` e cron semanal pós-evento) |

---

## Estrutura do Repositório

```text
UfcLabs/
├── AGENTS.md                        # Contexto global do projeto
├── LICENSE                          # Licença MIT
├── pyproject.toml                   # Metadados, dependências e config (uv, ruff, mypy, pytest)
├── uv.lock                          # Lockfile determinístico do uv
├── docker-compose.yml               # PostgreSQL 16 local (porta 5433)
├── .env.example                     # Modelo de variáveis de ambiente
├── .agents/skills/                  # Workspace skills de padronização do projeto
├── .github/workflows/               # Workflows de CI e pipelines agendados
├── data/
│   └── overrides.csv                # Mapeamento manual de conciliação de IDs externos
├── docs/
│   └── modelagem-banco.md           # Documentação detalhada da modelagem Medallion
├── sql/
│   ├── 001_initial_schema.sql       # Bootstrap inicial de schemas e tabelas base
│   └── 002_espn_raw_schema.sql      # DDL da camada raw da ESPN MMA API
├── src/ufclabs/
│   ├── cli.py                       # CLI principal (`ufclabs`)
│   ├── config.py                    # Configurações centralizadas (`pydantic-settings`)
│   ├── exceptions.py                # Exceções de domínio
│   ├── db/                          # Conexão psycopg, bootstrap SQL e loader UPSERT
│   ├── models/                      # Contratos Pydantic v2 da camada raw
│   ├── scrapers/espn/               # Parsers JSON puros e cliente incremental da ESPN
│   └── utils/                       # Logging estruturado e cliente HTTP com retry/throttle
├── dbt/
│   ├── dbt_project.yml              # Configuração do projeto dbt Core
│   ├── profiles.yml.example         # Perfis `dev` (Docker) e `prod` (SSL/nuvem)
│   ├── macros/                      # Macros de schema e conversões (cm, kg, tempo, taxas)
│   ├── seeds/                       # Tabela canônica de tradução de categorias PT-BR
│   ├── models/
│   │   ├── sources/                 # Declarações e testes das fontes `raw`
│   │   ├── staging/                 # Views limpas e traduzidas (`stg_espn__*`)
│   │   ├── intermediate/            # Cálculos por atleta, defesa e janela recente (`int_*`)
│   │   └── marts/                   # Tabelas finais dos Pilares 1 e 2
│   └── tests/                       # Testes singulares de invariantes de negócio
└── tests/
    ├── fixtures/espn/               # Payloads JSON reais congelados para testes offline
    ├── unit/                        # Testes unitários (sem rede e sem banco)
    └── integration/                 # Testes de integração contra PostgreSQL local
```

---

## Camadas de Dados

Detalhes completos da modelagem estão em [docs/modelagem-banco.md](docs/modelagem-banco.md).

### 1. `raw` (Ingestão Python via UPSERT)
- `raw.espn_events` — eventos `completed` (1993+) e `upcoming`
- `raw.espn_fighters` — ficha física, academia, cartel e nacionalidade (`citizenship`, `country_code`)
- `raw.espn_fights` — resultados, ordem do card, método, round, tempo e árbitro
- `raw.espn_fight_stats` — métricas de striking (alvo × posição), quedas, slams, finalizações, avanços e tempo de controle
- `raw.espn_judge_scorecards` — notas finais dos juízes em lutas por decisão

### 2. `staging` & `intermediate` (dbt Core)
- Conversão automática de medidas imperiais para **`cm`** e **`kg`**, parsing de relógio e duração total da luta em segundos.
- Tradução canônica para PT-BR de categorias de peso (via seed `weight_class_translations`), bases (`Destro`, `Canhoto`, `Ambidestro`) e métodos (`KO/TKO`, `Finalização`, `Decisão Unânime`, `Decisão Dividida`, `Decisão Majoritária`, `Outros`).
- Desdobramento por atleta + oponente (`int_fighter_bouts`) para cálculo de defesa de golpes, defesa de quedas, sequência atual e janela das **últimas 3 lutas**.

### 3. `marts` (Pronto para consumo analítico / aplicação)
- `marts.fighter_profiles` — perfil completo por lutador, métricas de carreira + últimas 3 lutas, **Radar de Estilo (0–100)** em 5 eixos e arquétipo automático em PT-BR (`Striker de Volume`, `Nocauteador`, `Wrestler de Controle`, `Finalizador`, `Equilibrado`).
- `marts.weightclass_benchmarks` — médias físicas, idade média de vencedores vs. perdedores, taxas de KO/Finalização/Decisão e vantagem de envergadura por categoria.
- `marts.brazilian_fighters_summary` — recorte consolidado de lutadores brasileiros e presença no próximo card.
- `marts.upcoming_card_matchups` — Raio-X das lutas confirmadas com diferenciais físicos (`A - B`), confronto de bases, **Choque de Estilos**, índices de vantagem tática e `insights_json` em PT-BR.

---

## Executando Localmente

### Pré-requisitos
- Python `>= 3.11`
- [`uv`](https://docs.astral.sh/uv/)
- Docker e Docker Compose

### Passo a passo

1. **Clonar e preparar arquivos locais de configuração:**
   ```bash
   cp .env.example .env
   cp dbt/profiles.yml.example dbt/profiles.yml
   ```

2. **Instalar dependências Python e dbt:**
   ```bash
   uv sync
   uv run dbt deps --project-dir dbt --profiles-dir dbt
   ```

3. **Subir o PostgreSQL 16 local (porta `5433`):**
   ```bash
   docker compose up -d --wait
   ```

4. **Validar conexão e aplicar o bootstrap SQL (idempotente):**
   ```bash
   uv run ufclabs db check
   uv run ufclabs db init
   ```

5. **Executar uma ingestão inicial da ESPN MMA API:**
   ```bash
   # Próximos eventos confirmados (upcoming)
   uv run ufclabs ingest espn --mode upcoming

   # Amostra de eventos concluídos de uma temporada
   uv run ufclabs ingest espn --mode completed --season 2026 --limit 5
   ```

6. **Construir as camadas `staging` e `marts` e rodar os testes dbt:**
   ```bash
   uv run dbt build --project-dir dbt --profiles-dir dbt
   ```

---

## Referência da CLI

| Comando | Descrição |
| :--- | :--- |
| `uv run ufclabs version` | Exibe a versão instalada do pacote. |
| `uv run ufclabs db check` | Valida a conectividade com o PostgreSQL configurado. |
| `uv run ufclabs db init [--sql-dir DIR]` | Aplica de forma idempotente os arquivos `.sql` em `sql/`. |
| `uv run ufclabs ingest espn --mode upcoming [--limit N] [--dry-run]` | Coleta e sincroniza os próximos cards confirmados. |
| `uv run ufclabs ingest espn --mode completed [--season AAAA] [--limit N] [--full-refresh] [--dry-run]` | Ingere incrementalmente eventos concluídos da(s) temporada(s) informada(s). |

---

## Qualidade e Testes

```bash
# Lint e formatação
uv run ruff check .
uv run ruff format --check .

# Tipagem estrita
uv run mypy

# Testes unitários offline (sem banco e sem chamadas HTTP reais)
uv run pytest -m "not integration"

# Testes de integração (requer PostgreSQL Docker ativo)
uv run pytest -m integration

# Validação de sintaxe e qualidade de dados dbt
uv run dbt parse --project-dir dbt --profiles-dir dbt
uv run dbt test --project-dir dbt --profiles-dir dbt
```

---

## Automação (GitHub Actions)

Todos os workflows ficam em `.github/workflows/` e foram desenhados para rodar no *free tier* do GitHub Actions:

| Workflow | Arquivo | Agendamento | Função |
| :--- | :--- | :--- | :--- |
| **CI** | [.github/workflows/ci.yml](.github/workflows/ci.yml) | `push` / `pull_request` em `main` | Lint, tipagem, testes unitários/integração (Postgres 16) e `dbt build`. |
| **Pipeline Diário** | [.github/workflows/pipeline-daily-upcoming.yml](.github/workflows/pipeline-daily-upcoming.yml) | Todo dia às `06:00 BRT` + manual | Atualiza eventos `upcoming` e reconstrói `+upcoming_card_matchups`. |
| **Pipeline Semanal** | [.github/workflows/pipeline-weekly-post-event.yml](.github/workflows/pipeline-weekly-post-event.yml) | Domingo às `09:00 BRT` + manual | Ingestão incremental pós-evento + `upcoming` + `dbt build` completo. |

### Configuração de Secret no GitHub
Para ativar os pipelines diário e semanal contra um PostgreSQL na nuvem (ex.: Supabase ou Neon):
1. Acesse **Settings → Secrets and variables → Actions** no repositório.
2. Crie o secret **`DATABASE_URL`** com a connection string PostgreSQL (ex.: `postgresql://user:pass@host:5432/dbname?sslmode=require`).
3. Para testar sem gravar no banco, dispare qualquer pipeline manualmente via *Run workflow* com `dry_run: true`.

---

## Status e Roadmap

- **Fase 1 — Pipeline de Dados, Análises dbt e Automação Custo R$ 0:** concluída e validada localmente.
  - Setup `uv`, Docker PostgreSQL 16, CLI `ufclabs`, cliente HTTP educado e coletor incremental da ESPN MMA API.
  - Camadas dbt `staging`, `intermediate` e `marts` com 94 testes de dados e 59 testes Python (`unit` + `integration`).
  - Workflows de CI e pipelines agendados no GitHub Actions.
- **Próximos passos:**
  - Provisionar PostgreSQL gratuito na nuvem (Supabase/Neon) e ativar o secret `DATABASE_URL`.
  - Executar backfill histórico progressivo por temporada (`1993–2026`).
  - **Fase 2:** camada web/API consumindo `marts.*`.

---

## Licença

Distribuído sob a licença **MIT**. Veja [LICENSE](LICENSE) para mais informações.
