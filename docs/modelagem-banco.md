# Modelagem do Banco de Dados — UfcLabs

A modelagem segue uma arquitetura **Medallion simplificada** dentro de um único banco **PostgreSQL**, dividida em três schemas:

1. **`raw` (Camada Bruta):** Armazena exatamente o que foi raspado das fontes externas, com metadados de coleta (`scraped_at`, `source_url`). Permite reprocessar toda a base sem precisar raspar os sites novamente.
2. **`staging` (Camada Limpa e Integrada):** Padroniza datas, converte medidas imperiais para o sistema métrico (`cm`, `kg`), traduz categorias/métodos para PT-BR e une fontes diferentes usando a chave mestra do UFCStats.
3. **`marts` (Camada Analítica / Produto):** Tabelas prontas e pré-calculadas que alimentam diretamente os dois pilares do site (**Pilar 1: Hub Geral do UFC** e **Pilar 2: Próximo Card**), garantindo carregamento rápido e baixo custo de banco.

---

## Diagrama de Relacionamento (Camada `staging`)

```mermaid
erDiagram
    EVENTS ||--o{ FIGHTS : "contem"
    FIGHTERS ||--o{ FIGHTS : "luta_como_a"
    FIGHTERS ||--o{ FIGHTS : "luta_como_b"
    FIGHTS ||--o{ FIGHT_ROUND_STATS : "possui_stats"
    FIGHTERS ||--o{ FIGHT_ROUND_STATS : "registra"
    FIGHTERS ||--o{ FIGHTER_EXTERNAL_IDS : "mapeia"
    FIGHTERS ||--o{ RANKINGS_SNAPSHOT : "rankeado"

    EVENTS {
        text event_id PK
        text name
        date event_date
        text city
        text country
        text status "completed | upcoming"
    }

    FIGHTERS {
        text fighter_id PK
        text full_name
        text nickname
        numeric height_cm
        numeric weight_kg
        numeric reach_cm
        text stance
        date birth_date
        text nationality
    }

    FIGHTS {
        text fight_id PK
        text event_id FK
        text fighter_a_id FK
        text fighter_b_id FK
        text winner_id FK
        text weight_class_pt
        boolean is_title_bout
        text method_group
        int finish_round
        int finish_time_sec
        text referee
    }

    FIGHT_ROUND_STATS {
        text fight_id FK
        text fighter_id FK
        int round_number
        int knockdowns
        int sig_str_landed
        int sig_str_attempted
        int td_landed
        int td_attempted
        int sub_attempts
        int ctrl_time_sec
    }
```

---

## Detalhamento das Camadas

### 1. Schema `raw` (Ingestão Multi-Fonte)
Cada fonte externa escreve em sua própria tabela bruta, usando `UPSERT` (`ON CONFLICT DO UPDATE`) para manter o pipeline **idempotente** (pode rodar várias vezes sem duplicar dados).

| Tabela | Fonte | O que armazena |
| :--- | :--- | :--- |
| `raw.espn_events` | **ESPN MMA JSON API** *(Principal — Fase 1)* | Eventos passados (`completed`, desde 1993) e futuros (`upcoming`) com data, arena, cidade, estado e país. |
| `raw.espn_fighters` | **ESPN MMA JSON API** *(Principal — Fase 1)* | Ficha física numérica/bruta (`height_inches`, `weight_lbs`, `reach_inches`), base, academia, cartel e nacionalidade (`citizenship`, `country_code`). |
| `raw.espn_fights` | **ESPN MMA JSON API** *(Principal — Fase 1)* | Lutas finalizadas e confrontos confirmados do próximo card (`bout_order`, `card_segment`, método, round, relógio e árbitro). |
| `raw.espn_fight_stats` | **ESPN MMA JSON API** *(Principal — Fase 1)* | 42 métricas técnicas por lutador/luta (knockdowns, golpes significativos por alvo × posição, quedas, slams, finalizações, avanços de posição e tempo de controle). |
| `raw.espn_judge_scorecards` | **ESPN MMA JSON API** *(Principal — Fase 1)* | Pontuação final dos 3 juízes por lutador em lutas encerradas por decisão. |
| `raw.ufc_rankings` | UFC.com *(Opcional)* | Snapshot semanal dos rankings oficiais por divisão. |
| `raw.wikidata_fighters` | Wikidata API *(Opcional)* | Enriquecimento biográfico complementar (cidade natal e QID). |

