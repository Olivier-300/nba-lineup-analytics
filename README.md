# NBA Lineup Analytics Platform — Player Chemistry & Rotation Optimization

Plateforme d'analyse des lineups NBA (duos, trios, quatuors et cinq complets)
qui identifie les meilleures combinaisons de joueurs, les lineups sous-utilisees,
les mauvaises associations et les rotations les plus efficaces.

Pipeline **Python** (extraction via `nba_api`, calcul de metriques avancees),
stockage **PostgreSQL** en modele etoile, restitution **Power BI** sur 9 pages.

---

## Contexte metier

> "Quelles combinaisons de joueurs maximisent le Net Rating, tout en conservant
> un bon equilibre offensif/defensif et un volume de minutes suffisant ?"

En se mettant dans la peau d'une franchise NBA, la plateforme repond a des
questions concretes : meilleur duo d'une equipe, meilleure lineup de 5, lineup
performante mais sous-utilisee, joueurs qui degradent un groupe, equipe avec la
meilleure rotation, fiabilite selon le volume de minutes, etc.
(voir `docs/insights_examples.md`).

---

## Stack technique

| Domaine | Outils |
|---|---|
| Extraction | Python, `nba_api`, `requests` |
| Transformation | `pandas`, `numpy` |
| Base de donnees | PostgreSQL 16, `SQLAlchemy`, `psycopg2` |
| Infra | Docker, Docker Compose |
| BI | Power BI Desktop |
| Graphe joueurs | `networkx`, `pyvis` (export HTML optionnel) |
| Exploration | Jupyter Notebook |

100 % d'outils gratuits.

---

## Architecture du pipeline

```
NBA Stats API  ->  EXTRACT  ->  TRANSFORM  ->  ANALYTICS  ->  LOAD  ->  Power BI
                   (raw CSV)    (clean)        (scores)       (PostgreSQL
                                                              + CSV exports)
```

Detail complet : `docs/architecture.md`.

---

## Modele de donnees (etoile)

- Dimensions : `dim_team`, `dim_player`, `dim_season`, `dim_lineup`
- Faits : `fact_lineup_performance`
- Vues : `vw_lineup_overview`, `vw_best_duos`, `vw_best_trios`,
  `vw_best_five_man_lineups`, `vw_underused_lineups`,
  `vw_team_rotation_summary`, `vw_player_chemistry_edges`,
  `vw_powerbi_lineup_dashboard`

Detail complet : `docs/data_dictionary.md`.

---

## Metriques calculees

| Metrique | Idee |
|---|---|
| Lineup Impact Score | Net Rating pondere par log(minutes), normalise 0-100 |
| Stability Score | Minutes par match joue |
| Underused Score | Net Rating eleve + minutes faibles |
| Two-Way Balance Score | Equilibre attaque / defense |
| Offensive / Defensive Score | Profils offensif et defensif |
| Chemistry Score | Alchimie d'un groupe (net rating + win% + +/-) |
| Sample Reliability Flag | Low / Medium / Reliable selon les minutes |
| Lineup Category | Elite, Underused Gem, Offensive Firepower, ... |

Formules detaillees : `docs/methodology.md`.

---

## Structure du projet

```
.
├── README.md
├── requirements.txt
├── .env.example
├── docker-compose.yml
├── data/                # raw / processed / exports_powerbi
├── notebooks/           # exploration (01) + EDA (02)
├── src/
│   ├── config.py        # configuration centralisee + logging
│   ├── database.py      # engine SQLAlchemy, application du schema
│   ├── models.py        # conteneur du modele en memoire
│   ├── extract/         # nba_client, teams, players, lineups, all
│   ├── transform/       # clean_*, build_lineup_ids, build_metrics
│   ├── analytics/       # chemistry, underused, stability, lineup_ranking
│   ├── load/            # load_to_postgres, export_to_csv
│   └── main.py          # orchestrateur CLI
├── sql/                 # 01_schema, 02_tables, 03_views, 04_powerbi_views
├── powerbi/             # dax_measures.md, dashboard_specifications.md
└── docs/                # architecture, data_dictionary, methodology, insights
```

---

## Installation

### 1. Prerequis

