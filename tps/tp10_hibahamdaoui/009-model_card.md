# Fiche du modèle MaintAI

**Hiba Hamdaoui · TP10**

## Usage

Prioriser les inspections à l’aide d’une estimation du risque de panne. La décision d’intervention appartient à l’équipe de maintenance.

## Modèle et données

Pipeline de régression logistique sur température, vibration, charge et heures de fonctionnement standardisées. Le jeu de référence est synthétique et comprend 5 000 relevés avec un peu moins de 14 % de pannes. La séparation de référence réserve 20 % des données au test en conservant la proportion des classes.

## Résultats de référence

Au seuil de 0,15, le rappel est de 0,875, la précision de 0,500 et le F1 de 0,636. Le coût estimé atteint 348 500 DH pour 1 000 relevés avec les montants retenus dans l’ADR. [Évaluation et sources](compte_rendu.md) · [Décision de seuil](adr/009-seuil-par-le-cout.md)

## Interprétation et limites

Les contributions locales expliquent le score produit par la régression. Elles ne suffisent pas à établir la cause physique d’une panne. Le jeu synthétique et les quatre variables ne couvrent pas l’ensemble des machines ni de leurs conditions d’exploitation. Mesurer les performances et la calibration sur des relevés représentatifs avant d’utiliser le seuil en production.
