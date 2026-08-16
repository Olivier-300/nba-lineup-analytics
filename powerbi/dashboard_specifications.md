# Specifications du tableau de bord Power BI

Document de conception du rapport `nba_lineup_dashboard.pbix`. Le fichier `.pbix`
est a construire manuellement dans Power BI Desktop a partir de ces consignes,
des mesures DAX (`dax_measures.md`) et des donnees (PostgreSQL ou CSV).

---

## 1. Connexion des donnees

Deux options (voir README) :

- **Option A - PostgreSQL** : `Obtenir les donnees > PostgreSQL database`.
  Hote `localhost`, port `5433` (voir `POSTGRES_PORT` dans `.env`), base
  `nba_lineup_db`. Importer les tables du schema `nba` et la vue
  `vw_powerbi_lineup_dashboard`.
- **Option B - CSV** : `Obtenir les donnees > Texte/CSV` depuis
  `data/exports_powerbi/`.

Mode de stockage recommande : **Import** (donnees figees, performances optimales).

---

## 2. Modele relationnel

Schema en etoile. Relations a creer (toutes en cardinalite 1 -> *, sens unique
de la dimension vers la table de faits) :

| Table dimension | Cle | Table de faits | Cle | Cardinalite |
|---|---|---|---|---|
| `dim_team` | `team_id` | `fact_lineup_performance` | `team_id` | 1 -> * |
| `dim_season` | `season_id` | `fact_lineup_performance` | `season_id` | 1 -> * |
| `dim_lineup` | `lineup_id` | `fact_lineup_performance` | `lineup_id` | 1 -> * |

`dim_player` reste une table de reference (utilisee pour la page Player
Chemistry Network via `vw_player_chemistry_edges` / `vw_player_chemistry_nodes`).

Marquer `dim_season` comme triee par `start_year`. Masquer les colonnes
techniques (`lineup_perf_id`, cles etrangeres) de la vue Rapport.

---

## 3. Charte graphique

Theme sombre "NBA" (fournir aussi une variante claire via un theme JSON) :

| Usage | Couleur |
|---|---|
| Fond de page | `#111827` |
| Cartes / visuels | `#1F2937` |
| Texte principal | `#FFFFFF` |
| Accent bleu | `#2563EB` |
| Accent orange | `#F97316` |
| Positif | `#22C55E` |
| Negatif | `#EF4444` |

Regles de design :
- Titres clairs en haut de chaque page, sous-titre explicatif.
- Bandeau de slicers en haut (Season, Team, Group Quantity, Sample Reliability).
- Barre de navigation par boutons (bookmarks) a gauche.
- Tooltips personnalises (page tooltip dediee).
- Police : Segoe UI. Coins de cartes arrondis, ombres legeres.

---

## 4. Slicers globaux (sync entre pages)

- **Season** (`dim_season[season_label]`)
- **Team** (`dim_team[team_name]`)
- **Group Quantity** (`fact_lineup_performance[group_quantity]`)
- **Sample Reliability** (`fact_lineup_performance[sample_reliability_flag]`)

Synchroniser ces slicers sur toutes les pages (Affichage > Synchroniser les
segments), sauf indication contraire.

---

## 5. Pages du rapport

### PAGE 1 - Executive Overview

Objectif : vue globale des meilleures lineups.

- **KPI** : `Best Net Rating`, `Best Lineup Impact Score`, `Best Team Rotation Score`, `Lineups Count` (cartes).
- **Bar chart** : Top 10 lineups par `Average Lineup Impact Score` (axe : `dim_lineup[group_name]`, filtre Top N = 10).
- **Scatter plot** : `Total Minutes` (X) vs `Average Net Rating` (Y), details = lineup, taille = `lineup_impact_score`.
- **Matrix** : classement equipes (lignes = `team_name`, valeurs = `Average Lineup Impact Score`, `Average Net Rating`, `Reliable Lineups Count`).
- **Slicers** : Season, Team, Group Quantity, Sample Reliability.

### PAGE 2 - Team Lineup Explorer

Objectif : explorer les lineups d'une equipe.

- **Table** detaillee des lineups (group_name, minutes, off/def/net rating, scores).
- **Bar chart** des meilleures lineups de l'equipe selectionnee.
- **Scatter** `off_rating` (X) vs `def_rating` (Y) — inverser l'axe Y pour que "haut" = bonne defense.
- **Heatmap** (matrix avec mise en forme conditionnelle) Net Rating par lineup.
- **Decomposition Tree** sur `Average Lineup Impact Score` (explication par team > group_quantity > group_name).
- **Tooltip personnalise** : details offensifs/defensifs (page tooltip).

### PAGE 3 - Duo Chemistry

Objectif : analyser les duos. Forcer `group_quantity = 2` (filtre de page).