- Python 3.11+ (teste en 3.12)
- Docker Desktop (pour PostgreSQL) — optionnel mais recommande
- Power BI Desktop (Windows)

### 2. Environnement Python

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows
# source .venv/bin/activate         # macOS / Linux
pip install -r requirements.txt
```

> **Notebooks (optionnel)** : `pip install -r requirements-notebooks.txt`  
> Sur Windows, Jupyter peut echouer sans *Long Path support* — le pipeline
> principal n'en a pas besoin.

### 3. Variables d'environnement

```powershell
Copy-Item .env.example .env          # cp .env.example .env sur Unix
```

Ajuster les valeurs si besoin. Le port PostgreSQL par defaut est **5433** (pas
5432) pour eviter les conflits avec une instance locale deja presente.

### 4. Base de donnees (Docker)

```powershell
docker compose up -d
```

PostgreSQL demarre sur `localhost:5433` et execute automatiquement les scripts
`sql/` (schema, tables, vues).

---

## Execution du pipeline

Pipeline complet (extraction reelle depuis l'API NBA) :

```powershell
python -m src.main --seasons 2023-24 2024-25 --season_type "Regular Season" --group_quantities 2 3 4 5
```

Mode test (rapide : 1 saison, 2 equipes, tailles 2 et 5) :

```powershell
python -m src.main --test_mode
```

Si l'API NBA time out (erreur frequente), utilise le **mode demo** :

```powershell
python -m src.main --test_mode --demo_mode --no_db
```

Genere des lineups synthetiques realistes pour Power BI sans appeler `stats.nba.com`.

Options utiles :

| Option | Effet |
|---|---|
| `--seasons` | Saisons a extraire (ex. `2023-24 2024-25`) |
| `--season_type` | `"Regular Season"` et/ou `"Playoffs"` |
| `--group_quantities` | Tailles de lineup (2 3 4 5) |
| `--test_mode` | Run reduit pour tester rapidement |
| `--no_db` | Saute le chargement PostgreSQL (export CSV seul) |
| `--refresh` | Re-telecharge les fichiers bruts au lieu du cache |

Le pipeline enchaine : extraction -> nettoyage -> metriques -> chargement
PostgreSQL -> export CSV (`data/exports_powerbi/`). Si la base est injoignable,
il bascule automatiquement en export CSV seul.

> Note : l'API NBA Stats est limitee en debit. Le client integre des pauses,
> des retries et un cache CSV ; une extraction complete (30 equipes, plusieurs
> saisons) peut prendre du temps.

---

## Connexion Power BI

### Option 0 — Ouvrir le projet pre-construit (le plus rapide)

Un projet Power BI (`.pbip`) pret a l'emploi est fourni dans `powerbi/` :
`powerbi/NBA_Lineup_Dashboard.pbip`. Il contient deja le modele semantique
complet (8 tables, relations en etoile, 37 mesures DAX) et les 9 pages du
rapport avec les visuels natifs. Double-clique sur le `.pbip` pour l'ouvrir
dans Power BI Desktop — voir `powerbi/OUVRIR_LE_PROJET.md` pour le detail et
les limites connues (visuels AppSource a ajouter a la main).

### Option A — PostgreSQL (recommandee)

1. Power BI Desktop > *Obtenir les donnees* > *Base de donnees PostgreSQL*.
2. Serveur `localhost`, port **5433**, base `nba_lineup_db`.
3. Importer les tables du schema `nba` et la vue `vw_powerbi_lineup_dashboard`.
4. Creer les relations (voir `powerbi/dashboard_specifications.md`).

### Option B — CSV

1. *Obtenir les donnees* > *Texte/CSV* depuis `data/exports_powerbi/`.
2. Charger `dim_*.csv`, `fact_lineup_performance.csv` et les vues `vw_*.csv`.

Ensuite : creer les mesures DAX (`powerbi/dax_measures.md`) et construire les
pages selon `powerbi/dashboard_specifications.md`.

---

## Captures Power BI

- Executive Overview
<img width="1225" height="565" alt="Screenshot 2026-08-17 011110" src="https://github.com/user-attachments/assets/66391326-396b-4238-9951-8dd68ed5150b" />
- Team Lineup Explorer
<img width="1227" height="629" alt="Screenshot 2026-08-17 011131" src="https://github.com/user-attachments/assets/2918d609-cae2-484c-bfa3-bcd156eebbd6" />
- Duo Chemistry
<img width="1312" height="625" alt="Screenshot 2026-08-17 012124" src="https://github.com/user-attachments/assets/8a22beab-2e44-4f9d-a2f0-9121aa38bd1f" />
- Underused Gems
<img width="1305" height="507" alt="Screenshot 2026-08-17 012256" src="https://github.com/user-attachments/assets/08a521a3-8eb8-4646-a75e-684ce8595121" />
- Offensive vs Defensive Profile
<img width="1307" height="658" alt="Screenshot 2026-08-17 012546" src="https://github.com/user-attachments/assets/12950fea-8a6d-4b4f-9de3-14e9739640a8" />
- Player Chemistry Network
<img width="1292" height="596" alt="Screenshot 2026-08-17 012641" src="https://github.com/user-attachments/assets/e28a3171-52e5-48a0-90e5-dceec3d360c0" />
---

## Limites du projet

- Les metriques sont relatives a la cohorte chargee (voir methodology).
- `TeamDashLineups` mesure la performance collective, pas l'apport individuel
  isole : la chemistry est une approximation.
- L'API NBA n'est pas officielle : disponibilite et schema peuvent evoluer.

---

## Prochaines ameliorations

- Tests unitaires (`pytest`) sur la couche analytics.
- Orchestration planifiee (cron / Airflow) et historisation des saisons.
- Modele de contribution individuelle (RAPM / plus-minus ajuste).
- Export automatise du graphe de chemistry en HTML (NetworkX + PyVis).
- CI GitHub Actions (lint Ruff + tests).

---

## Depannage

### `pip install` echoue sur un chemin Jupyter trop long (Windows)

Le pipeline **n'a pas besoin de Jupyter**. Installe uniquement :

```powershell
pip install -r requirements.txt
```

Si tu veux les notebooks plus tard :

```powershell
pip install -r requirements-notebooks.txt
```

Ou active les chemins longs Windows :
[Enable Long Paths](https://pip.pypa.io/warnings/enable-long-paths), puis recree le venv :

```powershell
deactivate
Remove-Item -Recurse -Force .venv
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### `Bind for 0.0.0.0:5432 failed: port is already allocated`

