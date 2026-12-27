# Étude de conception — DelivAI (Prédiction de retard de livraison)
**État au 27 décembre 2026.** Voir les [résultats expérimentaux](choix-modele.md).

## 1. Contexte et objectif
Dans la chaîne logistique e-commerce, les retards de livraison génèrent des réclamations clients et des pénalités. **DelivAI** prédit, au moment de l'achat, si une commande Olist arrivera après la date promise. Il répond aussi aux questions des opérateurs à partir des procédures internes.

## 2. Utilisateurs et besoins
- **Opérateurs logistiques :** consulter l'historique, obtenir un score de retard, et poser une question sur les procédures.
- **Administrateur :** réindexer le corpus et consulter les documents réservés, notamment les pénalités.

## 3. Périmètre fonctionnel
- **Inclus :** entraînement, API protégée par clé, page web, interface Streamlit, paquet Python, assistant RAG avec filtre par rôle.
- **Exploitation.** DVC prépare et entraîne le modèle candidat. MLflow conserve les expériences. GitHub Actions vérifie et publie l’image Docker sur étiquette de version.
- **Exclus :** connexion temps réel aux transporteurs, décision automatique sans contrôle humain.

## 4. Données
- **Source :** Brazilian E-Commerce Public Dataset by Olist, licence CC BY-NC-SA 4.0. Préparation : `data/preparer_olist.py`.
- **Fichier local :** `data/livraisons.csv` (96 470 commandes livrées). L'ancien jeu d'expédition reste dans `data/expeditions_kaggle.csv` et n'entraîne plus le modèle.
- **Variables connues à l'achat :** délai promis, États, même État, catégorie, nombre d'articles, prix, frais de port, poids, paiement, jour.
- **Colonne exclue des entrées :** `date_achat`. Elle sert seulement au découpage chronologique.
- **Cible :** `retard` vaut 1 si le jour d'arrivée est après le jour promis. Environ 6,8 % des commandes livrées.
- **Corpus :** quatre documents dans `corpus/`, découpés par section. Le contrat est réservé à l'administrateur. Les informations connues à l'achat ne sont pas une procédure de retard. La phrase piégée de la note fournisseur est retirée à l'indexation.

## 5. Métriques, baseline et critères d'acceptation
- **Tâche :** classification binaire.
- **Test :** les 20 % d'achats les plus récents. La validation est la fin du bloc d'entraînement. Le test ne choisit ni le modèle ni le seuil.
- **Baseline :** toujours « à l'heure ». Son rappel est 0.
- **Métrique principale :** F1, parce que le retard est rare.
- **Critère :** un F1 de validation strictement supérieur à celui de la baseline.

## 6. Architecture
L’architecture distingue l’entraînement et le service. DVC écrit les candidats dans `build/models/`. FastAPI et la commande Python chargent le modèle retenu dans `models/`. Les deux interfaces utilisent FastAPI. Seule la recherche documentaire sollicite Ollama.

## 7. Choix technologiques
scikit-learn pour le modèle, FastAPI et Pydantic pour l'API, Streamlit et une page HTML pour les écrans, Ollama pour la recherche et la rédaction des réponses.

## 8. Risques, éthique et confidentialité
Les clés restent dans `.env`. Une alerte peut être une fausse alerte : environ une alerte sur seize était un vrai retard sur le test. Le taux de retard n'est pas le même selon l'État ni selon la période. Une alerte demande une vérification humaine. Les pénalités ne sont visibles qu'avec la clé administrateur.

## 9. Limites et hors périmètre
Sur le test, le taux de retard descend à 3,49 % et le F1 à 0,1108. Le changement de fréquence peut contribuer à l’écart de performance. Le score ne donne pas une probabilité calibrée. La table exclut les commandes qui ne sont jamais arrivées. L’assistant explique les procédures générales. Si la rédaction échoue, il peut reprendre des passages pertinents ou demander de réessayer. Le jeu de questions se trouve dans `tests/questions_rag.json`.
