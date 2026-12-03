---
name: ufclabs-architecture
description: >-
  Define e valida o design arquitetural, a organização de pastas, a separação
  entre camadas de dados e produto, e a regra de custo zero do projeto UfcLabs.
  Use esta skill ao criar novos módulos ou diretórios, propor componentes de
  arquitetura, planejar novas features ou registrar decisões técnicas (ADRs).
---

# UfcLabs — Arquitetura & Organização de Pastas

Esta skill governa a estrutura do repositório, as fronteiras entre camadas e as restrições arquiteturais do **UfcLabs**.

## 1. Princípios Arquiteturais Inegociáveis

1. **Custo R$ 0 em Automação (Regra de Ouro):**
   - Nunca introduzir ferramentas pagas de orquestração, proxies comerciais, navegadores gerenciados ou SaaS pagos de ETL (ex.: Zapier, Make, Apify, Airflow gerenciado).
   - Toda automação recorrente roda via **GitHub Actions** (`cron` + `workflow_dispatch`).
   - Os únicos custos toleráveis no futuro (apenas se escalar) são PostgreSQL gerenciado (começando no free tier do Supabase/Neon) e hospedagem web/domínio (Vercel/Cloudflare Pages + `.com.br`).
2. **Arquitetura Medallion em Banco Único (PostgreSQL):**
   - `raw`: espelho fiel das fontes externas, gravado exclusivamente pelo pipeline Python via `UPSERT` idempotente.
   - `staging`: limpeza, conversão métrica (`cm`, `kg`), tradução PT-BR e conciliação de IDs, mantido via **dbt Core**.
   - `marts`: tabelas analíticas pré-calculadas para leitura rápida pelos dois pilares do produto, mantidas via **dbt Core**.
3. **Separação Clara dos Dois Pilares de Produto:**
   - **Pilar 1 (Hub Geral do UFC):** perfis, Radar de Estilo, eventos, benchmarks por categoria, comparador 1v1 e recorte Brasil.
   - **Pilar 2 (Raio-X do Próximo Card):** matchups do próximo evento (`upcoming`), choque de estilos, momento recente e insights em PT-BR.
4. **Foco em Produto + Portfólio:**
   - Código, schemas e identificadores técnicos em **inglês**; documentação, commits e saídas voltadas ao usuário em **PT-BR**.

## 2. Organização Canônica de Pastas

Ao criar novos arquivos ou pacotes, respeitar exatamente esta topologia:

```text
UfcLabs/
├── AGENTS.md                       # Contexto global do projeto para agentes
├── pyproject.toml                  # Metadados, dependências e config (uv, ruff, pytest)
├── uv.lock                         # Lockfile determinístico do uv
├── docker-compose.yml              # PostgreSQL local para validação (Fase 1)
├── .env.example                    # Variáveis de ambiente esperadas (nunca commitar .env)
├── .agents/
│   └── skills/                     # Skills do projeto versionadas no repositório
├── .github/
│   └── workflows/                  # Pipelines CI e agendamentos cron (daily/weekly)
├── data/
│   └── overrides.csv               # Conciliação manual de IDs externos ambíguos
├── docs/
│   ├── modelagem-banco.md          # Documentação do modelo de dados
│   └── adr/                        # Architecture Decision Records (0001-titulo.md)
├── sql/
│   └── 001_initial_schema.sql      # Bootstrap DDL de schemas e tabelas raw
├── src/
│   └── ufclabs/                    # Pacote Python principal (src-layout)
│       ├── __init__.py
│       ├── config.py               # Settings via pydantic-settings
│       ├── cli.py                  # Ponto de entrada CLI (ex.: ingestão diária/semanal)
│       ├── db/                     # Conexão, sessão e loaders UPSERT para `raw`
│       ├── scrapers/               # Um submódulo por fonte externa
│       │   ├── ufcstats/           # Fonte mestra (events, fighters, fights, stats)
│       │   ├── ufc_rankings/       # Rankings oficiais UFC.com
│       │   ├── wikidata/           # Nacionalidade e cidade natal via API/SPARQL
│       │   └── mmadecisions/       # Fase 2: papeletas de juízes
│       ├── models/                 # Schemas Pydantic v2 (contratos de entrada/raw)
│       ├── reconciliation/         # Matching de entidades (rapidfuzz + overrides.csv)
│       └── utils/                  # Logging estruturado, HTTP client com retry/throttle
├── dbt/                            # Projeto dbt Core (`staging` e `marts`)
│   ├── dbt_project.yml
│   ├── profiles.yml.example
│   ├── seeds/                      # Tabelas auxiliares versionadas (ex.: traduções)
│   ├── models/
│   │   ├── sources/                # Declaração das tabelas `raw.*` (sources.yml)
│   │   ├── staging/                # Modelos `stg_*` (limpeza, métrico, PT-BR)
│   │   ├── intermediate/           # Modelos `int_*` (cálculos intermediários/rolling)
│   │   └── marts/                  # Modelos `mart_*` / tabelas finais por pilar
│   ├── macros/                     # Macros SQL reutilizáveis (ex.: conversão cm/kg)
│   └── tests/                      # Testes singulares de qualidade de dados
├── tests/                          # Testes automatizados Python (espelha `src/ufclabs`)
│   ├── unit/                       # Parsing com fixtures HTML salvas localmente
│   ├── integration/                # Testes contra Postgres local
│   └── fixtures/                   # HTMLs/JSONs congelados das fontes
└── web/                            # Fase futura: Frontend Next.js (App Router + Tailwind)
```

## 3. Regras de Fronteira entre Módulos

- **`src/ufclabs/scrapers/`** só extrai e valida dados com Pydantic — **nunca** escreve diretamente no banco nem faz cálculos de `marts`.
- **`src/ufclabs/db/`** só persiste modelos validados na camada `raw` (e tabela de conciliação quando aplicável) via `UPSERT` idempotente.
- **`dbt/`** é o único responsável por construir e atualizar `staging` e `marts`. Evitar duplicar regras de negócio analíticas em Python.
- **`web/`** (fase futura) só consulta a camada `marts` (e `staging` para lookups simples), nunca `raw`.
- **Fixtures obrigatórias:** testes unitários em `tests/unit/` nunca fazem chamadas HTTP reais; usar snapshots em `tests/fixtures/`.

## 4. Registro de Decisões Arquiteturais (ADRs)

Sempre que uma decisão alterar stack, fontes de dados, modelo de persistência ou estratégia de hospedagem:
1. Criar `docs/adr/NNNN-titulo-em-kebab-case.md` seguindo [adr-template.md](./references/adr-template.md).
2. Atualizar [AGENTS.md](../../../AGENTS.md) se a decisão impactar o contexto global do projeto.

## 5. Checklist de Validação Arquitetural

Antes de aprovar ou implementar uma mudança estrutural, verificar:
- [ ] A mudança preserva custo **R$ 0** em automação?
- [ ] Cada arquivo está no diretório canônico da árvore acima?
- [ ] A separação `Python (ingestão → raw)` vs. `dbt (raw → staging → marts)` foi respeitada?
- [ ] Se introduz nova dependência ou fonte externa, existe justificativa de custo/manutenção e ADR registrado?
