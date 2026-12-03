---
name: ufclabs-data-modeling
description: >-
  Define padrões de modelagem PostgreSQL e transformações dbt Core (raw ->
  staging -> marts), conversões métricas (cm/kg), traduções PT-BR, nomenclatura
  SQL e testes de qualidade de dados no UfcLabs. Use esta skill ao criar ou
  alterar tabelas SQL, migrations, modelos dbt, macros, seeds ou métricas
  analíticas (Radar de Estilo, Benchmarks e Raio-X do Próximo Card).
---

# UfcLabs — Modelagem de Dados & dbt Core

Esta skill padroniza a evolução do schema PostgreSQL (`sql/`) e de todos os modelos **dbt Core** (`dbt/`), garantindo consistência entre a camada bruta e os dois pilares do produto.

## 1. Arquitetura Medallion & Responsabilidades

| Camada (Schema) | Ferramenta | Materialização padrão | Responsabilidade |
| :--- | :--- | :--- | :--- |
| `raw` | SQL DDL + Python (`psycopg`) | `TABLE` (`UPSERT`) | Espelho fiel das fontes externas + `scraped_at`. Nunca aplicar regras de negócio aqui. |
| `staging` | dbt Core (`models/staging/`) | `VIEW` (ou `TABLE` para `fight_round_stats`) | Limpeza, parse de strings (`"24 of 48"`, `"1:35"`), conversão métrica (`cm`/`kg`), tradução PT-BR e junção de IDs externos. |
| `intermediate` | dbt Core (`models/intermediate/`) | `EPHEMERAL` ou `VIEW` | Cálculos reutilizáveis: taxas por 15 min, janela das últimas 3 lutas, percentis para o Radar de Estilo. |
| `marts` | dbt Core (`models/marts/`) | `TABLE` (com índices pós-hook) | Tabelas finais prontas para o produto: Pilar 1 (`fighter_profiles`, `weightclass_benchmarks`, `brazilian_fighters_summary`) e Pilar 2 (`upcoming_card_matchups`). |

## 2. Convenções de Nomenclatura (SQL & dbt)

- **Identificadores em inglês (`snake_case`):** nomes de tabelas, colunas, macros e CTEs sempre em inglês.
- **Prefixos de modelos dbt:**
  - Fontes (`raw`): declaradas em `dbt/models/sources/src_<fonte>.yml` (ex.: `src_ufcstats.yml`).
  - Staging: `stg_<fonte>__<entidade>.sql` (ex.: `stg_ufcstats__events.sql`, `stg_ufcstats__round_stats.sql`).
  - Intermediate: `int_<dominio>__<proposito>.sql` (ex.: `int_fighters__career_and_recent_metrics.sql`).
  - Marts: `mart_<entidade>.sql` ou alias exato de [001_initial_schema.sql](../../../sql/001_initial_schema.sql) (`fighter_profiles`, `weightclass_benchmarks`, `brazilian_fighters_summary`, `upcoming_card_matchups`).
- **Sufixos de colunas padronizados:**
  - Valores brutos em `raw`: `*_raw`
  - Medidas métricas: `*_cm`, `*_kg`
  - Durações: `*_sec`, `*_min`
  - Percentuais (escala `0.00` a `100.00`): `*_pct`
  - Rótulos traduzidos para PT-BR: `*_pt` (ex.: `weight_class_pt`, `stance_pt`)
  - Flags booleanas: `is_*` ou `has_*`
  - Timestamps: `*_at` (`TIMESTAMPTZ`) e datas `*_date` (`DATE`)

## 3. Regras de Conversão Métrica e Domínio PT-BR

1. **Macros de conversão em `dbt/macros/`:**
   - **Altura (`feet_inches_to_cm`):** `"5' 11\""` → `round((5 * 12 + 11) * 2.54, 1)` (`NUMERIC(5,1)`).
   - **Envergadura (`inches_to_cm`):** `"74\""` → `round(74 * 2.54, 1)` (`NUMERIC(5,1)`).
   - **Peso (`lbs_to_kg`):** `"155 lbs."` → `round(155 * 0.45359237, 1)` (`NUMERIC(5,1)`).
   - **Tempo (`mm_ss_to_sec`):** `"4:12"` → `252`; `"--"` ou `NULL` → `NULL`.
   - **Razões (`split_x_of_y`):** `"24 of 48"` → `landed = 24`, `attempted = 48`.
2. **Traduções canônicas PT-BR:**
   - Usar a tabela de referência em [ptbr-translations.md](./references/ptbr-translations.md) (e manter um seed `dbt/seeds/weight_class_translations.csv` para categorias).
   - Nunca inventar grafias novas para categorias de peso ou arquétipos de estilo fora dessa tabela.

## 4. Regras dos Marts Analíticos

- **Evitar divisão por zero:** usar `NULLIF(denominator, 0)` em todas as taxas (`sig_str_per_min`, `td_avg_15m`, `*_pct`).
- **Amostra mínima para percentis do Radar de Estilo:** documentar explicitamente o corte mínimo de lutas ou tempo no octógono (ex.: `>= 3` lutas no UFC) para ranquear percentis `0–100`; lutadores abaixo do corte recebem scores calculados com fallback documentado ou `NULL` + flag `has_sufficient_sample`.
- **Momento recente (`last3_*`):** sempre ordenado por `event_date DESC, fight_id DESC` considerando apenas lutas com `status = 'completed'` e excluindo `is_no_contest = TRUE` nas taxas de vitória.
- **Raio-X do Próximo Card (`upcoming_card_matchups`):** diferenciais físicos calculados sempre como `fighter_a - fighter_b` e `insights_json` gerado de forma determinística em PT-BR.

## 5. Migrations SQL e Testes de Qualidade (dbt)

- **Migrations em `sql/`:** arquivos numerados sequencialmente (`001_initial_schema.sql`, `002_...sql`), sempre idempotentes (`CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`).
- **Testes obrigatórios em todo modelo dbt (`schema.yml`):**
  - `unique` e `not_null` em toda chave primária (ou chave composta via `dbt_utils.unique_combination_of_columns`).
  - `relationships` para integridade referencial (`fights.event_id → events.event_id`, `fights.fighter_a_id → fighters.fighter_id`).
  - `accepted_values` em campos de domínio (`status IN ('completed', 'upcoming')`, `method_group`, `stance_pt`).
  - Testes singulares em `dbt/tests/` verificando invariantes de negócio (ex.: `sig_str_landed <= sig_str_attempted`, `height_cm BETWEEN 140 AND 230`, sem lutas duplicadas no próximo card).

## 6. Validação Obrigatória

Sempre executar após alterar modelos ou migrations:

```bash
uv run dbt parse --project-dir dbt
uv run dbt build --project-dir dbt
```
