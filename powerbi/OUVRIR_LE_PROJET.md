# Ouvrir le projet Power BI genere

Ce dossier contient un **Power BI Project (.pbip)** genere par code (format
texte PBIR), pas un `.pbix` binaire compile. Un `.pbix` ne peut pas etre
produit par un script : c'est un conteneur binaire assemble par le moteur
interne de Power BI Desktop. Le `.pbip` est le format texte equivalent que
Power BI Desktop lui-meme utilise pour "Enregistrer sous > Power BI project" —
il s'ouvre exactement comme un `.pbix` et peut ensuite etre reconverti en
`.pbix` depuis Desktop (`Fichier > Enregistrer sous`) si besoin.

## Comment l'ouvrir

1. Installer [Power BI Desktop](https://www.microsoft.com/store/productId/9NTXR16HNW1T)
   (Microsoft Store, gratuit).
2. Dans Desktop : **Fichier > Options et parametres > Options > Fonctionnalites
   en avant-premiere**, cocher **"Store reports using enhanced metadata format
   (PBIR)"**, puis redemarrer Desktop. Le rapport est ecrit dans ce format.
3. Double-cliquer sur `NBA_Lineup_Dashboard.pbip`.
4. Au premier chargement, Power BI Desktop importe les CSV depuis
   `data/exports_powerbi/` (chemins absolus, propres a cette machine) et
   construit le modele. Si tu as deplace le projet, corrige les chemins via
   **Transformer les donnees > Editeur Power Query** (Source de chaque requete).

Si le fichier refuse de s'ouvrir, note le message d'erreur exact (Power BI
Desktop precise le fichier fautif). Je n'ai pas pu tester l'ouverture
moi-meme (impossible de piloter Power BI Desktop depuis cet environnement) ;
chaque fichier JSON a neanmoins ete valide contre les schemas JSON officiels
publies par Microsoft (`developer.microsoft.com/json-schemas/fabric/...`)
avant livraison. C'est la vraie boucle de verification : si Desktop signale
une erreur, elle m'aidera a corriger le fichier precis.

## Ce qui est deja construit et fonctionnel

- **Modele semantique** : `dim_team`, `dim_player`, `dim_season`,
  `dim_lineup`, `fact_lineup_performance`, `vw_player_chemistry_edges`,
  `vw_player_chemistry_nodes`, relations en etoile, colonnes techniques
  masquees, `dim_season` triee par `start_year`.
- **37 mesures DAX** dans une table `_Measures` dediee (dossiers d'affichage :
  Base, KPI Best, Comptages conditionnels, Classement, Benchmarks,
  Storytelling, Mise en forme conditionnelle).
- **13 pages de rapport** :
  - Les 9 pages metier (Executive Overview -> Insights & Recommendations).
  - **Definitions & Metrics Glossary** : page dediee avec les 9 metriques
    calculees, definitions courtes reprises de `docs/methodology.md`.
  - **Lineup Detail** et **Team Detail** : pages de **drillthrough** (clic
    droit sur une lineup ou une equipe dans n'importe quel visuel > Explorer
    en detail). Masquees de la barre d'onglets en mode lecture.
  - **Tooltip Detail** : page utilisable comme info-bulle personnalisee
    (320x240, format compact off/def/net rating, ts_pct, minutes, fiabilite
    d'echantillon). Masquee de la barre d'onglets.
- **Barre de navigation par boutons** identique sur les 12 pages visibles
  (Overview / Explorer / Duos / Trios & 5 / Underused / Off-Def / Rotation /
  Network / Insights / Glossary), pleine largeur, navigation directe de page
  a page (pas besoin de bookmarks pour cette partie).
- **~90 visuels natifs** (cartes, barres, nuages de points, tables, matrices,
  segments, textboxes).

## Ce qui reste a faire a la main dans Desktop (rapide, sans risque)

Ces reglages sont soit des manipulations interactives que le format fichier
ne peut pas exprimer de maniere fiable, soit des visuels externes a
telecharger :

1. **Theme sombre NBA** (2 min) : `Affichage > Themes > Parcourir les themes`,
   choisir `powerbi/theme/nba_dark_theme.json`. Une variante claire existe en
   `powerbi/theme/nba_light_theme.json`.
2. **Info-bulle personnalisee sur les visuels de lineups** (10 sec/visuel) :
   selectionner un visuel (ex. le scatter de la page Executive Overview),
   volet Format > General > Info-bulles > Type = *Page de rapport*,
   Page = **Tooltip Detail**. La page tooltip existe deja et est prete a
   l'emploi ; il ne manque que ce lien par visuel (Power BI ne permet pas de
   le fixer de maniere fiable hors de l'application).
3. **Verifier le drillthrough** : la page **Lineup Detail** est configuree
   pour se declencher sur `dim_lineup[group_name]`, **Team Detail** sur
   `dim_team[team_name]`. Fais un clic droit sur une lineup dans un visuel
   pour confirmer que "Explorer en detail" fonctionne. Si Desktop affiche un
   message sur le filtre de drillthrough au premier chargement, ouvre le
   champ manquant dans le volet Filtres de la page concernee (cela re-lie le
   champ en un clic si le filtre s'est charge sans etre reconnu).
4. **Visuels AppSource** : Force-Directed Graph (page Player Chemistry
   Network) et Radar chart (page Offensive vs Defensive Profile). Les tables
   sources (`vw_player_chemistry_edges` / `nodes`) sont deja en place.
5. **Decomposition Tree** (page Team Lineup Explorer).
6. **Filtres de page automatiques** (ex. forcer `group_quantity = 2` sur Duo
   Chemistry) : remplaces par des segments interactifs pour l'instant.
7. **Filtre Top N** sur les graphiques "Top 10/20" : volet Filtres du visuel
   (2 clics).
8. **Synchronisation des segments** entre pages : `Affichage > Synchroniser
   les segments`.
9. **Bookmarks** (optionnels) : la navigation principale utilise deja des
   boutons de navigation directe (pas besoin de bookmarks pour changer de
   page). Si tu veux un bookmark "Reinitialiser les filtres", c'est un bouton
   Accueil > Ajouter un signet — plus rapide a faire dans l'application qu'a
   generer par script de maniere fiable.

Aucun de ces manques ne bloque l'ouverture du fichier : ce sont des reglages
de finition une fois le rapport ouvert et fonctionnel.

## Si les CSV ont ete regeneres ailleurs

Les partitions M pointent vers des chemins absolus
(`C:\Users\olivi\Documents\repos\NBA_Lineup_Analytics_Platform\data\exports_powerbi\*.csv`).
Si tu deplaces le projet sur une autre machine, mets a jour ces chemins via
**Transformer les donnees > Editeur Power Query** (Source de chaque requete).
