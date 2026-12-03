---
name: ufclabs-python-coding
description: >-
  Padroniza a construção de código Python no UfcLabs usando uv, src-layout,
  Pydantic v2, tipagem estrita, logging estruturado, ruff e pytest. Use esta
  skill ao criar, refatorar ou revisar qualquer módulo, script, CLI ou teste
  Python no repositório.
---

# UfcLabs — Padrões de Código Python

Esta skill define as convenções de engenharia para todo código Python em `src/ufclabs/` e `tests/`.

## 1. Ambiente e Dependências (`uv`)

- **Gerenciador único:** usar **`uv`** (`pyproject.toml` + `uv.lock`). Nunca usar `pip install` global nem criar `requirements.txt` manuais.
- **Versão alvo:** Python `>=3.11`.
- **Comandos padrão:**
  - Adicionar dependência de produção: `uv add <pacote>`
  - Adicionar dependência de desenvolvimento: `uv add --dev <pacote>`
  - Sincronizar ambiente: `uv sync`
  - Executar comandos no ambiente: `uv run <comando>`
- **Separação de dependências em `pyproject.toml`:**
  - `dependencies`: `httpx`, `beautifulsoup4`, `lxml`, `pydantic`, `pydantic-settings`, `psycopg[binary]`, `rapidfuzz`, `typer` (ou `argparse`), `structlog` (ou `logging` configurado).
  - `[dependency-groups] dev`: `pytest`, `pytest-cov`, `respx`, `ruff`, `mypy`, `dbt-postgres`.

## 2. Idioma e Convenções de Nomenclatura

- **Código em inglês:** nomes de módulos, classes, funções, variáveis, campos Pydantic e tabelas SQL devem ser escritos em **inglês** (`snake_case` para funções/variáveis/módulos, `PascalCase` para classes, `UPPER_SNAKE_CASE` para constantes).
- **Domínio PT-BR isolado:** strings voltadas ao produto final (rótulos de categorias, arquétipos de estilo, mensagens de insights) ficam centralizadas em módulos/seeds de mapeamento, nunca espalhadas como literais soltos no scraper.
- **Docstrings e comentários:** concisos, explicando o *porquê* (regras de negócio, peculiaridades do HTML do UFCStats) — podem ser em PT-BR ou inglês, mantendo consistência dentro do mesmo arquivo.

## 3. Contratos, Tipagem e Configuração

1. **Tipagem estrita obrigatória:**
   - Todas as funções públicas devem declarar tipos de entrada e retorno (`from __future__ import annotations`).
   - Evitar `Any` e dicionários soltos (`dict[str, Any]`) cruzando fronteiras entre scraper e loader; sempre usar modelos **Pydantic v2** (`BaseModel`) ou `@dataclass(frozen=True)`.
2. **Validação na borda (Pydantic v2):**
   - Todo registro extraído por scraper deve passar por um modelo em `src/ufclabs/models/` antes de chegar ao banco.
   - Campos brutos (`*_raw`) preservam a string original limpa (`strip()`), sem falhar por valores ausentes como `"--"` ou `""` (normalizar para `None`).
3. **Configuração centralizada:**
   - Toda configuração (ex.: `DATABASE_URL`, delays de scraping, `USER_AGENT`, `LOG_LEVEL`) deve ser carregada via `src/ufclabs/config.py` usando `pydantic-settings`.
   - Nunca fazer `os.getenv(...)` espalhado pelos módulos nem hardcodar credenciais.

## 4. Erros, Logging e Idempotência

- **Logging estruturado:** nunca usar `print()` em código de produção (exceto saída explícita de CLI). Registrar eventos com contexto (`event_id`, `fight_id`, `source`, `url`, `duration_ms`).
- **Exceções de domínio:** criar exceções específicas (ex.: `ScraperParseError`, `SourceUnavailableError`) em vez de capturar `Exception` genérica silenciosamente.
- **Idempotência obrigatória:** qualquer comando de ingestão (`uv run ufclabs ingest ...`) deve poder ser reexecutado N vezes sem duplicar registros nem corromper estado.

## 5. Qualidade: Lint, Formatação e Testes

- **Linter e Formatter (`ruff`):**
  - Configurar `ruff` no `pyproject.toml` com `line-length = 100`, regras `E`, `F`, `I`, `UP`, `B`, `SIM`, `RUF`.
- **Testes (`pytest`):**
  - Espelhar a estrutura de `src/ufclabs/` em `tests/unit/` e `tests/integration/`.
  - Todo parser HTML deve ter teste unitário usando fixture estática em `tests/fixtures/` cobrindo casos normais e casos de borda (ex.: luta `No Contest`, `Draw`, envergadura `"--"`, evento `upcoming` sem resultado).

## 6. Validação Obrigatória Antes de Concluir Alterações

Executar os comandos abaixo e garantir 0 erros:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```
