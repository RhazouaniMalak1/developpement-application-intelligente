# Choix du modèle — DelivAI sur Olist

19 décembre 2026. Le jeu d'expédition Kaggle n'est plus celui de l'entraînement. La table est `data/livraisons.csv`, 96 470 commandes Olist.

## Protocole

Découpage chronologique. Le test garde les 20 % d'achats les plus récents. La validation est la fin du bloc d'entraînement. Le modèle et le seuil sont choisis sur la validation, métrique F1. Le test est lu ensuite.

Les modèles, sauf la baseline, utilisent `class_weight="balanced"`, parce que le retard ne concerne qu'environ 6,8 % des commandes.

## Modèle retenu

**Décision du 27 décembre 2026.** Conserver la régression logistique
équilibrée à 11 variables, avec `C=0.1` et un seuil de 0,6. En réentraînant
les quatre configurations avec les seules échéances passées, elle obtient
le meilleur F1 sur la période de validation suivante (0,2359). Les deux
variantes Optuna y produisent davantage de fausses alertes par alerte émise.
Cette comparaison porte sur des configurations réentraînées.

Le modèle existant dans `models/` reste inchangé. Les scores ci-dessous
ont été reproduits sur ses 15 435 commandes de validation et 19 294 de test
selon le protocole initial. Ces données ont déjà été examinées. Il faudra
une période indépendante pour confirmer la performance future. Une alerte
sert à prioriser une vérification humaine.

Pour vérifier la cohérence de l’API avec le paquet Python sur une commande
avec alerte et une sans alerte, exécuter
`python -m pytest -q tests/test_api.py::test_modele_servi_api_et_python`.

La régression logistique équilibrée (`C = 0,1`) a le meilleur F1 de validation : **0,2545**, au seuil **0,6**.

Sur cette validation : précision 0,1697, rappel 0,5087, exactitude 0,8008.

## Test, lu après le choix

| Exactitude | Précision | Rappel | F1 | F1-macro |
| ---: | ---: | ---: | ---: | ---: |
| 0,7281 | 0,0626 | 0,4852 | 0,1108 | 0,4752 |

Ces chiffres n'ont pas servi au choix. Le score brut de la logistique équilibrée n'est pas une probabilité calibrée. La précision de test, 0,063, est affichée sur le tableau de bord.

## Essai complémentaire du 26 décembre 2026

Depuis `projet`, lancer `python -m delivai.compare`. Le script réentraîne
les variantes et sélectionne le seuil qui maximise le F1 de validation
parmi les scores observés. Les résultats et le candidat sont dans
`build/candidate/`. Les fichiers servis restent dans `models/`.

| Variante | F1 de validation |
| --- | ---: |
| Régression logistique, seuil 0,634 | 0,2588 |
| Régression logistique, variables numériques transformées par log(1+x) | 0,2571 |
| Boosting limité à huit feuilles | 0,2526 |
| Même boosting avec pondération des classes | 0,2495 |

Le seuil 0,634 améliore le F1 sur deux des quatre quarts chronologiques
de validation. Sur le test déjà connu, son F1 atteint 0,1076, sa précision
0,0625 et son rappel 0,3872. Nous gardons le seuil 0,6 pour préserver le rappel.
Une nouvelle période de données sera nécessaire pour une évaluation indépendante.

## Limite

Le F1 de test est plus bas que celui de validation parce que la période récente a moins de retards : environ 7,6 % sur l'entraînement et 3,5 % sur le test. Le tableau de bord lit ces deux taux dans `data/livraisons.csv`, et la précision dans `models/model_info.json`. Ce résultat ne se compare pas au F1-macro obtenu auparavant sur le jeu d'expédition, qui n'avait pas de date et où le retard était majoritaire.

## Variables Olist supplémentaires (27 décembre 2026)

Depuis projet, exécuter `python -m delivai.features`. Le premier lancement
télécharge huit tables dans `build/olist/`. La comparaison vérifie que les
commandes correspondent au CSV du projet. Les sorties locales sont
`build/olist_features.csv` (même ordre que le CSV) et
`build/validation_features.json`. Seule la validation sert à la comparaison.

| Variables ajoutées | Précision | Rappel | F1 |
| --- | ---: | ---: | ---: |
| Aucune | 0,1697 | 0,5087 | 0,2545 |
| Distance, colis et calendrier | 0,2152 | 0,3178 | 0,2567 |
| Historique | 0,1239 | 0,7112 | 0,2110 |
| Toutes | 0,1215 | 0,6221 | 0,2032 |

La distance à vol d’oiseau utilise les coordonnées médianes des préfixes
postaux du client et du vendeur principal. Les historiques par vendeur et
par paire d’États évoluent pendant la validation. Seules les commandes du
jeu livré dont la journée promise est terminée avant l’achat sont comptées.
Les délais moyens sont ceux promis. Les taux sont lissés avec un retard
pour quinze commandes fictives. La sélection des seules commandes finalement
livrées reste un biais rétrospectif. Une mise en service demanderait les
données supplémentaires à la commande et un historique actualisé.

