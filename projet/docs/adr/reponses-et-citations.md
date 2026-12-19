# ADR 008 — RAG : réponses, citations et sécurité

## Décisions
1. **Paramètres de recherche (`k = 3`, `SCORE_MIN = 0.35`)** : le seuil `0.35` écarte les questions sans rapport sans perdre les bonnes questions du corpus. Sous `0.35`, le LLM n'est pas appelé (`PAS_TROUVE`).
2. **Format de sortie imposé (`Reponse(reponse, sources)`)** : `sources` est obligatoire (sans valeur par défaut `=[]`) pour forcer le modèle à citer, puis chaque source est vérifiée côté Python contre les morceaux réellement fournis.
3. **Défense en profondeur** : suppression des tentatives d'injection à l'indexation (`retirer_injections`), filtrage par rôle avant la recherche (`<!-- acces: admin -->` invisible aux opérateurs), balises `<document>`, clés API (`401`/`403`) et limite de 500 caractères (`422`).