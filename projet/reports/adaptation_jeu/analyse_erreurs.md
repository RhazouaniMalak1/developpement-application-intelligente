# Erreurs de la forêt retenue

Test : 2 200 lignes, seuil 0,5, choisi sur la validation.

| Cas | Nombre |
| --- | ---: |
| Vrais négatifs | 792 |
| Faux positifs | 95 |
| Faux négatifs | 611 |
| Vrais positifs | 702 |

La précision est 0,881. Le rappel est 0,535. Sur 1 313 retards du test, 611 ne sont pas signalés. Les fausses alertes sont peu nombreuses : 95.

| Cas | Poids médian | Remise médiane | Coût médian |
| --- | ---: | ---: | ---: |
| Vrai positif | 2 108 g | 29 | 198 |
| Faux négatif | 4 637 g | 6 | 223 |
| Faux positif | 4 024 g | 5 | 241 |
| Vrai négatif | 4 795 g | 6 | 220 |

Les retards repérés sont des colis plus légers, avec une remise plus forte. Les retards manqués ressemblent aux colis à l'heure : poids autour de 4,6 kg, remise faible. Le modèle suit surtout le poids et la remise. Il laisse passer les retards des colis lourds peu remisés.

La note client moyenne est proche de 3 dans les quatre cas. Les appels aussi, autour de 4. Ces deux champs ne séparent pas les erreurs.

Le détail par entrepôt, mode, importance et genre est dans `erreurs_decoupes.csv`.