- **Bar chart** : Top 20 duos par `Chemistry Score`.
- **Scatter** : `minutes` vs `chemistry_score`.
- **Matrix** : joueur 1 (lignes) x joueur 2 (colonnes), valeur = `net_rating`, mise en forme conditionnelle.
- **Bar chart** : meilleurs duos offensifs (`offensive_score`).
- **Bar chart** : meilleurs duos defensifs (`defensive_score`).
- **Slicers** : Team, Season.

### PAGE 4 - Trio & Five-Man Lineups

Objectif : comparer trios, quatuors et lineups completes.

- **Slicer** `group_quantity` (3, 4, 5) en haut.
- **Bar chart** : Top lineups par `Net Rating`.
- **Bar chart** : Top lineups par `Two-Way Balance Score`.
- **Bubble chart** : X = minutes, Y = net_rating, taille = `lineup_impact_score`.
- **Table** des lineups sous-utilisees (filtre `lineup_category = "Underused Gem"`).

### PAGE 5 - Underused Gems

Objectif : combinaisons a jouer davantage. Filtre de page : `underused_score`
eleve et `net_rating > 0`.

- **Table** : Top 15 underused lineups (group_name, minutes, net_rating, underused_score, lineup_category).
- **Scatter** : minutes faibles (X) vs net_rating eleve (Y), avec lignes de reference.
- **KPI** : `Best Underused Score`.
- **Slicer** : minutes minimum (slicer numerique sur `minutes`).
- **Zone de texte** : justification dynamique (`Best Underused Label`).

### PAGE 6 - Offensive vs Defensive Profile

Objectif : classifier les lineups par profil.

- **Scatter quadrant** : `off_rating` (X) vs `def_rating` (Y, inverse). Ajouter
  lignes de reference `Offensive Rating Benchmark` et `Defensive Rating Benchmark`
  pour delimiter 4 quadrants :
  - Elite Two-Way (haut off, basse def)
  - Offensive Only
  - Defensive Only
  - Weak Lineup
- **Bar chart** : `Offensive Score` par lineup.
- **Bar chart** : `Defensive Score` par lineup.
- **Radar chart** (custom visual gratuit) si possible : profil d'une lineup
  selectionnee (off_rating, def_rating, efg_pct, ts_pct, reb_pct).
- **Carte** : repartition par `lineup_category` (donut chart).

### PAGE 7 - Rotation Efficiency

Objectif : comparer les rotations des equipes.

- **Bar chart** : classement des equipes par `Average Lineup Impact Score`.
- **Carte / colonne** : `Reliable Lineups Count` par equipe.
- **Mesure** : `Rotation Concentration` (part des minutes dans les lineups fiables).
- **Histogramme** : distribution des minutes par equipe.
- **Heatmap** (matrix) : equipe (lignes) x `group_quantity` (colonnes), valeur = `Average Lineup Impact Score`.

### PAGE 8 - Player Chemistry Network

Objectif : visualiser les connexions entre joueurs.

- **Option A (Power BI)** : custom visual gratuit *Force-Directed Graph*
  (AppSource). Source = `vw_player_chemistry_edges` (source_player, target_player),
  poids = `chemistry_score`, info-bulle = `minutes`, `net_rating`.
- **Option B (HTML)** : export interactif via Python (NetworkX + PyVis) documente
  separement et embarque en page web ou en capture. Donnees `nodes` =
  `vw_player_chemistry_nodes`.
- **Slicers** : Team, Season (le graphe d'une seule equipe est plus lisible).

### PAGE 9 - Insights & Recommendations

Objectif : storytelling avec conclusions dynamiques.

- **Cartes texte** alimentees par mesures (`Best Lineup Label`,
  `Best Underused Label`, `Rotation Concentration`).
- **Phrases generees** (zones de texte avec mesures) :
  - "La meilleure lineup deux-sens est [Best Lineup Label]."
  - "[Best Underused Label] est sous-utilisee malgre un excellent Net Rating."
  - "Cette equipe concentre [Rotation Concentration] de ses minutes sur des lineups fiables."
- **Tableau** des recommandations (lineups Underused Gem triees par underused_score).
- **Definitions des metriques** (zone de texte ou page dediee, voir methodology).

---

## 6. Interactions, bookmarks et drillthrough

- **Navigation** : boutons + bookmarks pour passer d'une page a l'autre.
- **Drillthrough** : page de detail "Lineup Detail" accessible par clic droit
  sur une lineup (passe `group_name`). Page de detail "Team Detail" sur `team_name`.
- **Tooltips** : page tooltip dediee affichant off_rating, def_rating, net_rating,
  ts_pct, minutes, sample_reliability_flag.
- **Edit interactions** : limiter le cross-filtering la ou il nuit a la lisibilite
  (ex. les KPI ne doivent pas etre filtres par le clic sur le scatter).

---

## 7. Page de definitions (annexe)

Reprendre les definitions de `docs/methodology.md` : Lineup Impact Score,
Stability Score, Underused Score, Two-Way Balance, Chemistry Score, Sample
Reliability Flag, Lineup Category. Indispensable pour un public non technique.
