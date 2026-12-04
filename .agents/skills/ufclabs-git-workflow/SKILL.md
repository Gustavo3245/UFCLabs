---
name: ufclabs-git-workflow
description: >-
  Padroniza mensagens de commit (Conventional Commits em PT-BR), granularidade
  de commits atômicos, convenção de branches, versionamento semântico (tags
  anotadas X.Y.Z sem prefixo v), changelog e checklist pré-commit no UfcLabs.
  Use esta skill sempre que for criar commits, abrir branches, gerar tags de
  release ou organizar o histórico Git do projeto.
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
- `espn` / `scraper` (ou `rankings`, `wikidata`)
- `db` (conexão, migrations `sql/`, loaders `raw`)
- `dbt` (ou `staging`, `marts`, `macros`)
- `reconciliation` (`rapidfuzz`, `data/overrides.csv`)
- `cli` (comandos CLI do pacote `ufclabs`)
- `config` / `utils` / `python` / `git`
- `ci` (GitHub Actions)
- `skills` (`.agents/skills/`)
- `web` (frontend Next.js futuro)
- `docs` (arquitetura, modelagem, README, LICENSE, ADRs)

### Regras de escrita e granularidade

- Primeira linha com no máximo **72 caracteres**, sem ponto final e usando **verbo no imperativo** em PT-BR (`adicionar`, `corrigir`, `criar`, `atualizar`, `remover`).
- **Commits granulares e atômicos (obrigatório):** commitar cada unidade importante isoladamente (uma função, método, parser, contrato, modelo dbt, workflow ou ajuste de infra), **nunca** acumular um módulo inteiro ou um prompt completo em um único commit gigante.
- Exemplos válidos:
  - `chore(skills): adicionar skills base de arquitetura, código, dbt e git`
  - `feat(espn): implementar parsers JSON para eventos, lutas, atletas e stats`
  - `fix(dbt): tratar divisão por zero no cálculo de defesa de quedas`
  - `feat(marts)!: alterar escala do radar de estilo para 0 a 100`

## 2. Padrão de Branches

- `main`: branch principal estável e deployável.
- `development`: branch de integração contínua das entregas antes de subir para `main`.
- Branches de trabalho curtas com prefixo:
  - `feat/<escopo>-<resumo-curto>` (ex.: `feat/espn-events-collector`)
  - `fix/<escopo>-<resumo-curto>` (ex.: `fix/dbt-height-conversion`)
  - `chore/<resumo-curto>` (ex.: `chore/setup-uv-postgres`)
  - `docs/<resumo-curto>` (ex.: `docs/readme-tecnico`)

## 3. Versionamento Semântico e Tags (`X.Y.Z`)

Usar **Semantic Versioning (SemVer)** no formato **`X.Y.Z`** (sem prefixo `v`), sempre com **tags anotadas** (`git tag -a`) aplicadas sobre marcos objetivos do histórico de commits:

- **Quando incrementar `PATCH` (`0.x.Y`, começando em `0.0.1`):**
  - Alterações menores ou blocos objetivos incrementais (setup de ambiente, ajustes de porta/Docker, documentação, licença, testes adicionais, correções pontuais ou novas utilidades isoladas).
- **Quando incrementar `MINOR` (`0.X.0`):**
  - Grandes marcos funcionais ou entregas completas de uma camada/capacidade do projeto:
    - `0.1.0`: Pipeline completo de ingestão incremental da ESPN MMA API para `raw.espn_*`.
    - `0.2.0`: Camada analítica completa em dbt Core (`staging`, `intermediate`, `marts` Pilares 1 e 2 + testes).
    - `0.3.0`: Automação custo R$ 0 com GitHub Actions (`ci.yml`, cron diário e semanal).
    - `0.4.0`: MVP Web (`web/` em Next.js) com Pilar 1 e Pilar 2.
- **Quando incrementar `MAJOR` (`1.0.0`):**
  - Lançamento público do produto UfcLabs em produção (ou mudanças incompatíveis após `1.0.0`).
- **Sufixos de pré-release** quando necessário: `0.4.0-rc.1`.

### Comando padrão para criar e publicar tags

```bash
# Criar tag anotada no HEAD (ou informando o hash do commit do marco)
git tag -a 0.3.2 -m "0.3.2: descrição objetiva do marco"

# Publicar tags no remoto (apenas quando solicitado pelo usuário)
git push origin --tags
```

> Nunca criar tags leves (`git tag 0.3.2` sem `-a`) e nunca mover/sobrescrever uma tag já publicada no remoto.

## 4. Checklist Pré-Commit (Obrigatório)

Antes de executar `git commit`:
1. Conferir `git status` e `git diff --staged` — garantir que `.env`, bancos locais ou arquivos temporários não estejam incluídos.
2. Rodar validações aplicáveis:
   - Python alterado: `uv run ruff check . && uv run pytest`
   - dbt alterado: `uv run dbt parse --project-dir dbt`
3. Confirmar que a mensagem segue `<tipo>(<escopo>): <descrição em PT-BR>`.
