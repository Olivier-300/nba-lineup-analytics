# Dictionnaire de donnees

Schema PostgreSQL : `nba`. Modele en etoile (4 dimensions + 1 table de faits)
et vues analytiques.

---

## Dimensions

### `dim_team`

| Colonne | Type | Description |
|---|---|---|
| `team_id` | BIGINT (PK) | Identifiant NBA de l'equipe |
| `team_name` | TEXT | Nom complet (ex. Golden State Warriors) |
| `team_abbreviation` | TEXT | Abreviation (ex. GSW) |
| `city` | TEXT | Ville |
| `conference` | TEXT | East / West |

### `dim_player`

| Colonne | Type | Description |
|---|---|---|
| `player_id` | BIGINT (PK) | Identifiant NBA du joueur |
| `player_name` | TEXT | Nom complet |
| `is_active` | BOOLEAN | Joueur actif a l'extraction |
| `team_id` | BIGINT (FK) | Equipe (peut etre nul) |

### `dim_season`

| Colonne | Type | Description |
|---|---|---|
| `season_id` | INTEGER (PK) | Annee de debut (ex. 2024) |
| `season_label` | TEXT | Libelle (ex. 2024-25) |
| `start_year` | INTEGER | Annee de debut |
| `end_year` | INTEGER | Annee de fin |

### `dim_lineup`

| Colonne | Type | Description |
|---|---|---|
| `lineup_id` | TEXT (PK) | Id stable de la combinaison (group_id nettoye) |
| `group_id` | TEXT | Id brut NBA (`-id1-id2-...-`) |
| `group_name` | TEXT | Noms concatenes (`Joueur A - Joueur B`) |
| `group_quantity` | SMALLINT | Taille du groupe (2 a 5) |
| `player_1_id` .. `player_5_id` | BIGINT | Ids des joueurs (nuls au-dela de la taille) |
| `player_1_name` .. `player_5_name` | TEXT | Noms des joueurs |

---

## Table de faits

### `fact_lineup_performance`

Grain : une ligne par (lineup, equipe, saison, type de saison).

| Colonne | Type | Description |
|---|---|---|
| `lineup_perf_id` | TEXT (PK) | Cle surrogate (`lineup_id_team_season_type`) |
| `lineup_id` | TEXT (FK) | Reference `dim_lineup` |
| `team_id` | BIGINT (FK) | Reference `dim_team` |
| `season_id` | INTEGER (FK) | Reference `dim_season` |
| `season_type` | TEXT | Regular Season / Playoffs |
| `group_quantity` | SMALLINT | Taille du groupe |
| `games_played` | INTEGER | Matchs joues |
| `wins` / `losses` | INTEGER | Victoires / defaites |
| `win_pct` | NUMERIC | Pourcentage de victoires (0-1) |
| `minutes` | NUMERIC | Minutes cumulees |
| `off_rating` | NUMERIC | Points marques / 100 possessions |
| `def_rating` | NUMERIC | Points encaisses / 100 possessions |
| `net_rating` | NUMERIC | off_rating - def_rating |
| `ast_pct` | NUMERIC | % de paniers sur passe |
| `ast_to` | NUMERIC | Ratio passes / pertes |
| `ast_ratio` | NUMERIC | Passes / 100 possessions |
| `oreb_pct` | NUMERIC | % rebonds offensifs |
| `dreb_pct` | NUMERIC | % rebonds defensifs |
| `reb_pct` | NUMERIC | % rebonds totaux |
| `tm_tov_pct` | NUMERIC | % de pertes de balle |
| `efg_pct` | NUMERIC | Effective Field Goal % |
| `ts_pct` | NUMERIC | True Shooting % |
| `pace` | NUMERIC | Possessions / 48 min |
| `pie` | NUMERIC | Player Impact Estimate |
| `plus_minus` | NUMERIC | +/- cumule |
| `lineup_impact_score` | NUMERIC | Score d'impact normalise 0-100 |
| `stability_score` | NUMERIC | Regularite d'utilisation 0-100 |
| `underused_score` | NUMERIC | Sous-utilisation 0-100 |
| `two_way_balance_score` | NUMERIC | Equilibre attaque/defense 0-100 |
| `offensive_score` | NUMERIC | Profil offensif 0-100 |
| `defensive_score` | NUMERIC | Profil defensif 0-100 |
| `chemistry_score` | NUMERIC | Alchimie 0-100 |
| `sample_reliability_flag` | TEXT | Low / Medium / Reliable Sample |
| `lineup_category` | TEXT | Categorie metier (voir methodology) |

---

## Vues

| Vue | Description |
|---|---|
| `vw_lineup_overview` | Faits denormalises (jointure dimensions) — base des autres vues |
| `vw_best_duos` | Duos classes par chemistry_score |
| `vw_best_trios` | Trios classes par lineup_impact_score |
| `vw_best_five_man_lineups` | Lineups de 5 classees par lineup_impact_score |
| `vw_underused_lineups` | Lineups performantes mais peu utilisees |
| `vw_team_rotation_summary` | Agregats de rotation par equipe / saison |
| `vw_player_chemistry_edges` | Aretes du graphe de joueurs (duos) |
| `vw_powerbi_lineup_dashboard` | Vue large, colonnes lisibles, prete Power BI |

---

## Exports CSV (`data/exports_powerbi/`)

Memes contenus que les tables/vues ci-dessus, plus
`vw_player_chemistry_nodes.csv` (noeuds du graphe agreges par joueur :
`player_name`, `team`, `total_minutes`, `avg_net_rating`, `avg_chemistry_score`).
Encodage UTF-8 BOM pour une lecture directe par Power BI / Excel.
