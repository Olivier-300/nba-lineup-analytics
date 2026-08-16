-- =====================================================================
-- 04_powerbi_views.sql
-- Power BI oriented views: friendly column names, no technical leftovers.
-- =====================================================================

SET search_path TO nba, public;

-- ---------------------------------------------------------------------
-- vw_powerbi_lineup_dashboard : single wide, report-ready table.
-- Power BI can import this directly or build its own model on the dims.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_powerbi_lineup_dashboard AS
SELECT
    o.lineup_perf_id          AS "Lineup Performance Id",
    o.lineup_id               AS "Lineup Id",
    o.group_name              AS "Lineup",
    o.group_quantity          AS "Group Quantity",
    o.team_name               AS "Team",
    o.team_abbreviation       AS "Team Abbr",
    o.conference              AS "Conference",
    o.season_label            AS "Season",
    o.season_type             AS "Season Type",
    o.games_played            AS "Games Played",
    o.wins                    AS "Wins",
    o.losses                  AS "Losses",
    o.win_pct                 AS "Win Pct",
    o.minutes                 AS "Minutes",
    o.off_rating              AS "Offensive Rating",
    o.def_rating              AS "Defensive Rating",
    o.net_rating              AS "Net Rating",
    o.efg_pct                 AS "Effective FG Pct",
    o.ts_pct                  AS "True Shooting Pct",
    o.ast_ratio               AS "Assist Ratio",
    o.oreb_pct                AS "Off Reb Pct",
    o.dreb_pct                AS "Def Reb Pct",
    o.reb_pct                 AS "Reb Pct",
    o.tm_tov_pct              AS "Turnover Pct",
    o.pace                    AS "Pace",
    o.pie                     AS "PIE",
    o.plus_minus              AS "Plus Minus",
    o.lineup_impact_score     AS "Lineup Impact Score",
    o.stability_score         AS "Stability Score",
    o.underused_score         AS "Underused Score",
    o.two_way_balance_score   AS "Two-Way Balance Score",
    o.offensive_score         AS "Offensive Score",
    o.defensive_score         AS "Defensive Score",
    o.chemistry_score         AS "Chemistry Score",
    o.sample_reliability_flag AS "Sample Reliability",
    o.lineup_category         AS "Lineup Category"
FROM vw_lineup_overview o;
