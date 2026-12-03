---
name: ufclabs-git-workflow
description: >-
  Padroniza mensagens de commit (Conventional Commits em PT-BR), convenção de
  branches, versionamento semântico (tags vX.Y.Z), changelog e checklist
  pré-commit no UfcLabs. Use esta skill sempre que for criar commits, abrir
  branches, gerar tags de release ou organizar o histórico Git do projeto.
---

# UfcLabs — Padrão de Git, Commits & Tags

Esta skill define a padronização de histórico Git, commits, branches e tags de versão do **UfcLabs**.

## 1. Padrão de Commits (Conventional Commits em PT-BR)

Formato obrigatório:

```text
<tipo>(<escopo>): <descrição curta no imperativo em PT-BR>

[corpo opcional explicando o porquê da mudança]

[rodapé opcional: BREAKING CHANGE: ... / Refs: #123]
```

### Tipos permitidos

| Tipo | Quando usar | Impacto SemVer |
| :--- | :--- | :--- |
| `feat` | Nova funcionalidade, novo scraper, novo mart analítico ou página | `MINOR` |
| `fix` | Correção de bug em parser, cálculo SQL/dbt ou pipeline | `PATCH` |
| `docs` | Documentação (`README`, `AGENTS.md`, `docs/`, ADRs) | — |
| `refactor` | Reestruturação interna sem alterar comportamento externo | — |
| `test` | Adição ou ajuste de testes (`pytest`, fixtures, testes dbt) | — |
| `chore` | Dependências (`uv.lock`), skills (`.agents/`), configs auxiliares | — |
| `ci` | Workflows do GitHub Actions (`.github/workflows/`) | — |
| `perf` | Melhoria de performance (queries, índices, scraping) | `PATCH` |
| `style` | Formatação pura (`ruff format`), sem alteração lógica | — |

### Escopos canônicos do UfcLabs

Usar escopos curtos e consistentes (em inglês/kebab-case):
- `scraper` (ou `ufcstats`, `rankings`, `wikidata`, `mmadecisions`)
- `db` (conexão, migrations `sql/`, loaders `raw`)
- `dbt` (ou `staging`, `marts`, `macros`)
- `reconciliation` (`rapidfuzz`, `data/overrides.csv`)
- `cli` (comandos CLI do pacote `ufclabs`)
- `ci` (GitHub Actions)
- `skills` (`.agents/skills/`)
- `web` (frontend Next.js futuro)
- `docs` (arquitetura, modelagem, ADRs)

### Regras de escrita da mensagem

- Primeira linha com no máximo **72 caracteres**, sem ponto final e usando **verbo no imperativo** em PT-BR (`adicionar`, `corrigir`, `criar`, `atualizar`, `remover`).
- Commits atômicos: 1 responsabilidade clara por commit (não misturar novo scraper com refatoração de CI).
- Exemplos válidos:
  - `chore(skills): adicionar skills base de arquitetura, código, dbt e git`
  - `feat(ufcstats): implementar scraper incremental de eventos concluídos`
  - `fix(dbt): tratar divisão por zero no cálculo de defesa de quedas`
  - `feat(marts)!: alterar escala do radar de estilo para 0 a 100`

## 2. Padrão de Branches

- `main`: branch principal sempre estável e deployável.
- Branches de trabalho curtas com prefixo:
  - `feat/<escopo>-<resumo-curto>` (ex.: `feat/ufcstats-events-scraper`)
  - `fix/<escopo>-<resumo-curto>` (ex.: `fix/dbt-height-conversion`)
  - `chore/<resumo-curto>` (ex.: `chore/setup-uv-postgres`)
  - `docs/<resumo-curto>` (ex.: `docs/adr-dbt-core`)

## 3. Versionamento Semântico e Tags (`vX.Y.Z`)

Usar **Semantic Versioning (SemVer)** com tags anotadas (`git tag -a`):

- **`v0.x.y` (Fase de construção / pré-lançamento público):**
  - `v0.1.0`: Fundação do projeto (estrutura Python/`uv`, Postgres local, schema `raw` + scraper UFCStats).
  - `v0.2.0`: Camadas `staging` e `marts` em dbt Core validadas (Radar de Estilo + Raio-X do Próximo Card).
  - `v0.3.0`: Enriquecimento multi-fonte (`ufc_rankings` + `wikidata` + conciliação) e automação GitHub Actions.
  - `v0.4.0`: MVP Web (Next.js) com Pilar 1 e Pilar 2.
- **`v1.0.0`:** Lançamento público do produto UfcLabs em produção.
- **Sufixos de pré-release** quando necessário: `v0.2.0-rc.1`.

### Comando padrão para criar tag

```bash
git tag -a v0.1.0 -m "Release v0.1.0: fundação do pipeline e scraper UFCStats"
```

> Nunca criar tags leves (`git tag v0.1.0` sem `-a`) e nunca mover/sobrescrever uma tag já publicada no remoto.

## 4. Checklist Pré-Commit (Obrigatório)

Antes de executar `git commit`:
1. Conferir `git status` e `git diff --staged` — garantir que `.env`, bancos locais ou arquivos temporários não estejam incluídos.
2. Rodar validações aplicáveis:
   - Python alterado: `uv run ruff check . && uv run pytest`
   - dbt alterado: `uv run dbt parse --project-dir dbt`
3. Confirmar que a mensagem segue `<tipo>(<escopo>): <descrição em PT-BR>`.
