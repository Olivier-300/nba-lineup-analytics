-- =====================================================================
-- 03_create_views.sql
-- Analytical views joining the star schema into business-friendly shapes.
-- All views are CREATE OR REPLACE so the pipeline can refresh them safely.
-- =====================================================================

SET search_path TO nba, public;

-- ---------------------------------------------------------------------
-- vw_lineup_overview : the denormalised backbone used by every other view.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_lineup_overview AS
SELECT
    f.lineup_perf_id,
    f.lineup_id,
    d.group_id,
    d.group_name,
    f.group_quantity,
    t.team_id,
    t.team_name,
    t.team_abbreviation,
    t.conference,
    s.season_id,
    s.season_label,
    f.season_type,
    f.games_played,
    f.wins,
    f.losses,
    f.win_pct,
    f.minutes,
    f.off_rating,
    f.def_rating,
    f.net_rating,
    f.ast_pct,
    f.ast_to,
    f.ast_ratio,
    f.oreb_pct,
    f.dreb_pct,
    f.reb_pct,
    f.tm_tov_pct,
    f.efg_pct,
    f.ts_pct,
    f.pace,
    f.pie,
    f.plus_minus,
    f.lineup_impact_score,
    f.stability_score,
    f.underused_score,
    f.two_way_balance_score,
    f.offensive_score,
    f.defensive_score,
    f.chemistry_score,
    f.sample_reliability_flag,
    f.lineup_category,
    d.player_1_id, d.player_2_id, d.player_3_id, d.player_4_id, d.player_5_id,
    d.player_1_name, d.player_2_name, d.player_3_name, d.player_4_name, d.player_5_name
FROM fact_lineup_performance f
JOIN dim_lineup d ON d.lineup_id = f.lineup_id
JOIN dim_team   t ON t.team_id   = f.team_id
JOIN dim_season s ON s.season_id = f.season_id;

-- ---------------------------------------------------------------------
-- vw_best_duos : two-player groups ranked by chemistry score.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_best_duos AS
SELECT
    o.*,
    RANK() OVER (
        PARTITION BY o.season_label, o.season_type
        ORDER BY o.chemistry_score DESC NULLS LAST
    ) AS chemistry_rank
FROM vw_lineup_overview o
WHERE o.group_quantity = 2;

-- ---------------------------------------------------------------------
-- vw_best_trios : three-player groups ranked by lineup impact.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_best_trios AS
SELECT
    o.*,
    RANK() OVER (
        PARTITION BY o.season_label, o.season_type
        ORDER BY o.lineup_impact_score DESC NULLS LAST
    ) AS impact_rank
FROM vw_lineup_overview o
WHERE o.group_quantity = 3;

-- ---------------------------------------------------------------------
-- vw_best_five_man_lineups : full 5-man units ranked by lineup impact.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_best_five_man_lineups AS
SELECT
    o.*,
    RANK() OVER (
        PARTITION BY o.season_label, o.season_type
        ORDER BY o.lineup_impact_score DESC NULLS LAST
    ) AS impact_rank
FROM vw_lineup_overview o
WHERE o.group_quantity = 5;

-- ---------------------------------------------------------------------
-- vw_underused_lineups : strong net rating but limited minutes.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_underused_lineups AS
SELECT
    o.*,
    RANK() OVER (
        PARTITION BY o.season_label, o.season_type, o.group_quantity
        ORDER BY o.underused_score DESC NULLS LAST
    ) AS underused_rank
FROM vw_lineup_overview o
WHERE o.lineup_category = 'Underused Gem'
   OR (o.underused_score >= 60 AND o.net_rating > 0);

-- ---------------------------------------------------------------------
-- vw_team_rotation_summary : how concentrated and efficient a team is.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_team_rotation_summary AS
SELECT
    o.team_id,
    o.team_name,
    o.team_abbreviation,
    o.conference,
    o.season_label,
    o.season_type,
    COUNT(*)                                          AS lineups_count,
    COUNT(*) FILTER (WHERE o.sample_reliability_flag = 'Reliable Sample') AS reliable_lineups_count,
    ROUND(AVG(o.lineup_impact_score), 2)             AS avg_lineup_impact_score,
    ROUND(AVG(o.net_rating), 2)                       AS avg_net_rating,
    ROUND(AVG(o.two_way_balance_score), 2)           AS avg_two_way_balance_score,
    ROUND(SUM(o.minutes), 1)                          AS total_minutes,
    ROUND(MAX(o.net_rating), 2)                       AS best_net_rating,
    ROUND(MAX(o.lineup_impact_score), 2)             AS best_lineup_impact_score
FROM vw_lineup_overview o
GROUP BY
    o.team_id, o.team_name, o.team_abbreviation, o.conference,
    o.season_label, o.season_type;

-- ---------------------------------------------------------------------
-- vw_player_chemistry_edges : duo data reshaped as graph edges.
-- One row per ordered duo (player_1 -> player_2) for network visuals.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_player_chemistry_edges AS
SELECT
    o.player_1_name AS source_player,
    o.player_1_id   AS source_player_id,
    o.player_2_name AS target_player,
    o.player_2_id   AS target_player_id,
    o.team_name     AS team,
    o.team_id,
    o.season_label  AS season,
    o.season_type,
    o.minutes,
    o.net_rating,
    o.chemistry_score
FROM vw_lineup_overview o
WHERE o.group_quantity = 2
  AND o.player_1_name IS NOT NULL
  AND o.player_2_name IS NOT NULL;
