# ADR 009 · Seuil d’alerte fondé sur le coût

**Hiba Hamdaoui**

## Contexte

Une panne ratée représente une perte estimée à 10 000 DH et une fausse alerte mobilise 1 500 DH d’inspection. Le seuil d’alerte détermine combien de fois chaque situation se produit.

## Options

Sur les 1 000 relevés de référence, le seuil initial de 0,30 coûte 433 000 DH. Le meilleur F1 est atteint à 0,35 et coûte 459 500 DH. L’option à 0,15 a le coût le plus faible de la grille avec 348 500 DH. [Compte rendu et sources](../compte_rendu.md)

## Décision

Retenir 0,15 pour le scénario de coût étudié. Avant une mise en service, confirmer les scores sur un jeu indépendant et vérifier que le volume d’inspections est compatible avec la capacité de l’atelier.

## Conséquences

Dans l’essai de référence, les pannes ratées passent de 34 à 17 et les alertes de 164 à 238. Refaire le balayage si les coûts, le modèle ou la fréquence des pannes changent.
