# Methodologie des metriques

Toutes les metriques derivees sont calculees en Python
(`src/analytics/`). Sauf mention contraire, elles sont normalisees sur une
echelle **0-100 par cohorte** : une cohorte = (saison, type de saison, taille de
groupe). Cela garantit qu'un duo est compare a d'autres duos et une lineup de 5
a d'autres lineups de 5.

La normalisation utilise un min-max par cohorte ; une serie constante est
ramenee a 50 pour ne pas dominer les melanges.

---

## 1. Lineup Impact Score

Classe les lineups performantes tout en penalisant les petits echantillons.

```
minutes_weight       = ln(1 + minutes)
lineup_impact_raw    = net_rating * minutes_weight
lineup_impact_score  = normalisation_0_100(lineup_impact_raw)   # par cohorte
```

Le poids logarithmique evite qu'une lineup avec un Net Rating extreme sur 10
minutes domine le classement.

## 2. Stability Score

Mesure si une lineup est utilisee regulierement.

```
minutes_per_game = minutes / games_played
stability_score  = normalisation_0_100(minutes_per_game)        # par cohorte
```

## 3. Underused Score

Identifie les lineups performantes mais peu jouees.

```
n_net     = normalisation_0_1(net_rating)
n_minutes = normalisation_0_1(minutes)
raw       = n_net * (1 - n_minutes)
raw       = 0 si minutes < 30   # seuil minimal de credibilite
underused_score = normalisation_0_100(raw)                       # par cohorte
```

## 4. Two-Way Balance Score

Equilibre attaque/defense.

```
n_off      = normalisation_0_100(off_rating)
n_def_inv  = 100 - normalisation_0_100(def_rating)   # def basse = bonne defense
two_way_balance_score = (n_off + n_def_inv) / 2
```

## 5. Offensive Score

Melange pondere d'indicateurs offensifs (poids entre parentheses) :

- `off_rating` (0.40)
- `efg_pct` (0.20)
- `ts_pct` (0.20)
- `ast_ratio` (0.10)
- `pace` (0.10)

Chaque composante est normalisee 0-1 par cohorte, puis le melange est
re-normalise 0-100.

## 6. Defensive Score

Melange pondere d'indicateurs defensifs :

- `def_rating` inverse (0.45) — plus c'est bas, mieux c'est
- `dreb_pct` (0.25)
- `reb_pct` (0.15)
- `plus_minus` (0.15)

## 7. Chemistry Score

Pour mesurer l'alchimie (surtout pertinent pour duos/trios) :

```
weighted_net = net_rating * ln(1 + minutes)
blend = 0.55 * n(weighted_net) + 0.20 * n(win_pct) + 0.25 * n(plus_minus)
chemistry_score = normalisation_0_100(blend)                    # par cohorte
```

`n(...)` = normalisation 0-1 par cohorte.

## 8. Sample Reliability Flag

Qualifie la taille d'echantillon (en minutes) :

| Condition | Flag |
|---|---|
| minutes < 30 | Low Sample |
| 30 <= minutes <= 150 | Medium Sample |
| minutes > 150 | Reliable Sample |

## 9. Lineup Category

Segmentation metier basee sur les **quantiles par cohorte** (haut = q70,
bas = q30). Ordre de priorite des regles :

1. **Elite Lineup** : net_rating haut ET minutes hautes.
2. **Underused Gem** : net_rating haut ET minutes basses.
3. **High Usage / Low Impact** : minutes hautes ET net_rating bas.
4. **Offensive Firepower** : off_rating haut ET def_rating mauvais (haut).
5. **Defensive Anchor** : def_rating excellent (bas) ET off_rating non eleve.
6. **Balanced Lineup** : tous les autres cas.

---

## Limites methodologiques

- Les scores sont **relatifs** a la cohorte chargee : ajouter une saison peut
  decaler les classements.
- `TeamDashLineups` agrege les performances de la lineup, pas la contribution
  individuelle isolee : la "chemistry" est une approximation, pas une mesure
  causale.
- Les seuils (30 min, q30/q70, poids des melanges) sont des choix metiers
  documentes et centralises dans `src/config.py` (`AnalyticsThresholds`).
- Les petits echantillons restent bruites malgre le poids logarithmique ;
  filtrer sur `sample_reliability_flag` pour les analyses serieuses.
