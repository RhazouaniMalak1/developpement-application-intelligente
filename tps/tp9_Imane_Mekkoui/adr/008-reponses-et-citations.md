# ADR 008 : réponses et citations

Date : 30/12/2026 · Auteurs : groupe TP9

## Contexte
L'assistant MaintAI doit répondre aux questions des techniciens à partir des documents
indexés (RAG), en citant toujours ses sources. Il faut fixer k (nombre de morceaux),
le seuil `SCORE_MIN`, le format des citations, et le comportement quand rien n'est pertinent —
avec des mesures sur notre machine, pas seulement la consigne du LLM.

## Options étudiées
Mesures séance 11 (qwen2.5:1.5b + qwen3-embedding:0.6b), index 150 mots / chevauchement 30,
23 morceaux. Sur 5 questions jugées à la main (3 du corpus, 2 hors corpus) :
3 justes, 1 fausse mais citée (chiffons → cuve), 1 abandon à tort (pression 6 bar).
Sur 5 hors corpus (polycopié de référence) : environ 4 « Je ne trouve pas » ;
les cosinus des bonnes et mauvaises questions se chevauchent (≈ 0,20–0,73).

1. **k = 1** : consigne courte, mais rate les réponses réparties sur plusieurs passages.
2. **k = 3** : compromis déjà validé par hit@3 du TP8 ; trois morceaux ≈ 450 mots.
3. **k = 5** : plus de contexte, plus de bruit et de latence (10–40 s déjà sans GPU).
4. **SCORE_MIN = 0,45** : écarte mieux le hors corpus, mais le polycopié montre qu'on perd
   de bonnes questions (seuil trop haut sous la plus faible bonne ≈ 0,415).
5. **SCORE_MIN = 0,35** : écarte les questions sans rapport ; la règle 2 de la consigne
   et la vérification des sources font le reste.
6. **Citations libres dans le texte** vs **champ `sources: list[str]` imposé** : sans champ
   obligatoire dans le schéma JSON, le modèle omet `sources` et tout devient « Je ne trouve pas ».

## Décision
- **k = 3**, **SCORE_MIN = 0,35**.
- Format : chaque morceau entre `<document source="…">…</document>` ; le LLM remplit
  `sources` avec les noms de fichiers ; le code ne garde que les sources réellement fournies,
  sans doublon (`dict.fromkeys`).
- Si aucun morceau ne passe le seuil, ou si plus aucune source n'est vérifiable, ou si le JSON
  est invalide : répondre exactement
  `Je ne trouve pas la réponse dans les documents.` sans inventer.

## Conséquences
- Une source citée prouve que le document a été donné au modèle, pas que la phrase est fidèle
  (cas des chiffons) : le jugement humain reste nécessaire.
- Le technicien ne voit jamais les documents `acces: admin` : le filtre est dans `chercher`,
  avant le LLM.
- À surveiller : abandons à tort (pression) et mélanges de passages du même document ;
  recalibrer `SCORE_MIN` si le corpus ou le modèle d'embedding change.
