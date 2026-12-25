# ADR  — Validation des entrées et modèle absent

## Décisions
1. **Bornes Pydantic réalistes (`extra="forbid"`)** : les bornes des champs Olist (`delai_promis_jours` 1..365, `meme_etat` 0..1, poids et montants positifs, listes fermées pour l'État, le paiement et le jour) reflètent le métier logistique et non le min/max du CSV. Sinon, un colis un peu plus lourd que le dataset d'entraînement serait refusé à tort.
2. **Modèle absent $\rightarrow$ HTTP 503** : l'API démarre quand même afin que `/health` reste disponible (`"model_loaded": false`) pour le diagnostic, tout en refusant `/v1/predict` avec un code 503 explicite plutôt que de planter au démarrage.