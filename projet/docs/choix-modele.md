# Choix du modèle — DelivAI (Prédiction de retard de livraison)

## Résultats sur le jeu de test (20 % stratifié, graine 42)

| Modèle | Accuracy | Recall (classe 1) | Precision (classe 1) | F1 (classe 1) | F1-macro |
| --- | --- | --- | --- | --- | --- |
| baseline (`most_frequent`) | 0.5968 | 1.0000 | 0.5968 | 0.7475 | 0.3738 |
| `logreg` | 0.6373 | 0.6710 | 0.7065 | 0.6883 | 0.6273 |
| `random_forest` | 0.6750 | 0.5209 | 0.8883 | 0.6567 | **0.6741** |
| `hist_gradient_boosting` | 0.6591 | 0.5621 | 0.8083 | 0.6631 | 0.6590 |

## Modèle retenu et écart avec la baseline
- **Modèle retenu :** `random_forest` (`n_estimators=200`, `max_depth=10`).
- **Écart avec la baseline :** sur la métrique principale (`f1_macro`), il obtient **0.6741** contre **0.3738** pour la baseline, soit un gain de **+0.3003**.
- **Justification :** La baseline prédit toujours « en retard » (rappel artificiel de 1.0000, mais 0 % de détection des livraisons à l'heure). `random_forest` obtient le meilleur compromis global (`f1_macro = 0.6741`, meilleure `accuracy = 0.6750`, et très forte `precision = 0.8883` : quand il prédit un retard, il a raison dans près de 89 % des cas).

## Critère d'acceptation
- Critère fixé en section 5 : `f1_macro >= 0.65`.
- **Statut : Atteint** (`0.6741 >= 0.65`).

## Limites et pistes d'amélioration
1. Le rappel de `random_forest` reste modéré (`0.5209`) avec le seuil par défaut (`0.5`) : près de la moitié des retards ne sont pas signalés. L'ajustement du seuil de décision (ex. `0.35` ou `class_weight="balanced"`, suivi dans MLflow) permettra d'augmenter le rappel selon la tolérance aux fausses alertes.
2. Le dataset ne contient pas de variable temporelle (date de commande) ni de données externes (météo, trafic), ce qui limite le plafond de performance (~67-68 %).
3. La colonne `Gender` est présente dans les données d'origine : il faudra vérifier qu'elle n'introduit pas de biais discriminatoire (ou envisager son retrait).