# ADR 009 : Choisir le seuil d'alerte par le coût

Date : 30/12/2026 · Auteurs : G1, Najim Aya

## Contexte

Le seuil 0,30 utilisé jusque-là favorise une précision plus élevée, mais laisse passer trop de pannes pour l'atelier. Le jeu de test contient 1 000 relevés synthétiques ; le coût d'une panne ratée est estimé à 10 000 DH et celui d'une fausse alerte à 1 500 DH.

## Options étudiées

1. Garder le seuil 0,30 : il donne un F1 de 0,680, mais coûte 433 000 DH pour 1 000 relevés et manque 34 pannes.
2. Choisir le seuil mesuré qui minimise le coût : le balayage des seuils de 0,05 à 0,95 par pas de 0,05 retient 0,15, avec 348 500 DH et 17 pannes manquées.
3. Appliquer directement le seuil théorique 0,130 : si les probabilités sont bien calibrées, l'alerte est avantageuse lorsque `p × 10 000 > (1 − p) × 1 500`, soit `p > 0,1304`. Ce seuil n'est pas une valeur du balayage et le modèle peut être mal calibré.

## Décision

Retenir le seuil empirique 0,15 comme valeur par défaut de `MAINTAI_THRESHOLD`. Sur ce test, il déclenche 238 alertes (119 vraies pannes et 119 fausses alertes), laisse 17 pannes sans alerte et coûte 348 500 DH. C'est le minimum mesuré sur les seuils évalués ; le choix reste à valider avec des données réelles et les coûts de l'atelier.

## Conséquences

Par rapport à 0,30, le seuil 0,15 déclenche 74 alertes de plus (238 au lieu de 164), détecte 17 pannes de plus (119 au lieu de 102), évite 17 pannes ratées (17 au lieu de 34) et réduit le coût estimé de 84 500 DH par 1 000 relevés. La précision baisse de 0,622 à 0,500 ; l'équipe doit donc pouvoir examiner davantage d'alertes. Le meilleur seuil F1, 0,35 avec F1 = 0,683, coûte 459 500 DH et n'est pas le choix économique.

Le seuil doit être réévalué si les coûts, les données, la calibration ou les capacités d'inspection changent. Les estimations de cette décision proviennent d'un jeu synthétique et ne doivent pas être interprétées comme des coûts financiers réels.