> **Nota sobre desacoplamento:** As tabelas `raw.ufcstats_*` do DDL inicial foram mantidas em `sql/001_initial_schema.sql` por compatibilidade histórica, mas a fonte ativa da Fase 1 é a ESPN MMA JSON API (`sql/002_espn_raw_schema.sql`), permitindo migração futura para API esportiva licenciada trocando apenas a camada `raw`.

---

### 2. Schema `staging` (Limpeza, Tradução e Conciliação)
Aqui os dados brutos são transformados em um modelo relacional limpo e padronizado em português.

- **`staging.events`:** Datas em formato ISO (`DATE`), separação de cidade/estado/país e flag `status` (`completed` ou `upcoming`).
- **`staging.fighters`:**
  - Conversão de medidas: `height_cm`, `weight_kg`, `reach_cm`;
  - Tradução de base (`stance`): *Destro* (Orthodox), *Canhoto* (Southpaw), *Ambidestro* (Switch);
  - Enriquecimento automático via `fighter_external_ids` com `nationality`, `country_code` (ex.: `BR`) e `photo_url`.
- **`staging.fighter_external_ids`:** Tabela-ponte que liga o `fighter_id` (chave mestra do UFCStats) aos IDs externos (`ufc_com_slug`, `wikidata_qid`, `mmadecisions_id`), guardando também o `match_confidence` (score do `rapidfuzz`) e `is_manual_override`.
- **`staging.fights`:** Lutas normalizadas com categoria traduzida (`weight_class_pt`, ex.: *Peso-Leve*, *Peso-Meio-Pesado*), método agrupado (`KO/TKO`, `Finalização`, `Decisão Unânime`, `Decisão Dividida`, `Outros`) e tempo total de luta em segundos (`total_fight_time_sec`).
- **`staging.fight_round_stats`:** Estatísticas por lutador e por round já convertidas para inteiros (ex.: `"24 of 48"` vira `sig_str_landed = 24`, `sig_str_attempted = 48`; `"1:35"` vira `ctrl_time_sec = 95`).

---

### 3. Schema `marts` (Pronto para o Produto)

#### Pilar 1 — Hub Geral do UFC
1. **`marts.fighter_profiles`**
   - Uma linha por lutador com métricas agregadas de carreira **e** das **últimas 3 lutas** (para medir momento atual):
   - Taxas por 15 minutos (`sig_str_per_min`, `sig_str_absorbed_per_min`, `td_avg_15m`, `sub_avg_15m`, `ctrl_pct`);
   - Eficiências (`sig_str_accuracy`, `sig_str_defense`, `td_accuracy`, `td_defense`);
   - **Classificação de Estilo (`style_archetype`):** calculada via regras/percentis (ex.: *Striker de Volume*, *Nocauteador*, *Wrestler de Controle*, *Finalizador*, *Equilibrado*) + notas de 0 a 100 para o **Radar de Estilo** (`score_striking_volume`, `score_power`, `score_wrestling`, `score_grappling`, `score_defense`).
2. **`marts.weightclass_benchmarks`**
   - Médias históricas e recentes por categoria de peso: altura média, envergadura média, idade média de vencedores vs. perdedores, % de nocautes, % de finalizações, % de decisões e duração média das lutas.
   - Alimenta as análises diferenciadas de **evolução física e idade por categoria**.
3. **`marts.brazilian_fighters_summary`**
   - Visão consolidada dos lutadores brasileiros ativos e históricos, taxa de vitórias por categoria e participação no próximo card.

#### Pilar 2 — Raio-X do Próximo Card
4. **`marts.upcoming_card_matchups`**
   - Uma linha por luta confirmada dos próximos eventos (`status = 'upcoming'`).
   - Junta os dados de `fighter_profiles` dos dois atletas e pré-calcula:
     - **Diferenciais físicos:** `height_diff_cm`, `reach_diff_cm`, `age_diff_years`, `stance_matchup` (ex.: *Destro vs. Canhoto*);
     - **Choque de Estilos:** `style_matchup_label` (ex.: *Wrestler vs. Striker*) e índices de vantagem tática (ex.: `td_edge_a` = volume de quedas do Lutador A cruzado com a vulnerabilidade de defesa de quedas do Lutador B);
     - **Alertas / Insights Automáticos (`insights_json`):** array JSON com destaques prontos para exibir em PT-BR no card da luta (ex.: *"Lutador A vem de 3 nocautes seguidos no 1º round"*, *"Vantagem de +12 cm de envergadura"*).

---

## Script SQL
O DDL completo pronto para rodar no PostgreSQL está em [`sql/001_initial_schema.sql`](../sql/001_initial_schema.sql).
