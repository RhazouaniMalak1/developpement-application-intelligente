# Comparaison des modèles

Le protocole est dans `protocole.md`. Il a été écrit avant ces scores.

Découpage stratifié, graine 42 : 7 039 lignes d'entraînement, 1 760 de validation, 2 200 de test. Le taux de retard est 59,7 % dans les trois blocs.

Le seuil de chaque modèle est choisi sur la validation, pour le F1-macro.

| Modèle | Seuil | F1-macro validation | Rappel validation | Précision validation |
| --- | ---: | ---: | ---: | ---: |
| baseline | 0,7 | 0,374 | 1,000 | 0,597 |
| régression logistique | 0,6 | 0,649 | 0,505 | 0,845 |
| logistique équilibrée, C = 0,1 | 0,5 | 0,645 | 0,508 | 0,834 |
| forêt aléatoire | 0,5 | 0,677 | 0,547 | 0,861 |
| histogram gradient boosting | 0,6 | 0,674 | 0,494 | 0,932 |
| XGBoost | 0,5 | 0,677 | 0,497 | 0,934 |
| LightGBM | 0,5 | 0,677 | 0,530 | 0,883 |

LightGBM obtient 0,6772 et la forêt 0,6765. L'écart est 0,0007, sous le gain minimal de 0,02. La forêt reste le modèle retenu, au seuil 0,5.

La régression logistique équilibrée, qui était le modèle local sur Olist, reste sous la forêt sur ce jeu.

Contrôles sur la validation, forêt aléatoire :

- sans `Gender` : F1-macro 0,679, seuil 0,6 ;
- sans la note et sans les appels : F1-macro 0,677, seuil 0,5.

Retirer la note et les appels ne fait pas baisser le score. Retirer le genre non plus. Ces contrôles ne changent pas le modèle retenu, parce que la règle ne les avait pas mis dans la liste de choix.

## Test, lu après le choix

| Modèle | Seuil | F1-macro | Précision | Rappel | ROC-AUC |
| --- | ---: | ---: | ---: | ---: | ---: |
| forêt retenue | 0,5 | 0,679 | 0,881 | 0,535 | 0,743 |
| LightGBM | 0,5 | 0,680 | 0,895 | 0,526 | 0,745 |
| XGBoost | 0,5 | 0,678 | 0,954 | 0,490 | 0,749 |
| histogram gradient boosting | 0,6 | 0,680 | 0,952 | 0,494 | 0,740 |
| logistique | 0,6 | 0,647 | 0,848 | 0,500 | 0,718 |

Le test ne sert pas à remplacer la forêt. LightGBM y est à 0,680, encore loin d'un écart de 0,02.

Graphique : `plots/f1_macro_validation.png`.
