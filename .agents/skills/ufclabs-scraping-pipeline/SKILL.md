---
name: ufclabs-scraping-pipeline
description: >-
  Guia a construção, manutenção e depuração dos scrapers e coletores multi-fonte
  do UfcLabs (UFCStats, UFC.com rankings, Wikidata e MMADecisions), incluindo
  extração de IDs mestres, rate-limiting, parsing resiliente, conciliação de
  entidades com rapidfuzz/overrides.csv e carga UPSERT idempotente em raw. Use
  esta skill ao implementar ou alterar qualquer scraper, cliente HTTP, parser
  HTML ou rotina de conciliação de lutadores.
---

# UfcLabs — Engenharia de Scraping & Ingestão Multi-Fonte

Esta skill define o padrão para coletar dados de múltiplas fontes externas com **custo R$ 0**, resiliência a mudanças de HTML e idempotência garantida.

## 1. Fontes Permitidas e Papéis

| Fonte | Módulo | Papel no UfcLabs | Chave Natural |
| :--- | :--- | :--- | :--- |
| **ESPN MMA JSON API** | `scrapers/espn/` | **Fonte Mestra da Fase 1 (Custo R$ 0)** — eventos `completed` (1993+) e `upcoming`, lutadores + nacionalidade, lutas, 42 métricas técnicas e notas de juízes | IDs numéricos da ESPN (`event_id`, `fighter_id`, `fight_id`) |
| **API licenciada (Futuro — pós-monetização)** | `scrapers/<provider>/` | Substituição comercial da camada `raw` (ex.: API-Sports / SportsDataIO) sem alterar `marts` nem frontend | ID nativo do provedor mapeado em `staging.fighter_external_ids` |
| **UFC.com/rankings** | `scrapers/ufc_rankings/` | Snapshot semanal de rankings por divisão + slug | `(snapshot_date, division_raw, rank_position)` |
| **Wikidata / Wikipedia API** | `scrapers/wikidata/` | Enriquecimento biográfico complementar (cidade natal e QID) | `wikidata_qid` (ex.: `Q12345`) |

> **Regra de bloqueio:** **Nunca** implementar bypass de desafios anti-bot, Cloudflare ou *proof-of-work* (como `ufcstats.com`, Tapology ou Sherdog). Priorizar sempre APIs JSON abertas/documentadas ou licenciadas.

## 2. Boas Práticas de Rede (Scraping Educado e Estável)

Todo cliente HTTP deve reutilizar `src/ufclabs/utils/http.py` (construído sobre `httpx`):
- **Timeout explícito:** ex.: `connect=10s`, `read=20s`.
- **Retries com backoff exponencial + jitter:** retentar apenas em `429`, `500`, `502`, `503`, `504` e erros transitórios de transporte (máx. 3 tentativas).
- **Rate-limiting educado:** pausa configurável entre requisições (padrão `0.5s` a `1.0s`) e baixa concorrência (evitar bombardear o UFCStats).
- **User-Agent identificável e limpo** configurado via `config.py`.
- **Modo incremental obrigatório:**
  - `upcoming`: sempre re-raspar integralmente (cards mudam diariamente por lesões/cancelamentos).
  - `completed`: comparar `event_id` já existentes em `raw.ufcstats_events` e raspar apenas eventos novos (ou forçar backfill completo com flag `--full-refresh`).
  - `wikidata`: consultar apenas lutadores de `staging.fighters` que ainda não possuem mapeamento em `staging.fighter_external_ids`.

## 3. Padrão de Parsing HTML Resiliente

1. **Extração de IDs pela URL:**
   - Sempre extrair `event_id`, `fight_id` e `fighter_id` pelo último segmento não vazio da URL do UFCStats (`url.rstrip("/").split("/")[-1]`), validando formato hexadecimal esperado.
2. **Sanitização mínima na camada `raw`:**
   - Colapsar espaços extras/quebras de linha (`" ".join(text.split())`).
   - Converter marcadores vazios (`""`, `"--"`, `"---"`) para `None`.
   - **Não** converter para `cm`/`kg` nem traduzir para PT-BR no scraper — isso é responsabilidade do **dbt (`staging`)**.
3. **Falha explícita em quebra de layout:**
   - Se uma tabela crítica esperada no HTML não existir (ex.: página de detalhes do evento sem `tbody`), lançar `ScraperParseError` com a URL e o seletor ausente para o GitHub Actions falhar visivelmente em vez de gravar dados vazios silenciosamente.

## 4. Conciliação de Entidades Multi-Fonte

Para ligar registros de `ufc_rankings`, `wikidata` e `mmadecisions` ao `fighter_id` mestre do UFCStats (`src/ufclabs/reconciliation/`):

1. **Prioridade 1 — Override manual (`data/overrides.csv`):**
   - Sempre verificar primeiro o arquivo versionado `data/overrides.csv` (colunas: `fighter_id,source_name,external_id,notes`).
   - Casos homônimos (ex.: dois lutadores com mesmo nome) ou apelidos divergentes devem ser resolvidos aqui com `is_manual_override = TRUE`.
2. **Prioridade 2 — Match exato normalizado:**
   - Normalizar nome: lowercase, remover acentos (`unicodedata.normalize("NFKD", ...)`), remover pontuação e espaços duplicados.
   - Quando disponível (ex.: Wikidata), cruzar também com `birth_date` (tolerância exata ou ±1 dia por fuso).
3. **Prioridade 3 — Fuzzy matching (`rapidfuzz`):**
   - Usar `rapidfuzz.fuzz.token_sort_ratio`.
   - **Limiar de aceite automático:** `>= 92.0` (ou `>= 88.0` se `birth_date` coincidir).
   - Registros entre `80.0` e `91.9` **não** entram automaticamente: logar como *revisão pendente* para possível inclusão em `data/overrides.csv`.

## 5. Carga Idempotente no Banco (`raw`)

- Usar `INSERT INTO raw.<tabela> (...) VALUES (...) ON CONFLICT (<pk>) DO UPDATE SET ..., scraped_at = NOW()` em transações por lote/evento.
- Para `upcoming`: sincronizar lutas removidas/canceladas de um evento futuro marcando ou substituindo apenas as lutas daquele `event_id` ainda `upcoming` (nunca apagar eventos `completed`).

## 6. Validação Obrigatória

1. Salvar pelo menos 1 HTML real de exemplo em `tests/fixtures/` para cada página raspada (lista de eventos, detalhe de evento, detalhe de luta com stats por round, ficha de lutador).
2. Rodar testes unitários de parsing (offline) e um dry-run limitado (ex.: 1 evento) antes de rodar backfill completo:

```bash
uv run pytest tests/unit/
uv run ufclabs ingest ufcstats --mode upcoming --dry-run
```
