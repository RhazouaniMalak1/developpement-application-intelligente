# TP10 · Évaluer et expliquer les alertes de MaintAI

**Groupe :** G1 ·  **Membres :** Hiba Hamdaoui ·  **Date :** 30/12/2026 19:00

## 1. Mise en place

Placer `evaluation.py` et `explain.py` dans le paquet `maintai` du projet de départ. L’évaluation utilise le modèle entraîné et le jeu de données configurés dans le projet.

```powershell
python -m maintai.evaluation --cout-panne 10000 --cout-alerte 1500
python -m maintai.explain --temperature 72.5 --vibration 6.1 --charge 85 --heures 15000
```

## 2. Choisir le seuil par le coût

Une probabilité supérieure ou égale au seuil déclenche une alerte. Le balayage compare les seuils de 0,05 à 0,95 à partir de leurs matrices de confusion. Le rappel mesure la part de pannes détectées et la précision la part d’alertes correspondant à une panne. Le coût additionne 10 000 DH par panne ratée et 1 500 DH par fausse alerte.

Les trois comptes rendus de référence publient les mêmes résultats sur 1 000 relevés.

| Critère | Seuil | Rappel | Précision | F1 | Coût |
| --- | ---: | ---: | ---: | ---: | ---: |
| Seuil initial | 0,30 | 0,750 | 0,622 | 0,680 | 433 000 DH |
| F1 maximal | 0,35 | 0,721 | 0,649 | 0,683 | 459 500 DH |
| Coût minimal | 0,15 | 0,875 | 0,500 | 0,636 | 348 500 DH |

[Rapport de Malak](../TP10_malak_rhazouani/COMPTE_RENDU.md) · [Rapport d’Aya](../TP10_Najim_Aya/COMPTE_RENDU.md) · [Rapport d’Imane](../TP10_Imane_Mekkaoui/COMPTE_RENDU.md)

Le seuil à 0,15 économise 84 500 DH pour 1 000 relevés par rapport au seuil initial, avec davantage d’inspections à prévoir. Le seuil théorique est d’environ 0,130 pour des probabilités calibrées et les mêmes coûts. L’[ADR 009](adr/009-seuil-par-le-cout.md) consigne ce choix.

## 3. Expliquer le modèle

- Les coefficients standardisés indiquent le sens et l’amplitude de l’effet d’un écart-type sur le logit, à variables restantes constantes.
- La permutation mesure la baisse de précision moyenne lorsque les valeurs d’une variable sont mélangées sur le jeu d’évaluation.
- Pour un relevé, chaque contribution locale multiplie le coefficient par la valeur standardisée. L’interception et la somme des contributions reconstituent le logit avant arrondi. La sigmoïde convertit ce logit en probabilité.

Les rapports de référence placent la vibration en tête des comparaisons. Les contributions peuvent changer de signe selon la position du relevé par rapport à la moyenne. La [fiche du modèle](009-model_card.md) décrit les données et les limites d’usage.

## 4. Vérifier le comportement et préparer la livraison

Sur de petites données construites pour le test, j’ai vérifié les quatre compteurs de la matrice, le déclenchement au seuil exact et le départage en faveur du seuil le plus élevé à coût égal. La probabilité reconstruite à partir des contributions correspond à `predict_proba` à quatre décimales sur un pipeline entraîné pour ce contrôle.

| Niveau | Vérification |
| --- | --- |
| Données | Contrôler les colonnes, les bornes des entrées et le découpage stratifié. |
| Évaluation | Vérifier les quatre compteurs, le cas de probabilité égale au seuil et le départage des coûts égaux. |
| Explications | Comparer la probabilité reconstruite à `predict_proba` et vérifier la variation attendue sur des relevés comparables. |
| API et interface | Intégrer l’explication à la route prévue par le projet et vérifier les réponses avec et sans modèle chargé. |
| Livraison | Exécuter la suite complète et renseigner le seuil retenu dans la configuration du projet avant tout marquage de version. |

## 5. Questions de compréhension

1. **Pourquoi regarder plusieurs métriques ?** Une forte proportion de relevés sans panne peut donner une exactitude élevée à une règle qui laisse toutes les pannes passer. Le rappel expose ce problème.
2. **Pourquoi le seuil de coût peut-il différer du meilleur F1 ?** Le F1 combine précision et rappel. La fonction de coût attribue des montants distincts aux deux erreurs et dépend des conditions de l’atelier.
3. **Pourquoi conserver les deux explications globales ?** Le coefficient décrit l’effet dans le modèle. La permutation estime la dépendance des performances à la variable sur le jeu testé.
4. **Pourquoi réévaluer sur de nouvelles données ?** Un seuil choisi sur un jeu spécifique peut profiter de fluctuations de ce jeu. Une évaluation indépendante aide à confirmer l’économie estimée.

## 6. Rendu et limites

Les mesures du tableau sont celles des références citées. Le modèle et le jeu de données de départ du TP10 sont nécessaires pour reproduire les 1 000 prédictions. Branche, CI et version à renseigner après exécution dans le projet de départ.
