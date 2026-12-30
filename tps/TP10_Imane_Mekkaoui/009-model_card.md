# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 30/12/2026 · Équipe : MaintAI TP10

## Ce que fait le modèle
Le modèle reçoit un relevé de quatre capteurs (température, vibration, charge, heures de fonctionnement) et renvoie une probabilité de panne. Si cette probabilité atteint le seuil d'alerte, une alerte est levée ; c'est le technicien ou le chef d'équipe qui décide de l'intervention. Il s'agit d'une régression logistique sur variables standardisées (pipeline scikit-learn).

## Données
Données synthétiques générées par `python -m maintai.dataset` (5 000 relevés, taux de panne ≈ 13,6 %). Variables : `temperature_c` (°C), `vibration_mm_s` (mm/s), `load_pct` (%), `runtime_hours` (h). Cible : `failure` (0/1). Découpage stratifié 80 % entraînement / 20 % test (4 000 / 1 000), graine 42.

## Performances
Au seuil 0,15 sur le jeu de test : rappel 0,875, précision 0,500, F1 0,636, exactitude ≈ 0,864. La méthode « jamais de panne » a la même exactitude 0,864 mais un rappel nul : le modèle n'est donc pas inutile, il détecte les pannes que la baseline ignore.

## Seuil d'alerte
Seuil utilisé : 0,15

Choisi en minimisant le coût atelier (panne ratée = 10 000 DH, fausse alerte = 1 500 DH), cf. ADR 009. Coût mesuré : 348 500 DH pour 1 000 relevés ; seuil théorique ≈ 0,130.

## Ce qui compte pour le modèle
Ordre des coefficients (effet d'un écart-type) : `vibration_mm_s` > `temperature_c` > `load_pct` > `runtime_hours`. L'importance par permutation donne le même ordre. La route `POST /v1/explain` décompose une alerte en contributions SHAP exactes (base + contributions = logit).

## Limites
1. Les données sont synthétiques : le comportement sur machines réelles n'est pas garanti.
2. Variables absentes (bruit, lubrification, historique de pièces) non prises en compte.
3. Hors des plages d'entraînement, les probabilités et les explications peuvent être peu fiables.
4. Le seuil dépend des coûts retenus ; un autre atelier devrait les recalibrer.

## Usage prévu
Aide à la maintenance prédictive : prioriser les machines à inspecter. Ne doit pas remplacer une consigne de sécurité, ni décider seul d'un arrêt de production sans validation humaine.
