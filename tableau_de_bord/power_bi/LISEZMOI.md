# Tableau de bord décisionnel Power BI

1. Générer les tables : `docker compose run --rm outils python3 -m graphsoc.etoile` (fichiers dans `resultats/etoile/`).
2. Power BI Desktop → Obtenir les données → Texte/CSV : importer les 5 fichiers (séparateur `;`, UTF-8).
3. Vue Modèle, relations 1 → * vers `fait_alertes` :

| Dimension | Clé | Colonne du fait | Remarque |
|---|---|---|---|
| dim_temps | id_temps | id_temps | |
| dim_attaque | id_attaque | id_attaque | |
| dim_gravite | id_gravite | id_gravite | |
| dim_hote | id_hote | id_source | relation active |
| dim_hote | id_hote | id_cible | relation inactive |

4. Mesures DAX :

```dax
Alertes = COUNTROWS(fait_alertes)
Alertes critiques = CALCULATE([Alertes], fait_alertes[id_gravite] = 4)
Taux de fausses alertes = DIVIDE(SUM(fait_alertes[fausse_alerte]), [Alertes])
Délai moyen de détection (s) = AVERAGE(fait_alertes[latence_ms]) / 1000
Alertes par cible = CALCULATE([Alertes], USERELATIONSHIP(dim_hote[id_hote], fait_alertes[id_cible]))
Techniques observées = DISTINCTCOUNT(dim_attaque[technique])
```

5. Visuels conseillés : 4 cartes (alertes, critiques, fausses alertes, délai), barres par famille, barres par
   source, matrice heure × technique (couverture ATT&CK), segments date et gravité.
