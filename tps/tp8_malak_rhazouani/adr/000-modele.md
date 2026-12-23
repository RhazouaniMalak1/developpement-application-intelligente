# ADR 001 : Choix de la taille de découpage pour l'index RAG (150 mots)

Date : 23/12/2026 · Auteurs : Malak Rhazouani

## Contexte
MaintAI doit retrouver les bonnes fiches et procédures de maintenance à partir des questions des techniciens, tout en gardant un temps d'indexation raisonnable en local. Une taille de morceau inadaptée coupe les phrases importantes ou dégrade la précision de la recherche vectorielle.

## Options étudiées
1. **Morceaux courts (30 mots, chevauchement 8)** : vecteur ciblé sur une phrase précise, mais fragmente les procédures, multiplie le nombre de vecteurs (111 morceaux, 62 s d'indexation) et donne de moins bons scores (`hit@1 = 0.53`, `hit@3 = 0.73`).
2. **Morceaux moyens (150 mots, chevauchement 30)** : conserve le contexte complet de chaque procédure, réduit l'index (22 morceaux, 48 s d'indexation) et améliore nettement le rappel (`hit@1 = 0.67`, `hit@3 = 0.87`), au risque de mélanger parfois deux idées proches.

## Décision
Retenir des morceaux de **150 mots avec un chevauchement de 30 mots**, car cette configuration obtient à la fois les meilleurs scores (`hit@3 = 0.87`, `hit@1 = 0.67`) et un temps d'indexation plus rapide (48 s contre 62 s).

## Conséquences
Cette décision améliore la pertinence des passages fournis au LLM et accélère la reconstruction de l'index lors de l'ajout de nouveaux documents. En contrepartie, les morceaux renvoyés sont plus longs à relire ou à insérer dans le prompt ; il faudra surveiller les cas où deux thèmes différents apparaissent dans le même bloc de 150 mots (et réévaluer si le corpus grandit).