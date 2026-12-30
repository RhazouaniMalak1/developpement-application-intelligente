# ADR 009 : le seuil d'alerte est choisi par le coût

Date : 30/12/2026 · Auteurs : Malak rhazouani (G1)

## Contexte
Le modèle rend une probabilité de panne ; le seuil décide quand on lève une alerte. Le seuil 0,30 avait été fixé sans mesure, et les deux erreurs n'ont pas le même prix : une panne ratée coûte 10 000 DH, une fausse alerte (une inspection inutile) 1 500 DH.

## Options étudiées
1. Garder 0,30 : rien à changer, mais sur 1 000 relevés de test, 34 pannes ratées sur 136 (rappel 0,750) et un coût de 433 000 DH.
2. Le seuil du meilleur F1 (0,35) : F1 0,683, mais rappel 0,721, 38 pannes ratées et 459 500 DH. Le F1 donne le même poids aux deux erreurs, ce qui n'est pas le cas ici.
3. Le seuil 0,5 « du milieu » : 58 pannes ratées, 622 000 DH.
4. Le seuil le moins cher, mesuré par `python -m maintai.evaluation --cout-panne 10000 --cout-alerte 1500` : 0,15, avec 348 500 DH. Le seuil théorique (probabilités bien calibrées) est 1 500 / (10 000 + 1 500) = 0,130, proche.

## Décision
Seuil retenu : 0,15 (`MAINTAI_THRESHOLD` vaut 0.15 par défaut dans `maintai/config.py`), parce que c'est le seuil le moins cher mesuré avec les coûts de l'atelier.
Sur 1 000 relevés de test : rappel 0,875, précision 0,500, F1 0,636, coût 348 500 DH, soit 84 500 DH de moins qu'au seuil 0,30.

## Conséquences
- Plus d'alertes : 238 pour 1 000 relevés au lieu de 164 au seuil 0,30 ; une sur deux est une fausse alerte (119), l'atelier doit pouvoir absorber ces inspections.
- Moins de pannes ratées : 17 sur 136 au lieu de 34.
- Le test `tests/test_comportement.py::test_qualite_minimale_au_seuil_choisi` garde ce niveau : rappel ≥ 0,85 et précision ≥ 0,45, sinon la CI est rouge.
- À surveiller : si les coûts changent ou si le modèle est réentraîné sur d'autres données, refaire l'évaluation et mettre à jour ce seuil, la fiche du modèle et cet ADR.
