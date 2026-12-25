# ADR 008 — RAG : réponses, citations et sécurité

## Décisions
1. **Découpage par section** : chaque titre `##` devient un passage, avec le titre du document et le nom de la section. Un passage trop long est recoupé sans couper un mot. `k` reste à 3.
2. **Recherche hybride** : le classement combine 70 % de proximité vectorielle et 30 % de mots communs. Le rôle est filtré avant ce classement. Sous le seuil vectoriel, le modèle n'est pas appelé.
3. **Réponse d'assistant** : le prompt demande une démarche expliquée, sans inventer de procédure et sans transformer une variable de prédiction en cause de retard. Si la rédaction est trop courte, invente un chiffre ou inverse une consigne, la réponse reprend le passage documenté. Les citations affichent le titre, la section et le passage réellement récupéré.
4. **Conversation** : l'API accepte les trois derniers échanges. Une question de suivi trop vague, sans historique, demande une précision.
5. **Défense en profondeur** : suppression des tentatives d'injection à l'indexation, documents traités comme des données, filtre administrateur côté serveur, clés API et limite de 500 caractères.