## Comparaison des méthodes de boosting (27 décembre 2026)

Dans l’environnement du projet, lancer `python -m pip install -r requirements-boost.txt`
puis `python -m delivai.boost`. Le script reconstruit les variables Olist et
écrit les douze résultats dans `build/validation_boost.csv`. Il utilise le même
encodage indicateur, des classes équilibrées par pondération et un seuil
maximisant le F1 sur les scores observés en validation. Les trois méthodes
de boosting utilisent 150 arbres, une profondeur maximale de 6 et un taux
d’apprentissage de 0,06. Aucun modèle servi ne change.

| F1 de validation | 11 variables | 17 avec colis et calendrier | 23 avec historique |
| --- | ---: | ---: | ---: |
| Régression logistique | 0,2588 | 0,2585 | 0,2441 |
| CatBoost | 0,2513 | 0,2396 | 0,2326 |
| XGBoost | 0,2514 | 0,2278 | 0,2002 |
| LightGBM | 0,2560 | 0,2332 | 0,1993 |

La logistique à 17 variables atteint la meilleure précision moyenne sur
les seuils (AP de 0,1770). À son seuil retenu, elle détecte 31,78 % des
retards contre 43,31 % pour la logistique à 11 variables. Ces chiffres
servent à explorer les variantes, les seuils étant choisis sur cette même période.

## Déséquilibre des classes (27 décembre 2026)

Après installation de `requirements-boost.txt`, lancer `python -m delivai.imbalance`.
Les 16 résultats figurent dans `build/validation_imbalance.csv`. Sur les 11 variables
initiales, chaque modèle utilise quatre pondérations (1, 3, 6, équilibrée) et quatre
variantes sans pondération avec sous-échantillonnage aléatoire ou SMOTENC
(un retard pour quatre ou deux livraisons à temps). Seul le bloc d’entraînement
est rééchantillonné. Le seuil maximise le F1 sur la validation chronologique.

| Meilleur F1 de validation par méthode | Logistique | LightGBM |
| --- | ---: | ---: |
| Sans pondération ni rééchantillonnage | 0,2548 | 0,2494 |
| Poids 6 pour un retard | 0,2598 | 0,2561 |
| Sous-échantillonnage | 0,2541 | 0,2462 |
| SMOTENC | 0,2428 | 0,2166 |

En logistique, le poids 6 et le seuil 0,4489 donnent un rappel de 0,4835 et
une précision de 0,1776. Avec les poids équilibrés et le seuil optimisé, ces
mesures étaient de 0,4331 et 0,1846. L’écart de F1 de 0,0010 sur cette seule
période reste à vérifier sur plusieurs fenêtres chronologiques.

## Recherche Optuna et validation temporelle (27 décembre 2026)

Installer `requirements-boost.txt` puis lancer `python -m delivai.tune`.
Les essais et paramètres retenus sont dans `build/optuna/`. La recherche
utilise 15 essais par modèle et trois fenêtres successives à entraînement
croissant. Un même seuil parmi 0,01 à 0,99 maximise la moyenne des trois F1.
Chaque apprentissage exclut les commandes dont le jour promis est encore
en cours ou à venir au début de la fenêtre suivante. Cette règle modifie
aussi le score de référence par rapport aux expériences précédentes.

| Configuration réentraînée | F1 moyen des fenêtres | F1 validation ultérieure |
| --- | ---: | ---: |
| Logistique équilibrée, seuil 0,60 | 0,2407 | 0,2359 |
| Logistique poids 6, seuil 0,4489 | 0,1296 | 0,2266 |
| Logistique Optuna, seuil 0,38 | 0,2573 | 0,1490 |
| LightGBM Optuna, seuil 0,23 | 0,2573 | 0,1464 |

La validation ultérieure, déjà consultée lors des expériences précédentes,
reste hors de la recherche Optuna. Les deux seuils optimisés donnent une
précision proche de 8 % sur cette période. Conserver le modèle servi.

## Import des comparaisons dans MLflow

Depuis le dossier projet, exécuter `python -m delivai.import_results` après
les modules `features`, `boost`, `imbalance` et `tune`. Les fichiers locaux de
`build/` alimentent cinq expériences distinctes dans `mlflow.db`. Les entrées
portent le tag `source=imported_metrics`. Leur date est celle de l’import.
Les modèles entraînés ne sont pas inclus. Un résultat identique déjà enregistré
et terminé est ignoré lors du prochain import.

Dans `delivai-64-validation`, sélectionner les quatre exécutions puis comparer
`mean_f1` (moyenne sur les trois fenêtres) et `f1` (période suivante).
Les essais de recherche figurent dans `delivai-64-optuna`. Les étapes 6.1 à
6.3 ont leurs propres expériences car leur protocole de validation diffère.
