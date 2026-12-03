-- ============================================================================
-- UfcLabs — Schema Inicial PostgreSQL (Arquitetura Medallion: raw, staging, marts)
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;

-- ============================================================================
-- 1. CAMADA RAW (Espelho fiel das fontes externas)
-- ============================================================================

CREATE TABLE IF NOT EXISTS raw.ufcstats_events (
    event_id        TEXT PRIMARY KEY,
    event_url       TEXT NOT NULL,
    name            TEXT NOT NULL,
    date_raw        TEXT,
    location_raw    TEXT,
    status          TEXT NOT NULL CHECK (status IN ('completed', 'upcoming')),
    scraped_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.ufcstats_fighters (
    fighter_id      TEXT PRIMARY KEY,
    fighter_url     TEXT NOT NULL,
    first_name      TEXT,
    last_name       TEXT,
    nickname        TEXT,
    height_raw      TEXT,
    weight_raw      TEXT,
    reach_raw       TEXT,
    stance_raw      TEXT,
    dob_raw         TEXT,
    record_raw      TEXT,
    scraped_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.ufcstats_fights (
    fight_id        TEXT PRIMARY KEY,
    fight_url       TEXT NOT NULL,
    event_id        TEXT NOT NULL,
    bout_order      INT,
    fighter_a_id    TEXT NOT NULL,
    fighter_b_id    TEXT NOT NULL,
    winner_id       TEXT,
    outcome_raw     TEXT,
    weight_class_raw TEXT,
    method_raw      TEXT,
    round_raw       TEXT,
    time_raw        TEXT,
    time_format_raw TEXT,
    referee_raw     TEXT,
    details_raw     TEXT,
    is_title_bout   BOOLEAN DEFAULT FALSE,
    bonus_raw       TEXT,
    status          TEXT NOT NULL CHECK (status IN ('completed', 'upcoming')),
    scraped_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.ufcstats_round_stats (
    fight_id                TEXT NOT NULL,
    fighter_id              TEXT NOT NULL,
    round_number            INT NOT NULL,
    kd_raw                  TEXT,
    sig_str_raw             TEXT,
    sig_str_pct_raw         TEXT,
    total_str_raw           TEXT,
    td_raw                  TEXT,
    td_pct_raw              TEXT,
    sub_att_raw             TEXT,
    rev_raw                 TEXT,
    ctrl_raw                TEXT,
    head_str_raw            TEXT,
    body_str_raw            TEXT,
    leg_str_raw             TEXT,
    distance_str_raw        TEXT,
    clinch_str_raw          TEXT,
    ground_str_raw          TEXT,
    scraped_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (fight_id, fighter_id, round_number)
);

CREATE TABLE IF NOT EXISTS raw.ufc_rankings (
    snapshot_date   DATE NOT NULL,
    division_raw    TEXT NOT NULL,
    rank_position   INT NOT NULL, -- 0 = Campeao, 1..15 = Ranking
    fighter_name    TEXT NOT NULL,
    fighter_slug    TEXT,
    scraped_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (snapshot_date, division_raw, rank_position)
);

CREATE TABLE IF NOT EXISTS raw.wikidata_fighters (
    wikidata_qid    TEXT PRIMARY KEY,
    full_name       TEXT NOT NULL,
    birth_date_raw  TEXT,
    nationality     TEXT,
    country_code    TEXT,
    birth_place     TEXT,
    image_url       TEXT,
    scraped_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- 2. CAMADA STAGING (Dados limpos, metricos, traduzidos e conciliados)
-- ============================================================================

CREATE TABLE IF NOT EXISTS staging.events (
    event_id        TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    event_date      DATE,
    city            TEXT,
    state           TEXT,
    country         TEXT,
    status          TEXT NOT NULL CHECK (status IN ('completed', 'upcoming')),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS staging.fighters (
    fighter_id      TEXT PRIMARY KEY,
    full_name       TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    nickname        TEXT,
    height_cm       NUMERIC(5,1),
    weight_kg       NUMERIC(5,1),
    reach_cm        NUMERIC(5,1),
    stance_pt       TEXT, -- Destro, Canhoto, Ambidestro
    birth_date      DATE,
    nationality     TEXT,
    country_code    TEXT, -- Ex: BR, US
    photo_url       TEXT,
    wins            INT DEFAULT 0,
    losses          INT DEFAULT 0,
    draws           INT DEFAULT 0,
    no_contests     INT DEFAULT 0,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS staging.fighter_external_ids (
    fighter_id          TEXT NOT NULL REFERENCES staging.fighters(fighter_id),
    source_name         TEXT NOT NULL, -- 'ufc_com', 'wikidata', 'mmadecisions'
    external_id         TEXT NOT NULL,
    match_confidence    NUMERIC(5,2),
    is_manual_override  BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (fighter_id, source_name)
);

CREATE TABLE IF NOT EXISTS staging.fights (
    fight_id            TEXT PRIMARY KEY,
    event_id            TEXT NOT NULL REFERENCES staging.events(event_id),
    bout_order          INT,
    fighter_a_id        TEXT NOT NULL REFERENCES staging.fighters(fighter_id),
    fighter_b_id        TEXT NOT NULL REFERENCES staging.fighters(fighter_id),
    winner_id           TEXT REFERENCES staging.fighters(fighter_id),
    is_draw             BOOLEAN DEFAULT FALSE,
    is_no_contest       BOOLEAN DEFAULT FALSE,
    weight_class_en     TEXT,
    weight_class_pt     TEXT,
    is_title_bout       BOOLEAN DEFAULT FALSE,
    scheduled_rounds    INT,
    method_group        TEXT, -- KO/TKO, Finalizacao, Decisao Unanime, Decisao Dividida, Outros
    method_detail       TEXT,
    finish_round        INT,
    finish_time_sec     INT,
    total_fight_time_sec INT,
    referee             TEXT,
    status              TEXT NOT NULL CHECK (status IN ('completed', 'upcoming')),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS staging.fight_round_stats (
    fight_id            TEXT NOT NULL REFERENCES staging.fights(fight_id),
    fighter_id          TEXT NOT NULL REFERENCES staging.fighters(fighter_id),
    round_number        INT NOT NULL,
    knockdowns          INT DEFAULT 0,
    sig_str_landed      INT DEFAULT 0,
    sig_str_attempted   INT DEFAULT 0,
    total_str_landed    INT DEFAULT 0,
    total_str_attempted INT DEFAULT 0,
    td_landed           INT DEFAULT 0,
    td_attempted        INT DEFAULT 0,
    sub_attempts        INT DEFAULT 0,
    reversals           INT DEFAULT 0,
    ctrl_time_sec       INT DEFAULT 0,
    head_str_landed     INT DEFAULT 0,
    head_str_attempted  INT DEFAULT 0,
    body_str_landed     INT DEFAULT 0,
    body_str_attempted  INT DEFAULT 0,
    leg_str_landed      INT DEFAULT 0,
    leg_str_attempted   INT DEFAULT 0,
    dist_str_landed     INT DEFAULT 0,
    dist_str_attempted  INT DEFAULT 0,
    clinch_str_landed   INT DEFAULT 0,
    clinch_str_attempted INT DEFAULT 0,
    ground_str_landed   INT DEFAULT 0,
    ground_str_attempted INT DEFAULT 0,
    PRIMARY KEY (fight_id, fighter_id, round_number)
);

-- ============================================================================
-- 3. CAMADA MARTS (Pronta para consultas rapidas do Produto)
-- ============================================================================

-- Pilar 1: Perfil analitico de lutadores + Radar de Estilo + Momento Recente
CREATE TABLE IF NOT EXISTS marts.fighter_profiles (
    fighter_id              TEXT PRIMARY KEY REFERENCES staging.fighters(fighter_id),
    full_name               TEXT NOT NULL,
    nickname                TEXT,
    country_code            TEXT,
    primary_weight_class_pt TEXT,
    current_rank            INT, -- 0 = Campeao, 1..15, NULL = fora do ranking
    ufc_fights              INT DEFAULT 0,
    ufc_wins                INT DEFAULT 0,
    ufc_losses              INT DEFAULT 0,
    finish_rate_pct         NUMERIC(5,2),
    ko_win_pct              NUMERIC(5,2),
    sub_win_pct             NUMERIC(5,2),
    dec_win_pct             NUMERIC(5,2),
    -- Metricas de carreira
    sig_str_per_min         NUMERIC(5,2),
    sig_str_absorbed_min    NUMERIC(5,2),
    sig_str_accuracy_pct    NUMERIC(5,2),
    sig_str_defense_pct     NUMERIC(5,2),
    td_avg_15m              NUMERIC(5,2),
    td_accuracy_pct         NUMERIC(5,2),
    td_defense_pct          NUMERIC(5,2),
    sub_avg_15m             NUMERIC(5,2),
    ctrl_time_pct           NUMERIC(5,2),
    -- Momento recente (ultimas 3 lutas)
    last3_wins              INT DEFAULT 0,
    last3_sig_str_per_min   NUMERIC(5,2),
    last3_td_avg_15m        NUMERIC(5,2),
    current_streak          INT DEFAULT 0, -- Positivo = vitorias seguidas, Negativo = derrotas
    -- Radar de Estilo (0 a 100) & Arquetipo
    style_archetype         TEXT, -- Striker de Volume, Nocauteador, Wrestler, Finalizador, Equilibrado
    score_striking_volume   NUMERIC(5,2),
    score_power             NUMERIC(5,2),
    score_wrestling         NUMERIC(5,2),
    score_grappling         NUMERIC(5,2),
    score_defense           NUMERIC(5,2),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Pilar 1: Benchmarks e tendencias por categoria de peso
CREATE TABLE IF NOT EXISTS marts.weightclass_benchmarks (
    weight_class_pt         TEXT PRIMARY KEY,
    total_fights            INT NOT NULL,
    avg_height_cm           NUMERIC(5,1),
    avg_reach_cm            NUMERIC(5,1),
    avg_winner_age          NUMERIC(4,1),
    avg_loser_age           NUMERIC(4,1),
    ko_rate_pct             NUMERIC(5,2),
    sub_rate_pct            NUMERIC(5,2),
    dec_rate_pct            NUMERIC(5,2),
    avg_fight_duration_sec  INT,
    reach_advantage_win_pct NUMERIC(5,2),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Pilar 2: Raio-X das lutas do Proximo Card (Matchups pre-calculados)
CREATE TABLE IF NOT EXISTS marts.upcoming_card_matchups (
    fight_id                TEXT PRIMARY KEY REFERENCES staging.fights(fight_id),
    event_id                TEXT NOT NULL REFERENCES staging.events(event_id),
    event_name              TEXT NOT NULL,
    event_date              DATE,
    bout_order              INT,
    weight_class_pt         TEXT,
    is_title_bout           BOOLEAN DEFAULT FALSE,
    fighter_a_id            TEXT NOT NULL,
    fighter_a_name          TEXT NOT NULL,
    fighter_a_country       TEXT,
    fighter_a_style         TEXT,
    fighter_b_id            TEXT NOT NULL,
    fighter_b_name          TEXT NOT NULL,
    fighter_b_country       TEXT,
    fighter_b_style         TEXT,
    -- Diferenciais fisicos (A - B)
    height_diff_cm          NUMERIC(5,1),
    reach_diff_cm           NUMERIC(5,1),
    age_diff_years          NUMERIC(4,1),
    stance_matchup          TEXT, -- Ex: Destro vs Canhoto
    -- Choque de estilos & vantagens taticas
    style_matchup_label     TEXT, -- Ex: Wrestler vs Striker de Volume
    striking_diff_per_min   NUMERIC(5,2),
    wrestling_edge_a        NUMERIC(5,2),
    wrestling_edge_b        NUMERIC(5,2),
    has_brazilian           BOOLEAN DEFAULT FALSE,
    insights_json           JSONB DEFAULT '[]'::jsonb,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- INDICES PRINCIPAIS
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_staging_events_status_date ON staging.events (status, event_date DESC);
CREATE INDEX IF NOT EXISTS idx_staging_fighters_country ON staging.fighters (country_code);
CREATE INDEX IF NOT EXISTS idx_staging_fighters_norm_name ON staging.fighters (normalized_name);
CREATE INDEX IF NOT EXISTS idx_staging_fights_event ON staging.fights (event_id);
CREATE INDEX IF NOT EXISTS idx_staging_fights_fighters ON staging.fights (fighter_a_id, fighter_b_id);
CREATE INDEX IF NOT EXISTS idx_marts_upcoming_event_date ON marts.upcoming_card_matchups (event_date ASC, bout_order ASC);
