# Architecture

## Vue d'ensemble

Le projet est un pipeline ETL classique en couches, suivi d'une couche de
restitution Power BI. Les donnees circulent dans un seul sens :

```
NBA Stats API
      |
      v
 [ EXTRACT ]   src/extract/      -> data/raw/ (CSV bruts)
      |
      v
 [ TRANSFORM ] src/transform/    -> nettoyage, parsing des lineups
      |
      v
 [ ANALYTICS ] src/analytics/    -> scores derives (impact, chemistry, ...)
      |
      v
 [ LOAD ]      src/load/         -> PostgreSQL (schema nba) + CSV Power BI
      |
      v
 [ BI ]        Power BI Desktop  -> dashboard 9 pages
```

L'orchestration complete est realisee par `src/main.py`.

## Couches et responsabilites

Le decoupage respecte une separation stricte des responsabilites.

### 1. Extract (`src/extract/`)

- `nba_client.py` : wrapper resilient autour de `nba_api` (retries, backoff,
  pauses, headers, conversion en DataFrame). C'est le seul module qui parle a
  l'API.
- `extract_teams.py` / `extract_players.py` : donnees statiques (pas d'appel
  reseau pour l'identite des equipes/joueurs).
- `extract_lineups.py` : appelle `TeamDashLineups` (mesures `Advanced` + `Base`)
  par combinaison (equipe, saison, type, taille de groupe), fusionne le
  `PLUS_MINUS`, sauvegarde chaque payload en CSV (reprise possible).
- `extract_all.py` : orchestre l'extraction et renvoie un `RawDataBundle`.

### 2. Transform (`src/transform/`)

- `clean_players.py` / `clean_lineups.py` : renommage en snake_case, typage,
  dedoublonnage, suppression des lignes sans signal.
- `build_lineup_ids.py` : parse `GROUP_ID` / `GROUP_NAME` en 5 emplacements
  joueurs et construit `dim_lineup`.
- `build_metrics.py` : construit `dim_season`, appelle la couche analytics et
  assemble `fact_lineup_performance`.

### 3. Analytics (`src/analytics/`)

Fonctions pures qui prennent un DataFrame et renvoient des Series de scores
normalisees 0-100 *par cohorte* (saison, type, taille de groupe) :

- `lineup_ranking.py` : impact, offensif, defensif, two-way, flag de fiabilite,
  categorie.
- `chemistry_score.py`, `underused_score.py`, `stability_score.py` : scores
  metiers dedies.
- `__init__.py` : helpers de normalisation (`min_max_normalize`,
  `grouped_normalize`, `minutes_weight`).

### 4. Load (`src/load/`)

- `load_to_postgres.py` : applique le schema SQL (idempotent), full-refresh des
  tables (truncate puis insert), dans un ordre respectant les cles etrangeres.
- `export_to_csv.py` : exporte dimensions, faits et vues Power BI en CSV propres
  (reconstruction des vues en pandas, donc independant de la base).

## Couche base de donnees

PostgreSQL 16, schema `nba`, modele en etoile (voir `docs/data_dictionary.md`).
Les fichiers `sql/*.sql` sont :

1. `01_create_schema.sql` — schema `nba`.
2. `02_create_tables.sql` — dimensions + table de faits (idempotent).
3. `03_create_views.sql` — vues analytiques.
4. `04_powerbi_views.sql` — vue large prete pour Power BI.

Ils sont executes automatiquement par Docker (montage dans
`docker-entrypoint-initdb.d`) et/ou par le pipeline via `database.apply_schema()`.

## Choix de conception

- **Normalisation par cohorte** : un duo est compare a d'autres duos, pas a une
  lineup de 5. Cela evite les biais d'echelle entre tailles de groupe.
- **Idempotence** : schema en `IF NOT EXISTS` / `CREATE OR REPLACE`, load en
  full-refresh, extraction avec cache CSV. Le pipeline peut etre relance sans
  rien casser.
- **Export CSV independant de la base** : permet d'utiliser Power BI sans
  PostgreSQL (Option B).
- **Configuration centralisee** : seuils, chemins et parametres dans
  `src/config.py`, secrets dans `.env`.

## Gestion des erreurs et observabilite

- Retries avec backoff exponentiel sur les appels API.
- Logging structure (console + `logs/pipeline.log`).
- `main.py` encapsule l'execution dans un guard top-level (code de sortie 0/1).
- Si la base est injoignable, le pipeline bascule en export CSV seul.
