-- ============================================================================
-- UfcLabs — Camada RAW para ESPN MMA JSON API (Fonte Principal da Fase 1)
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.espn_events (
    event_id        TEXT PRIMARY KEY,
    event_url       TEXT NOT NULL,
    name            TEXT NOT NULL,
    short_name      TEXT,
    season_year     INT,
    event_date_raw  TEXT,
    venue_name      TEXT,
    city            TEXT,
    state           TEXT,
    country         TEXT,
    status          TEXT NOT NULL CHECK (status IN ('completed', 'upcoming')),
    scraped_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.espn_fighters (
    fighter_id          TEXT PRIMARY KEY,
    fighter_url         TEXT NOT NULL,
    full_name           TEXT NOT NULL,
    first_name          TEXT,
    last_name           TEXT,
    nickname            TEXT,
    gender              TEXT,
    is_active           BOOLEAN,
    height_inches       NUMERIC(5,2),
    height_raw          TEXT,
    weight_lbs          NUMERIC(6,2),
    weight_raw          TEXT,
    reach_inches        NUMERIC(5,2),
    reach_raw           TEXT,
    stance_raw          TEXT,
    dob_raw             TEXT,
    citizenship         TEXT,
    country_code        TEXT,
    association_name    TEXT,
    weight_class_raw    TEXT,
    record_raw          TEXT,
    scraped_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.espn_fights (
    fight_id            TEXT PRIMARY KEY,
    fight_url           TEXT NOT NULL,
    event_id            TEXT NOT NULL,
    bout_order          INT,
    card_segment        TEXT,
    fighter_a_id        TEXT NOT NULL,
    fighter_b_id        TEXT NOT NULL,
    winner_id           TEXT,
    status_name_raw     TEXT,
    weight_class_raw    TEXT,
    scheduled_rounds    INT,
    format_desc_raw     TEXT,
    is_title_bout       BOOLEAN NOT NULL DEFAULT FALSE,
    method_name_raw     TEXT,
    method_display_raw  TEXT,
    finish_round        INT,
    finish_clock_raw    TEXT,
    referee_name        TEXT,
    status              TEXT NOT NULL CHECK (status IN ('completed', 'upcoming')),
    scraped_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.espn_fight_stats (
    fight_id                TEXT NOT NULL,
    fighter_id              TEXT NOT NULL,
    knockdowns              INT,
    total_str_landed        INT,
    total_str_attempted     INT,
    sig_str_landed          INT,
    sig_str_attempted       INT,
    dist_head_landed        INT,
    dist_head_attempted     INT,
    dist_body_landed        INT,
    dist_body_attempted     INT,
    dist_leg_landed         INT,
    dist_leg_attempted      INT,
    clinch_head_landed      INT,
    clinch_head_attempted   INT,
    clinch_body_landed      INT,
    clinch_body_attempted   INT,
    clinch_leg_landed       INT,
    clinch_leg_attempted    INT,
    ground_head_landed      INT,
    ground_head_attempted   INT,
    ground_body_landed      INT,
    ground_body_attempted   INT,
    ground_leg_landed       INT,
    ground_leg_attempted    INT,
    td_landed               INT,
    td_attempted            INT,
    td_slams                INT,
    sub_attempts            INT,
    reversals               INT,
    advances                INT,
    advance_half_guard      INT,
    advance_side            INT,
    advance_mount           INT,
    advance_back            INT,
    ctrl_time_sec           INT,
    scraped_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (fight_id, fighter_id)
);

CREATE TABLE IF NOT EXISTS raw.espn_judge_scorecards (
    fight_id        TEXT NOT NULL,
    fighter_id      TEXT NOT NULL,
    official_id     TEXT NOT NULL,
    judge_name      TEXT,
    score_order     INT,
    score_value     NUMERIC(5,1),
    scraped_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (fight_id, fighter_id, official_id)
);

CREATE INDEX IF NOT EXISTS idx_raw_espn_events_status ON raw.espn_events (status, season_year DESC);
CREATE INDEX IF NOT EXISTS idx_raw_espn_fights_event ON raw.espn_fights (event_id, bout_order ASC);
CREATE INDEX IF NOT EXISTS idx_raw_espn_fights_status ON raw.espn_fights (status);
CREATE INDEX IF NOT EXISTS idx_raw_espn_fighters_country ON raw.espn_fighters (country_code);
