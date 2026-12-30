# TP8 · Extraction d’incidents et recherche sémantique dans MaintAI

**Groupe :** G1 ·  **Membres :** Hiba Hamdaoui ·  **Date :** 23/12/2026 18:18

## 1. Mise en place

`ollama list` confirme la présence de `qwen2.5:1.5b` pour l’extraction et de `qwen3-embedding:0.6b` pour la vectorisation. Dans le projet de départ du TP8, placer `llm.py` dans `maintai/` et `index.py` dans `maintai/rag/`. Les deux modules utilisent la configuration du projet.

Le projet de départ TP8, son corpus et son jeu de questions ne figurent pas dans ce dépôt. La sortie initiale de `python -m pytest` et les scores obtenus sur le corpus restent à relever dans ce projet.

## 2. Sprint 1 · Structurer un signalement

**Hypothèse à tester sur les cinq messages.** J’attends 3 réponses conformes sur 5 en demandant uniquement du JSON et 5 sur 5 avec le schéma transmis à Ollama.

`Incident` impose un symptôme parmi six catégories et une urgence de 1 à 3. La température est facultative et, lorsqu’elle est renseignée, doit être comprise entre −20 et 150 °C. `extraire_incident` valide le JSON avec Pydantic. Si la validation échoue, la fonction joint l’erreur à la consigne et relance le modèle une seule fois.

Les vérifications avec un modèle simulé couvrent la correction après une première réponse invalide et l’échec après deux réponses invalides.

Deux appels directs à Ollama avec le schéma imposé ont donné les résultats suivants. Les temps incluent l’appel au serveur local.

| Signalement | JSON validé | Durée |
| --- | --- | ---: |
| La pompe P2 vibre depuis le redémarrage. Le thermomètre indique 48 °C. | `{"machine":"P2","symptome":"vibration","urgence":2,"temperature_c":48.0}` | 13,77 s |
| Fuite d’huile sous le tour T1. La machine est arrêtée. | `{"machine":"T1","symptome":"fuite","urgence":3,"temperature_c":null}` | 4,80 s |

Exemple de réponse conforme au schéma mais incorrecte sur le fond, construit pour illustrer la limite de la validation. Pour « Le tour T1 fuit, la température n’a pas été mesurée », le JSON `{"machine":"T1","symptome":"fuite","urgence":2,"temperature_c":65}` serait accepté. La température aurait pourtant dû être `null`.

## 3. Sprint 2 · Retrouver des passages par proximité sémantique

**Hypothèse à tester.** Des passages de 30 mots peuvent favoriser le premier résultat quand la question porte sur un détail isolé. Des passages de 150 mots devraient aider en `hit@3` lorsqu’une réponse dépend de plusieurs phrases.

`decouper` fait avancer une fenêtre de `taille - chevauchement` mots. L’index associe chaque passage à son fichier source et conserve un vecteur par passage. `chercher` encode la question, calcule la similarité cosinus avec les passages et renvoie les `k` premiers. Le `hit@k` représente la proportion de questions pour lesquelles un résultat attendu figure parmi les `k` premiers.

Un essai avec un embedder simulé a vérifié le classement après enregistrement et rechargement de l’index. Un appel réel à Ollama sur le mot « pompe » a produit un vecteur de 1 024 composantes.

Mesures publiées dans les comptes rendus de référence, sur 15 questions par configuration.

| Référence | Taille / chevauchement | Passages | Indexation | hit@1 | hit@3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Malak Rhazouani](../tp8_malak_rhazouani/COMPTE_RENDU.md) | 30 / 8 | 111 | 62 s | 8/15 | 11/15 |
| Malak Rhazouani | 150 / 30 | 22 | 48 s | 10/15 | 13/15 |
| [Aya Najim](../TP8_NAJIM_AYA/compte_rendu.md) | 30 / 10 | 118 | 115 s | 8/15 | 12/15 |
| Aya Najim | 150 / 30 | 22 | 70 s | 10/15 | 13/15 |

Dans les deux séries, les passages longs ont aussi amélioré le `hit@1`. Les essais changent à la fois la taille et le chevauchement, donc ils évaluent chaque réglage dans son ensemble.

Dans l’essai de Malak, une question sur le moteur brûlant de la presse fait remonter un rapport sur la presse 3 avant la procédure de surchauffe. La mention commune de la presse peut rapprocher le rapport de la question, même si la procédure contient la consigne recherchée.

Commandes de reproduction dans le projet de départ. Lancer les deux évaluations après chaque reconstruction de l’index.

```powershell
python -m maintai.rag.index --taille 30 --chevauchement 10
python -m maintai.rag.evaluate -k 1
python -m maintai.rag.evaluate
python -m maintai.rag.index --taille 150 --chevauchement 30
python -m maintai.rag.evaluate -k 1
python -m maintai.rag.evaluate
```

## 4. Choix du découpage

Le réglage recommandé pour l’évaluation est **150 mots avec 30 mots de chevauchement**, passé explicitement à la commande d’indexation. Les valeurs par défaut de l’interface du TP restent à 60 et 15 mots. [ADR 007](adr/007-taille-des-morceaux.md)

## 5. Questions de compréhension

1. **Pourquoi injecter le LLM ?** Un modèle simulé permet à la CI d’exercer les chemins de validation et de relance sans démarrer Ollama ni télécharger de modèle.
2. **Que prouve le test de relance ?** Il vérifie que le code transmet l’erreur et accepte une seconde réponse correcte dans un scénario contrôlé. La capacité du modèle réel à se corriger demande des essais distincts.
3. **Pourquoi conserver le même modèle d’embedding ?** Le corpus et la question doivent être représentés dans le même espace vectoriel. Deux vecteurs de dimensions identiques peuvent avoir des coordonnées incompatibles si leurs modèles diffèrent.
4. **Comment interpréter un cosinus de 0,40 ?** Sa signification dépend du modèle et du corpus. Il faut examiner le passage et comparer les scores aux résultats de questions annotées avant de fixer un éventuel seuil.



## 7. Point à approfondir

Comparer le découpage par nombre de mots à un découpage par sections Markdown, en gardant le même corpus et les mêmes questions. Vérifier en particulier si les consignes courtes sont mieux retrouvées à `hit@1`.
