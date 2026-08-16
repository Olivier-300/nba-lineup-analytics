# Exemples d'analyses metier

Ce document illustre les questions business auxquelles la plateforme repond et
la facon d'y arriver (SQL ou Power BI). Les chiffres exacts dependent des
saisons chargees.

---

## 1. Quel est le meilleur duo d'une equipe ?

**SQL**
```sql
SELECT group_name, minutes, net_rating, chemistry_score
FROM nba.vw_best_duos
WHERE team_abbreviation = 'BOS' AND season_label = '2024-25'
ORDER BY chemistry_score DESC
LIMIT 1;
```

**Power BI** : page *Duo Chemistry*, slicer Team, tri du bar chart par
`Chemistry Score`.

---

## 2. Quelle est la meilleure lineup de 5 ?

```sql
SELECT team_name, group_name, minutes, net_rating, lineup_impact_score
FROM nba.vw_best_five_man_lineups
WHERE season_label = '2024-25'
ORDER BY lineup_impact_score DESC
LIMIT 10;
```

---

## 3. Quelle lineup est performante mais sous-utilisee ?

```sql
SELECT team_name, group_name, group_quantity, minutes, net_rating, underused_score
FROM nba.vw_underused_lineups
WHERE season_label = '2024-25'
ORDER BY underused_score DESC
LIMIT 15;
```

Lecture : un Net Rating positif eleve avec peu de minutes = piste de rotation a
exploiter pour le coach.

---

## 4. Bon attaque, mauvaise defense ?

```sql
SELECT team_name, group_name, off_rating, def_rating, net_rating
FROM nba.vw_lineup_overview
WHERE lineup_category = 'Offensive Firepower'
  AND season_label = '2024-25'
ORDER BY off_rating DESC;
```

---

## 5. Quels joueurs ont la meilleure alchimie ?

```sql
SELECT source_player, target_player, team, minutes, net_rating, chemistry_score
FROM nba.vw_player_chemistry_edges
WHERE season = '2024-25'
ORDER BY chemistry_score DESC
LIMIT 20;
```

Visualisation : page *Player Chemistry Network* (graphe force-directed).

---

## 6. Quels joueurs degradent un groupe ?

Comparer le chemistry_score des duos contenant un joueur a la moyenne de
l'equipe : un joueur dont la majorite des duos affiche un score bas tire le
groupe vers le bas.

```sql
SELECT p.player_name,
       ROUND(AVG(e.chemistry_score), 1) AS avg_duo_chemistry,
       COUNT(*) AS duos
FROM nba.vw_player_chemistry_edges e
JOIN nba.dim_player p
  ON p.player_name IN (e.source_player, e.target_player)
WHERE e.season = '2024-25'
GROUP BY p.player_name
HAVING COUNT(*) >= 3
ORDER BY avg_duo_chemistry ASC
LIMIT 10;
```

---

## 7. Quelle lineup est la plus stable ?

```sql
SELECT team_name, group_name, minutes, games_played, stability_score
FROM nba.vw_lineup_overview
WHERE group_quantity = 5 AND season_label = '2024-25'
ORDER BY stability_score DESC
LIMIT 10;
```

---

## 8. Quelle equipe a les meilleures rotations ?

```sql
SELECT team_name, lineups_count, reliable_lineups_count,
       avg_lineup_impact_score, total_minutes
FROM nba.vw_team_rotation_summary
WHERE season_label = '2024-25'
ORDER BY avg_lineup_impact_score DESC;
```

Une equipe avec un `avg_lineup_impact_score` eleve ET beaucoup de
`reliable_lineups_count` possede une rotation profonde et efficace.

---

## 9. Fiabilite selon le volume de minutes

Filtrer systematiquement sur `sample_reliability_flag = 'Reliable Sample'`
pour les decisions importantes ; les duos "Low Sample" servent surtout a
reperer des pistes a confirmer.

---

## Recommandations type (page Insights)

- "La lineup [X] a le meilleur equilibre attaque/defense (two_way_balance_score
  le plus eleve)."
- "Le duo [A-B] est sous-utilise malgre un Net Rating de +Y sur Z minutes."
- "L'equipe [T] concentre N % de ses minutes sur ses lineups fiables : rotation
  courte, risque en cas de blessure."
- "La lineup [W] joue beaucoup mais affiche un net_rating negatif : candidate a
  une reduction de minutes."
