# TP9 · Assistant documentaire de MaintAI

**Groupe :** G1 ·  **Membres :** Hiba Hamdaoui ·  **Date :** 30/12/2026 12:30

## 1. Mise en place

Dans le projet de départ du TP9, placer `answer.py` et `index.py` dans `maintai/rag/`, puis `main.py` et `security.py` dans `maintai/api/`. Construire un nouvel index pour enregistrer les droits de chaque passage.

```powershell
python -m maintai.rag.index
uvicorn maintai.api.main:app --reload
```

## 2. Réponses et citations

L’assistant sélectionne jusqu’à trois passages accessibles dont le score atteint 0,35. Sans passage retenu, il s’abstient avant d’appeler le LLM. Autrement, il demande une réponse JSON en français et vérifie que les sources citées figurent dans le contexte transmis. Une réponse sans source recevable entraîne aussi l’abstention.

Les essais publiés illustrent trois erreurs différentes.

| Référence | Observation | Enseignement |
| --- | --- | --- |
| Malak Rhazouani | La durée de recharge est correcte, mais le fichier cité traite de l’organisation de la maintenance. | Vérifier le nom du fichier ne suffit pas à vérifier la preuve. |
| Aya Najim | Sur la question du moteur brûlant, le modèle s’appuie sur un rapport d’incident et interprète mal la procédure. | Un document pertinent peut être mal interprété lorsque la question manque de données. |
| Imane Mekkaoui | L’assistant s’abstient sur la pression des prises d’air, alors que le manuel contient la valeur. | Un refus peut masquer une information pourtant disponible dans le corpus. |

[Rapport de Malak](../tp9_malak_rhazouani/COMPTE_RENDU.md) · [Rapport d’Aya](../TP9_NAJIM_AYA/COMPTE_RENDU.md) · [Rapport d’Imane](../tp9_Imane_Mekkoui/COMPTE_RENDU.md)

## 3. API et autorisation

`/v1/question` utilise le rôle associé à la clé. `/v1/incident` réutilise l’extraction structurée du TP8. `/v1/reindex` demande une clé administrateur. Les clés doivent être configurées dans l’environnement du projet.

| Cas à vérifier | Statut attendu |
| --- | ---: |
| Question sans clé | 401 |
| Question de 600 caractères avec une clé technicien | 422 |
| Réindexation avec une clé technicien | 403 |
| Réindexation avec une clé administrateur et un corpus disponible | 200 |

## 4. Protection du contexte

Le niveau d’accès inscrit en tête d’un fichier est propagé à chaque passage. La recherche écarte les passages réservés avant le classement pour un technicien. L’indexation applique aussi un filtre de phrases suspectes. Ce filtre repose sur des expressions connues et peut laisser passer d’autres formulations ou retirer une phrase légitime. Les documents restent des données de référence pour le modèle et les citations sont contrôlées après génération.

## 5. Vérifications et limites

Avec un corpus temporaire et des modèles simulés, j’ai vérifié le classement par rôle après rechargement de l’index, le retrait d’une citation inconnue et les deux cas d’abstention (score faible et JSON invalide). Un test HTTP isolé de la dépendance d’authentification a produit 401 sans clé, 403 avec la clé technicien et 200 avec la clé administrateur.

Les modules sont à intégrer au projet de départ pour exécuter les scénarios HTTP et essayer l’interface sur son corpus. Lors de l’audit du déploiement, vérifier aussi l’exclusion du fichier d’environnement, les versions des dépendances et l’absence du texte des questions dans les journaux.

## 6. Décisions

Le [découpage](adr/007-taille-des-morceaux.md) reprend la configuration de 150 mots avec 30 mots de recouvrement. La [politique de réponse](adr/008-reponses-et-citations.md) fixe la taille du contexte, le seuil de recherche et les conditions d’abstention.

## 7. Questions de compréhension

1. **Pourquoi filtrer selon le rôle avant le classement ?** Un résultat réservé ne doit ni occuper une place dans les premiers résultats ni être transmis au modèle.
2. **Pourquoi filtrer une citation après génération ?** Le modèle peut inventer un nom de fichier. En validant ce nom contre le contexte, on borne les références possibles.
3. **Pourquoi distinguer pertinence et fidélité ?** Le score mesure la proximité entre la question et un passage. La fidélité demande de vérifier que le passage soutient les affirmations formulées.

## 8. Rendu Git

Branche de rendu, commit, lien et résultat de la CI à renseigner à la soumission.

## 9. À approfondir

Évaluer séparément la qualité du classement, le taux d’abstention et la proportion d’affirmations effectivement justifiées par les citations.
