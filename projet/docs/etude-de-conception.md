# Étude de conception — DelivAI (Prédiction de retard de livraison + RAG)
**Version :** brouillon (à passer en « finale » une fois l'architecture complète déployée)

## 1. Contexte et objectif
Dans la chaîne logistique e-commerce, les retards de livraison génèrent des réclamations clients et des pénalités. **DelivAI** vise à :
1. **Prédire à l'expédition** le risque de retard d'une commande à partir de ses caractéristiques (modèle de Machine Learning).
2. **Assister les opérateurs et administrateurs** via un assistant **RAG** capable de répondre aux questions sur les procédures transporteurs, les contrats SLA et la gestion des incidents, en citant ses sources.

## 2. Utilisateurs et besoins
- **Opérateurs logistiques :** consulter l'historique des livraisons, obtenir une probabilité de retard pour une commande, poser des questions sur les procédures standards.
- **Administrateurs :** accéder en plus aux documents sensibles (grilles de pénalités / contrats fournisseurs) et déclencher la réindexation du corpus RAG.

## 3. Périmètre fonctionnel
- **Inclus :** pipeline d'entraînement reproductible, API REST sécurisée par clé API et rôles, interface Streamlit, assistant RAG avec citations et filtrage d'injections, suivi MLflow/DVC, conteneurisation Docker et CI/CD GitHub Actions.
- **Exclus :** connexion temps réel aux API externes des transporteurs (météo, GPS), prise de décision automatique sans validation humaine.

## 4. Données
- **Source :** *E-Commerce Shipping Data* (Kaggle : `https://www.kaggle.com/datasets/prachi13/customer-analytics`), licence publique Kaggle / CC0.
- **Fichier local :** `data/livraisons.csv` (10 999 lignes, 12 colonnes).
- **Variables d'entrée (10 colonnes) :**
  - Numériques : `Customer_care_calls`, `Customer_rating`, `Cost_of_the_Product`, `Prior_purchases`, `Discount_offered`, `Weight_in_gms`.
  - Catégorielles : `Warehouse_block`, `Mode_of_Shipment`, `Product_importance`, `Gender`.
- **Colonne exclue :** `ID` (identifiant technique sans pouvoir prédictif).
- **Cible (`TARGET`) :** `Reached.on.Time_Y.N` (`1` = livraison en retard, `0` = à l'heure ; ~59,7 % de classe `1` et ~40,3 % de classe `0`).
- **Données personnelles :** Aucune donnée directement identifiante (pas de nom, e-mail, téléphone ou adresse). Attention toutefois à la colonne `Gender` (donnée démographique à surveiller pour éviter tout biais).

## 5. Métriques, baseline et critères d'acceptation
- **Tâche :** Classification binaire (`TASK = "classification"`).
- **Jeu de test :** 20 % des données, découpage aléatoire stratifié (`SPLIT = "random"`, `SEED = 42`), tenu strictement à l'écart de l'entraînement.
- **Baseline :** `DummyClassifier(strategy="most_frequent")`, qui prédit toujours la classe majoritaire (`1`). Elle obtient `accuracy = 0.5968`, `recall = 1.0000`, mais `f1_macro = 0.3738` (car elle ignore totalement la classe `0`).
- **Métrique principale (`MAIN_METRIC`) :** **`f1_macro`**, car le système doit équilibrer la détection des retards et la reconnaissance des livraisons à l'heure sans tout classer en retard comme la baseline.
- **Critère d'acceptation :** **`f1_macro >= 0.65`** sur le jeu de test (et battre nettement la baseline `0.3738`).

## 6. Architecture
*(À compléter en fin de projet : schéma données, entraînement, modèle, API, RAG, clients, ports et dossiers).*

## 7. Choix technologiques
*(À compléter en fin de projet : justifications pour scikit-learn, FastAPI, Pydantic, Streamlit, Ollama, MLflow, DVC, Docker, GitHub Actions et alternatives écartées).*

## 8. Risques, éthique et confidentialité
*(À compléter en fin de projet : gestion des secrets `.env`, coût d'une fausse prédiction/hallucination, biais éventuel sur `Gender`, contrôle humain, défense contre l'injection de prompt).*

## 9. Limites et hors périmètre
*(À compléter en fin de projet : absence de variable temporelle, plafond de performance ~67-68 %, limites du LLM local).*