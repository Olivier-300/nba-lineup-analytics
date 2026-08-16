# Mesures DAX - NBA Lineup Analytics

Ce fichier regroupe toutes les mesures DAX a creer dans Power BI Desktop.
Le modele suppose une table de faits `fact_lineup_performance` reliee aux
dimensions `dim_team`, `dim_season`, `dim_lineup` (et `dim_player` pour les
analyses joueur).

Convention : creer une table de mesures dediee `_Measures` (table vide) pour
regrouper toutes les mesures et garder le modele lisible.

---

## 1. Mesures de base (agregats)

```dax
Total Minutes =
SUM ( fact_lineup_performance[minutes] )
```

```dax
Lineups Count =
COUNTROWS ( fact_lineup_performance )
```

```dax
Teams Count =
DISTINCTCOUNT ( fact_lineup_performance[team_id] )
```

```dax
Players Count =
DISTINCTCOUNT ( dim_player[player_id] )
```

```dax
Average Net Rating =
AVERAGE ( fact_lineup_performance[net_rating] )
```

```dax
Average Offensive Rating =
AVERAGE ( fact_lineup_performance[off_rating] )
```

```dax
Average Defensive Rating =
AVERAGE ( fact_lineup_performance[def_rating] )
```

```dax
Average Lineup Impact Score =
AVERAGE ( fact_lineup_performance[lineup_impact_score] )
```

```dax
Average Chemistry Score =
AVERAGE ( fact_lineup_performance[chemistry_score] )
```

```dax
Average Stability Score =
AVERAGE ( fact_lineup_performance[stability_score] )
```

```dax
Average Two-Way Balance Score =
AVERAGE ( fact_lineup_performance[two_way_balance_score] )
```

---

## 2. Mesures "best" (KPI)

```dax
Best Net Rating =
MAX ( fact_lineup_performance[net_rating] )
```

```dax
Best Lineup Impact Score =
MAX ( fact_lineup_performance[lineup_impact_score] )
```

```dax
Best Chemistry Score =
MAX ( fact_lineup_performance[chemistry_score] )
```

```dax
Best Underused Score =
MAX ( fact_lineup_performance[underused_score] )
```

```dax
Best Team Rotation Score =
MAXX (
    VALUES ( dim_team[team_id] ),
    [Average Lineup Impact Score]
)
```

---

## 3. Comptages conditionnels

```dax
Reliable Lineups Count =
CALCULATE (
    [Lineups Count],
    fact_lineup_performance[sample_reliability_flag] = "Reliable Sample"
)
```

```dax
Underused Lineups Count =
CALCULATE (
    [Lineups Count],
    fact_lineup_performance[lineup_category] = "Underused Gem"
)
```

```dax
Elite Lineups Count =
CALCULATE (
    [Lineups Count],
    fact_lineup_performance[lineup_category] = "Elite Lineup"
)
```

```dax
Lineup Category Count =
CALCULATE (
    [Lineups Count],
    ALLEXCEPT ( fact_lineup_performance, fact_lineup_performance[lineup_category] )
)
```

---

## 4. Mesures de classement (ranking)

```dax
Rank Lineup Impact =
RANKX (
    ALLSELECTED ( dim_lineup[group_name] ),
    [Average Lineup Impact Score],
    ,
    DESC,
    DENSE
)
```

```dax
Rank Chemistry =
RANKX (
    ALLSELECTED ( dim_lineup[group_name] ),
    [Average Chemistry Score],
    ,
    DESC,
    DENSE
)
```

```dax
Rank Underused =
RANKX (
    ALLSELECTED ( dim_lineup[group_name] ),
    CALCULATE ( MAX ( fact_lineup_performance[underused_score] ) ),
    ,
    DESC,
    DENSE
)
```

```dax
Rank Team Rotation =
RANKX (
    ALLSELECTED ( dim_team[team_name] ),
    [Average Lineup Impact Score],
    ,
    DESC,
    DENSE
)
```

---

## 5. Mesures dynamiques (libelles des slicers)

```dax
Selected Season =
SELECTEDVALUE ( dim_season[season_label], "Toutes saisons" )
```

```dax
Selected Team =
SELECTEDVALUE ( dim_team[team_name], "Toutes equipes" )
```

```dax
Selected Group Quantity =
SELECTEDVALUE ( fact_lineup_performance[group_quantity], "Toutes tailles" )
```

---

## 6. Benchmarks pour le quadrant Offensif/Defensif

Les benchmarks utilisent `ALLSELECTED` pour rester stables quand l'utilisateur
clique sur un point du scatter (la ligne mediane ne bouge pas).

```dax
Offensive Rating Benchmark =
CALCULATE (
    AVERAGE ( fact_lineup_performance[off_rating] ),
    ALLSELECTED ( fact_lineup_performance )
)
```

```dax
Defensive Rating Benchmark =
CALCULATE (
    AVERAGE ( fact_lineup_performance[def_rating] ),
    ALLSELECTED ( fact_lineup_performance )
)
```

```dax
Net Rating Benchmark =
CALCULATE (
    AVERAGE ( fact_lineup_performance[net_rating] ),
    ALLSELECTED ( fact_lineup_performance )
)
```

---

## 7. Mesures de storytelling (page Insights)

```dax
Best Lineup Label =
VAR TopLineup =
    TOPN ( 1, ALLSELECTED ( dim_lineup[group_name] ), [Average Lineup Impact Score], DESC )
RETURN
    CONCATENATEX ( TopLineup, dim_lineup[group_name], ", " )
```

```dax
Best Underused Label =
VAR TopUnderused =
    TOPN (
        1,
        ALLSELECTED ( dim_lineup[group_name] ),
        CALCULATE ( MAX ( fact_lineup_performance[underused_score] ) ),
        DESC
    )
RETURN
    CONCATENATEX ( TopUnderused, dim_lineup[group_name], ", " )
```

```dax
Rotation Concentration =
-- Part des minutes jouees par les lineups "Reliable Sample".
DIVIDE (
    CALCULATE (
        [Total Minutes],
        fact_lineup_performance[sample_reliability_flag] = "Reliable Sample"
    ),
    [Total Minutes]
)
```

---

## 8. Mesures de mise en forme conditionnelle

```dax
Net Rating Color =
SWITCH (
    TRUE (),
    [Average Net Rating] > 5, "#22C55E",
    [Average Net Rating] < -5, "#EF4444",
    "#F97316"
)
```

```dax
Impact KPI Color =
IF ( [Average Lineup Impact Score] >= 60, "#22C55E", "#F97316" )
```

---

## Notes d'implementation

- Les scores (impact, chemistry, underused, stability, two-way) sont deja
  normalises 0-100 cote Python ; en DAX on se contente d'`AVERAGE` / `MAX`.
- Pour les visuels "Top N", utiliser le filtre visuel Top N de Power BI sur la
  mesure correspondante plutot que des mesures supplementaires.
- `Rotation Concentration` et `Net Rating Color` sont a formater en pourcentage
  / couleur hexadecimale (mise en forme conditionnelle "par champ").
