# ADR  — Validation des entrées et modèle absent

## Décisions
1. **Bornes Pydantic réalistes (`extra="forbid"`)** : les bornes (`Customer_rating` 1..5, `Discount_offered` 0..100, `Weight_in_gms` > 0..1 000 000, listes fermées `Literal` pour `Warehouse_block`, `Mode_of_Shipment`, `Product_importance`, `Gender`) reflètent le métier logistique et non le min/max du CSV. Sinon, un colis un peu plus lourd que le dataset d'entraînement serait refusé à tort.
2. **Modèle absent $\rightarrow$ HTTP 503** : l'API démarre quand même afin que `/health` reste disponible (`"model_loaded": false`) pour le diagnostic, tout en refusant `/v1/predict` avec un code 503 explicite plutôt que de planter au démarrage.