Un autre service (PostgreSQL local, autre conteneur) utilise deja le port 5432.
Le projet utilise desormais **5433** par defaut. Verifie ton `.env` :

```env
POSTGRES_PORT=5433
```

Puis relance :

```powershell
docker compose down
docker compose up -d
```

Si le conteneur a ete cree avant le changement de port :

```powershell
docker rm -f nba_lineup_postgres
docker compose up -d
```

**Alternative** : garder 5432 en arretant l'autre PostgreSQL, ou en mappant
un autre port dans `.env` (ex. `POSTGRES_PORT=5434`).

### Docker Desktop non demarre

L'erreur `dockerDesktopLinuxEngine` signifie que Docker Desktop n'est pas lance.
Ouvre Docker Desktop, attends qu'il soit *Running*, puis relance `docker compose up -d`.

### Lancer sans Docker

Tu peux executer le pipeline sans base de donnees :

```powershell
python -m src.main --test_mode --no_db
```

Les CSV pour Power BI seront dans `data/exports_powerbi/`.

### API NBA : `Read timed out` / aucune lineup extraite

`stats.nba.com` est souvent lent ou bloque les requetes automatiques. Solutions :

1. **Mode demo (recommande pour Power BI maintenant)** :
   ```powershell
   python -m src.main --test_mode --demo_mode --no_db
   ```
2. **Reessayer plus tard** avec des parametres plus tolerants dans `.env` :
   ```env
   NBA_API_TIMEOUT=180
   NBA_API_SLEEP_SECONDS=5
   NBA_API_MAX_RETRIES=5
   ```
3. **Tester depuis un autre reseau** (VPN, partage de connexion mobile) si ton FAI
   ou pare-feu bloque l'API.
