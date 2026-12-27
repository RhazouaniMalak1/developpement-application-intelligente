# DelivAI — État du projet au 27 décembre 2026

[Installation](../README.md) · [Résultats détaillés](choix-modele.md)

## Livrables et vérifications

| Domaine | État vérifié | Pour reproduire |
| --- | --- | --- |
| Modèle | Régression logistique équilibrée, 11 variables, seuil 0,60 | `python -m delivai.cli --delai 24 --poids 500` |
| Explicabilité | Les 11 contributions SHAP et le logit de référence permettent de reconstituer le score | **Prédiction** puis **Analyser la commande** |
| Surveillance | Suivi des alertes, des statuts réels et de la dérive des 11 variables | Clé responsable, page **Surveillance** |
| API et interface | FastAPI et Streamlit fonctionnent dans Docker Desktop | `docker compose up -d --build` |
| DVC | Préparation et entraînement des candidats dans `build/` | `dvc repro`, puis `dvc status` |
| MLflow | 66 résultats locaux répartis entre cinq expériences, en plus des entraînements suivis | [Protocole d’import](choix-modele.md) |
| Assistant | 9 tests directs réussis avec Ollama, dont la recherche sur 25 questions avec référence | [Tests en conditions réelles](../README.md#assistant-rag) |
| Publication | Image v0.2.1 publiée, récupérée et vérifiée | [Exécution GitHub Actions](https://github.com/RhazouaniMalak1/developpement-application-intelligente/actions/runs/52101894678) |
| Parcours utilisateur | Test Edge réussi dans un conteneur isolé après la publication | [Test de bout en bout](../README.md#test-de-bout-en-bout-dans-edge) |

## Configuration de démonstration

Les ports Compose par défaut sont 8000 pour FastAPI et 8501 pour Streamlit.
La machine de démonstration utilise [8001](http://127.0.0.1:8001/health)
et [8503](http://127.0.0.1:8503) pour éviter un conflit. Streamlit contacte
l’API sur `http://api:8000` à l’intérieur du réseau Compose. MLflow utilise le
port 5000 et Ollama le port 11434 sur l’hôte.

## Résultats de surveillance

La comparaison des 19 294 commandes de test aux 61 741 commandes d’entraînement
signale le délai promis (distance de variation totale de 0,270), les frais de port
(0,245) et la catégorie (0,184). Ces écarts concernent les données historiques.
Le journal courant est évalué séparément avec un minimum de 100 commandes
pour les alertes de dérive. Les 23 tests ciblés et le parcours Edge étendu
ont réussi. Voir le [guide de surveillance](../README.md#surveiller-les-données).

## Points à traiter

- **Publication.** L’effacement de la conversation, les explications SHAP et la surveillance sont postérieurs à l’image v0.2.1. Pour les utiliser, reconstruire les conteneurs depuis les sources.
- **Présentation.** Actualiser les supports existants et répéter la démonstration des deux rôles.
- **Évaluation future.** La précision de test atteint 6,26 %. Mesurer le coût des fausses alertes sur une période indépendante avant tout usage opérationnel élargi.
