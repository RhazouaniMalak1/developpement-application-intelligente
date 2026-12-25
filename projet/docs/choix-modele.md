# Choix du modèle — DelivAI sur Olist

19 décembre 2026. Le jeu d'expédition Kaggle n'est plus celui de l'entraînement. La table est `data/livraisons.csv`, 96 470 commandes Olist.

## Protocole

Découpage chronologique. Le test garde les 20 % d'achats les plus récents. La validation est la fin du bloc d'entraînement. Le modèle et le seuil sont choisis sur la validation, métrique F1. Le test est lu ensuite.

Les modèles, sauf la baseline, utilisent `class_weight="balanced"`, parce que le retard ne concerne qu'environ 6,8 % des commandes.

## Modèle retenu

La régression logistique équilibrée (`C = 0,1`) a le meilleur F1 de validation : **0,2545**, au seuil **0,6**.

Sur cette validation : précision 0,1697, rappel 0,5087, exactitude 0,8008.

## Test, lu après le choix

| Exactitude | Précision | Rappel | F1 | F1-macro |
| ---: | ---: | ---: | ---: | ---: |
| 0,7281 | 0,0626 | 0,4852 | 0,1108 | 0,4752 |

Ces chiffres n'ont pas servi au choix. Le score brut de la logistique équilibrée n'est pas une probabilité calibrée. La précision de test, 0,063, est affichée sur le tableau de bord.

## Limite

Le F1 de test est plus bas que celui de validation parce que la période récente a moins de retards : environ 7,6 % sur l'entraînement et 3,5 % sur le test. Le tableau de bord lit ces deux taux dans `data/livraisons.csv`, et la précision dans `models/model_info.json`. Ce résultat ne se compare pas au F1-macro obtenu auparavant sur le jeu d'expédition, qui n'avait pas de date et où le retard était majoritaire.
