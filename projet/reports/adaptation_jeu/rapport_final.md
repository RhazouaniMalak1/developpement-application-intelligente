# Adaptation au jeu Olist

19 décembre 2026. Le projet local `projet` n'a pas été modifié. L'étude servie est dans `projet_github`.

## Protocole réellement servi

Le modèle servi utilise `data/livraisons.csv` : 96 470 commandes Olist. La cible `retard` vaut 1 quand le jour de livraison est après le jour promis. La date d'achat sert au découpage. Elle n'est pas une variable du modèle. La date réelle de livraison sert seulement à construire la cible.

Le découpage est chronologique. Le test garde les 20 % d'achats les plus récents. La validation est la fin du bloc d'entraînement. Le modèle et le seuil sont choisis sur la validation, avec la métrique F1. Le test est lu ensuite.

Le modèle retenu est la régression logistique équilibrée (`C = 0,1`), seuil **0,6**. Sur la validation : F1 0,2545, précision 0,1697, rappel 0,5087, exactitude 0,8008.

## Test, lu après le choix

| Exactitude | Précision | Rappel | F1 | F1-macro |
| ---: | ---: | ---: | ---: | ---: |
| 0,7281 | 0,0626 | 0,4852 | 0,1108 | 0,4752 |

Ces chiffres sont ceux de `docs/choix-modele.md` et de `models/model_info.json`. Le score brut n'est pas une probabilité calibrée. La précision de test 0,063 signifie que la plupart des alertes de cette période n'étaient pas de vrais retards.

Le taux de retard passe d'environ 7,6 % sur la période d'entraînement à environ 3,5 % sur la période de test. Le F1 de test est plus bas que celui de validation pour cette raison. Ce résultat ne se compare pas au F1-macro de l'ancien jeu d'expédition.

## Étude archivée, autre jeu

Les fichiers `protocole.md`, `audit.md`, `comparaison.md` et `analyse_erreurs.md` décrivent l'ancien jeu, archivé dans `data/expeditions_kaggle.csv` : 10 999 expéditions, cible `Reached.on.Time_Y.N`, 59,7 % de retards. Ce jeu n'a pas de date. Cette étude utilisait un découpage stratifié. Elle ne décrit pas le modèle servi.

Sur cet ancien jeu, la forêt aléatoire avait été retenue, seuil 0,5, F1-macro de test 0,679. Ce score appartient à l'étude archivée. Il ne remplace pas les scores Olist ci-dessus.

## Fichiers

- Protocole servi : `docs/choix-modele.md`
- Étude archivée : `protocole.md`, `audit.md`, `comparaison.md`, `analyse_erreurs.md`
- Script de l'étude archivée : `data/etude_jeu.py`
