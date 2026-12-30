# ADR 008 : réponses et citations de l'assistant

Date : 30/12/2026 · Auteurs : RHAZOUANI Malak (G1)

## Contexte
L'assistant de MaintAI répond aux techniciens à partir de 18 documents de maintenance, découpés en 23 morceaux
de 150 mots (ADR 007), avec un petit modèle local (`qwen2.5:1.5b` sur CPU, 15 à 40 s par réponse).
Une réponse inventée peut faire mal réparer une machine. Il faut donc décider combien de morceaux donner au LLM (k),
à partir de quel score un morceau est jugé trop loin (`SCORE_MIN`), comment les sources sont citées,
et ce que fait l'assistant quand rien de pertinent n'est trouvé.

## Options étudiées
Mesures sur l'index final (filtres d'accès et d'injection actifs), `qwen3-embedding:0.6b`, PC sans carte graphique.

| k | hit@k sur `rag_eval/questions.jsonl` |
|---|---|
| 1 | 10/15 |
| 3 | 13/15 |
| 5 | 15/15 |

Meilleur score cosinus obtenu :

| Question | Dans le corpus ? | Meilleur score |
|---|---|---|
| Que faire si la vibration dépasse 15 mm/s ? | oui | 0,733 |
| Vidange de la presse hydraulique | oui | 0,587 |
| Recharge d'un chariot élévateur | oui | 0,473 |
| Bruit de métal au démarrage du compresseur | oui | 0,474 |
| Capitale du Maroc | non | 0,198 |
| Directeur de l'usine | non | 0,341 |
| Durée de vie d'une batterie de chariot | non | 0,488 |
| Couple de serrage des boulons de la presse 3 | non | 0,616 |

1. **k = 1** : la consigne la plus courte, mais le bon passage manque 5 fois sur 15.
2. **k = 3** : 13/15, environ 450 mots ajoutés à la consigne ; deux questions ratées (chiffons, courroie C1).
3. **k = 5** : 15/15, mais environ 750 mots, donc des réponses plus lentes sur CPU, et plus de morceaux voisins
   hors sujet que le petit modèle mélange (il a déjà cité `procedure_surchauffe.md` pour une question de vibration).
4. **Seuil** : 0,35 écarte les questions sans aucun rapport (0,198 et 0,341) sans couper une seule question du corpus
   (la plus basse est à 0,473). Monter à 0,50 ferait rater deux vraies questions et n'arrêterait toujours pas
   la question du couple de serrage (0,616). Aucun seuil ne sépare donc toutes les questions hors corpus.
5. **Citations** : un texte libre du LLM (« voir la procédure vibration »), ou une liste de noms de fichiers
   imposée par le schéma JSON et vérifiée en Python.

## Décision
- **k = 3** et **`SCORE_MIN` = 0,35** : le meilleur compromis mesuré entre trouver le passage (13/15)
  et garder une consigne courte pour un petit modèle sur CPU. Le seuil sert de premier filtre bon marché,
  qui évite même d'appeler le LLM (3 à 4 s au lieu de 25 à 40 s pour « capitale du Maroc »).
- **Format des citations** : `sources` est un champ **obligatoire** du schéma `Reponse` (liste de noms de fichiers
  du corpus). Python ne garde que les noms qui font partie des morceaux réellement donnés, sans doublons.
- **Rien de pertinent** : l'assistant rend exactement « Je ne trouve pas la réponse dans les documents. »
  et `sources` vide, dans quatre cas : aucun morceau au-dessus du seuil, JSON invalide, aucune source vérifiable,
  ou le LLM répond lui-même « Je ne trouve pas » (ses sources sont alors effacées).

## Conséquences
- Une réponse rendue cite toujours au moins un document qui a vraiment été donné au LLM.
- Cela ne prouve pas que la réponse est **fidèle** : « durée de vie d'une batterie » a reçu le temps de recharge,
  avec une source réelle ; « temps de recharge » a reçu une bonne réponse avec la mauvaise source.
  La vérification porte sur le nom, pas sur le contenu.
- Les questions proches du vocabulaire du corpus mais sans réponse (couple de serrage, 0,616) passent le seuil :
  c'est alors la règle 2 de la consigne qui doit faire dire « Je ne trouve pas » au modèle.
- À surveiller : refaire ces mesures si le corpus grandit (les scores bougent), et repasser à k = 5
  si une carte graphique rend le LLM plus rapide.
