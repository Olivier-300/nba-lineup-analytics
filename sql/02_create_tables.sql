-- =====================================================================
-- 02_create_tables.sql
-- Star schema: dimensions + lineup performance fact table.
-- Idempotent (IF NOT EXISTS) so the pipeline can be re-run safely.
-- =====================================================================

SET search_path TO nba, public;

-- ---------------------------------------------------------------------
-- Dimension: teams
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_team (
    team_id          BIGINT PRIMARY KEY,
    team_name        TEXT NOT NULL,
    team_abbreviation TEXT,
    city             TEXT,
    conference       TEXT
);

-- ---------------------------------------------------------------------
-- Dimension: players
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_player (
    player_id    BIGINT PRIMARY KEY,
    player_name  TEXT NOT NULL,
    is_active    BOOLEAN,
    team_id      BIGINT REFERENCES dim_team(team_id)
);

-- ---------------------------------------------------------------------
-- Dimension: seasons
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_season (
    season_id    INTEGER PRIMARY KEY,
    season_label TEXT NOT NULL UNIQUE,
    start_year   INTEGER NOT NULL,
    end_year     INTEGER NOT NULL
);

-- ---------------------------------------------------------------------
-- Dimension: lineups (the unique combination of players)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_lineup (
    lineup_id      TEXT PRIMARY KEY,
    group_id       TEXT NOT NULL,
    group_name     TEXT NOT NULL,
    group_quantity SMALLINT NOT NULL,
    player_1_id    BIGINT,
    player_2_id    BIGINT,
    player_3_id    BIGINT,
    player_4_id    BIGINT,
    player_5_id    BIGINT,
    player_1_name  TEXT,
    player_2_name  TEXT,
    player_3_name  TEXT,
    player_4_name  TEXT,
    player_5_name  TEXT
);

-- ---------------------------------------------------------------------
-- Fact: lineup performance per season / season type
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fact_lineup_performance (
    lineup_perf_id        TEXT PRIMARY KEY,
    lineup_id             TEXT NOT NULL REFERENCES dim_lineup(lineup_id),
    team_id               BIGINT NOT NULL REFERENCES dim_team(team_id),
    season_id             INTEGER NOT NULL REFERENCES dim_season(season_id),
    season_type           TEXT NOT NULL,
    group_quantity        SMALLINT NOT NULL,

    -- Volume / record
    games_played          INTEGER,
    wins                  INTEGER,
    losses                INTEGER,
    win_pct               NUMERIC(6, 4),
    minutes               NUMERIC(10, 2),

    -- Advanced ratings
    off_rating            NUMERIC(8, 2),
    def_rating            NUMERIC(8, 2),
    net_rating            NUMERIC(8, 2),
    ast_pct               NUMERIC(6, 4),
    ast_to                NUMERIC(8, 2),
    ast_ratio             NUMERIC(8, 2),
    oreb_pct              NUMERIC(6, 4),
    dreb_pct              NUMERIC(6, 4),
    reb_pct               NUMERIC(6, 4),
    tm_tov_pct            NUMERIC(6, 4),
    efg_pct               NUMERIC(6, 4),
    ts_pct                NUMERIC(6, 4),
    pace                  NUMERIC(8, 2),
    pie                   NUMERIC(6, 4),
    plus_minus            NUMERIC(10, 2),

    -- Derived analytics metrics (0-100 normalised unless stated)
    lineup_impact_score   NUMERIC(6, 2),
    stability_score       NUMERIC(6, 2),
    underused_score       NUMERIC(6, 2),
    two_way_balance_score NUMERIC(6, 2),
    offensive_score       NUMERIC(6, 2),
    defensive_score       NUMERIC(6, 2),
    chemistry_score       NUMERIC(6, 2),

    -- Qualitative segmentation
    sample_reliability_flag TEXT,
    lineup_category         TEXT
);

-- Helpful indexes for the analytical views and Power BI queries.
CREATE INDEX IF NOT EXISTS idx_fact_team        ON fact_lineup_performance (team_id);
CREATE INDEX IF NOT EXISTS idx_fact_season      ON fact_lineup_performance (season_id);
CREATE INDEX IF NOT EXISTS idx_fact_group_qty   ON fact_lineup_performance (group_quantity);
CREATE INDEX IF NOT EXISTS idx_fact_lineup      ON fact_lineup_performance (lineup_id);
CREATE INDEX IF NOT EXISTS idx_fact_season_type ON fact_lineup_performance (season_type);
