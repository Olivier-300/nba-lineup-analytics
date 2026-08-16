-- =====================================================================
-- 01_create_schema.sql
-- Creates the analytics schema for the NBA Lineup Analytics Platform.
-- Runs first (alphabetical order) when mounted in docker-entrypoint-initdb.d.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS nba;

-- Default search_path so every following object lands in the nba schema.
SET search_path TO nba, public;

COMMENT ON SCHEMA nba IS 'Star schema for NBA lineup chemistry and rotation analytics.';
