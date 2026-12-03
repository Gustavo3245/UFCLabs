---
name: ufclabs-ci-automation
description: >-
  Define os padrões de automação custo R$ 0 com GitHub Actions para o UfcLabs:
  CI de qualidade (ruff, pytest, dbt parse), job diário do próximo card
  (upcoming), job semanal pós-evento (histórico, rankings, wikidata e dbt
  build), gestão de secrets e proteção contra execuções concorrentes. Use esta
  skill ao criar ou editar workflows em .github/workflows/.
---

# UfcLabs — Automação Custo R$ 0 (GitHub Actions)

Esta skill padroniza todos os workflows em `.github/workflows/`, mantendo o pipeline 100% automatizado dentro do **free tier do GitHub Actions** (sem servidores 24/7 nem orquestradores pagos).

## 1. Catálogo de Workflows Canônicos

| Arquivo | Gatilho | Objetivo |
| :--- | :--- | :--- |
| `.github/workflows/ci.yml` | `push` e `pull_request` em `main` | Lint (`ruff`), testes unitários (`pytest`) e `dbt parse`. Sem chamadas HTTP reais a sites externos. |
| `.github/workflows/pipeline-daily-upcoming.yml` | `schedule` diário (`0 9 * * *` UTC = 06h BRT) + `workflow_dispatch` | Raspar eventos `upcoming` do UFCStats, atualizar `raw` e rodar `dbt build --select +upcoming_card_matchups`. |
| `.github/workflows/pipeline-weekly-post-event.yml` | `schedule` semanal (`0 12 * * 0` UTC = domingo 09h BRT) + `workflow_dispatch` | Raspar novos eventos `completed` (stats round a round), coletar rankings (`UFC.com`), enriquecer estreantes (`Wikidata`) e rodar `dbt build` completo. |

## 2. Regras Obrigatórias para Todos os Workflows

1. **Disparo manual (`workflow_dispatch`) sempre habilitado** nos pipelines de dados, com inputs opcionais seguros (ex.: `full_refresh: false`, `dry_run: false`) para depuração e reprocessamento sob demanda.
2. **Controle de concorrência (`concurrency`):**
   - Todo workflow de pipeline deve declarar `concurrency` compartilhado (ex.: `group: ufclabs-data-pipeline`, `cancel-in-progress: false`) para evitar que o job diário e o semanal escrevam simultaneamente no PostgreSQL.
3. **Timeouts explícitos (`timeout-minutes`):**
   - `ci.yml`: `timeout-minutes: 10`
   - `pipeline-daily-upcoming.yml`: `timeout-minutes: 15`
   - `pipeline-weekly-post-event.yml`: `timeout-minutes: 30`
   - Evita que um travamento de rede consuma minutos gratuitos do GitHub Actions.
4. **Setup padronizado com `uv` + cache:**
   - Usar `astral-sh/setup-uv` com `enable-cache: true` e `uv sync --frozen` para execuções rápidas e determinísticas.
5. **Segurança e Secrets:**
   - Permissões mínimas (`permissions: contents: read`).
   - Credenciais apenas via GitHub Secrets (`DATABASE_URL`), nunca em logs ou variáveis hardcoded.
   - Nunca imprimir `DATABASE_URL` ou connection strings em stdout/stderr.
6. **Observabilidade Custo R$ 0:**
   - Escrever um resumo legível no `$GITHUB_STEP_SUMMARY` ao final de cada pipeline (eventos novos ingeridos, lutas `upcoming` atualizadas, modelos dbt executados e possíveis lutadores pendentes de revisão na conciliação).
   - Manter notificações nativas de falha do GitHub Actions ativas (sem serviços pagos de alerta).

## 3. Boas Práticas de Consumo do Free Tier

- Em repositórios públicos, minutos padrão em runners `ubuntu-latest` são gratuitos; em repositórios privados, manter execuções enxutas via **ingestão incremental** (nunca fazer full backfill no `cron`).
- Rodar `dbt build --select +upcoming_card_matchups` no job diário em vez de reconstruir todo o histórico desnecessariamente.

## 4. Validação Obrigatória de Workflows

Antes de commitar alterações em `.github/workflows/`:
1. Validar sintaxe YAML (ex.: `uv run python -c "import yaml, pathlib; [yaml.safe_load(p.read_text()) for p in pathlib.Path('.github/workflows').glob('*.yml')]"`).
2. Confirmar que `permissions`, `timeout-minutes`, `concurrency` e `workflow_dispatch` estão presentes nos pipelines de dados.
3. Garantir que o comando CLI chamado no workflow existe exatamente em `src/ufclabs/cli.py`.
