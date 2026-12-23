# ADR 007 : Taille des morceaux (chunking) pour l'index RAG

Date : 23/12/2026 · Auteurs : Aya Najim

## Contexte
Pour le système RAG de MaintAI, les documents Markdown du corpus doivent être découpés en morceaux avant d'être vectorisés dans l'index. Le choix de la taille des morceaux et du chevauchement impose un compromis direct entre la précision de la recherche (`hit@1`, `hit@3`) et le temps de construction de l'index.

## Options étudiées
1. **30 mots (chevauchement de 10 mots)** : morceaux très ciblés mais trop fragmentés. Avantage : moins de bruit autour d'une phrase isolée. Inconvénients : 118 morceaux à vectoriser, indexation plus longue (115 s) et scores plus faibles (`hit@1 = 0.53`, `hit@3 = 0.80`).
2. **150 mots (chevauchement de 30 mots)** : morceaux plus larges conservant le contexte des procédures. Avantages : seulement 22 morceaux, indexation nettement plus rapide (70 s) et meilleurs résultats sur les deux métriques (`hit@1 = 0.67`, `hit@3 = 0.87`). Inconvénient : une consigne très courte peut être coupée ou diluée dans le bloc (ex. question sur les chiffons pleins d'huile ratée en `hit@3`).

## Décision
Retenir l'option **150 mots avec un chevauchement de 30 mots**. C'est la configuration la plus performante à la fois sur la qualité de recherche (`+0.14` sur `hit@1` et `+0.07` sur `hit@3`) et sur le temps d'indexation (`70 s` contre `115 s`, soit ~39 % plus rapide).

## Conséquences
Cette décision facilite la maintenance de l'index (recalcul plus rapide) et améliore la pertinence des passages remontés au LLM grâce à un contexte plus complet. En revanche, un découpage fixe à 150 mots peut encore tronquer une règle courte ou la mélanger à du texte voisin (`manuel_atelier.md` remonté avec un score de `0.434` sur les chiffons huileux). Il faudra surveiller les questions ratées et envisager, si le corpus s'agrandit, un découpage respectant la structure Markdown (titres/sections).