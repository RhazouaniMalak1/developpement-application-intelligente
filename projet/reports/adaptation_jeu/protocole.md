# Protocole adapté au jeu d'expédition

19 décembre 2026. Règle écrite avant les scores des modèles.

Le projet local a été évalué dans le temps, parce qu'Olist a une date d'achat et une date d'arrivée. Ce jeu n'a aucune date. Le découpage chronologique, les fenêtres d'entraînement, la dérive mensuelle et l'audit du délai promis ne sont pas transposés. Les inventer serait faux.

## Données

Fichier de cette étude : `data/expeditions_kaggle.csv`, 10 999 lignes, cible `Reached.on.Time_Y.N`. Le projet utilise désormais `data/livraisons.csv` (Olist). La valeur 1 signifie que le colis n'est pas arrivé à l'heure. Source publique du jeu E-Commerce Shipping Data. Copie téléchargée depuis un miroir GitHub du fichier d'entraînement, puis contrôlée : 10 999 identifiants uniques, aucune valeur manquante.

`ID` est exclu. Les autres colonnes sont les entrées.

## Découpage

Graine 42. Tirage stratifié sur la cible.

- Test : 20 % des lignes, tenu à l'écart jusqu'après le choix.
- Validation : 20 % du reste.
- Entraînement : le reste.

Le prétraitement est ajusté sur l'entraînement seulement.

## Modèles fixés

- baseline : classe la plus fréquente
- régression logistique
- régression logistique équilibrée, `C = 0,1`, comme le modèle local
- forêt aléatoire du projet GitHub : 200 arbres, profondeur 10
- histogram gradient boosting du projet GitHub : profondeur 6
- XGBoost et LightGBM, paramètres fixes, sans recherche

Pour chaque modèle, le seuil est choisi sur la validation seulement, dans la grille 0,2 à 0,7. On maximise le F1-macro, puis le rappel de la classe 1, puis le seuil le plus haut.

## Règle de choix

La référence est la forêt aléatoire du projet GitHub, avec son seuil choisi sur la validation.

Un autre modèle ne la remplace que si son F1-macro de validation gagne au moins 0,02.

Le test est lu une fois, après ce choix. Il ne sert pas à changer de modèle ni de seuil.

## Contrôles adaptés

Deux contrôles sont mesurés sur la validation, sans choisir sur le test :

- sans `Gender`, parce que l'étude GitHub signale cette colonne ;
- sans `Customer_rating` et sans `Customer_care_calls`, parce que le fichier ne dit pas à quel moment ces deux champs ont été enregistrés.

## Hors périmètre

Pas de mois, pas de date promise, pas d'État brésilien, pas de tables Olist. Ces analyses du projet local restent sans objet sur ce jeu.
