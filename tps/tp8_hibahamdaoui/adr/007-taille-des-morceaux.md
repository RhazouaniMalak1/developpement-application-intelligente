# ADR 007 · Taille des passages de l’index MaintAI

**Hiba Hamdaoui**

## Contexte

La longueur des passages détermine la quantité de contexte représentée par chaque vecteur. Le chevauchement limite les coupures aux frontières, au prix de texte répété dans les passages voisins.

## Options étudiées

- **30 mots avec 8 ou 10 mots de chevauchement.** Les essais de référence produisent 111 à 118 passages. La source attendue apparaît en tête pour 8 questions sur 15 et dans les trois premiers résultats pour 11 ou 12 questions.
- **150 mots avec 30 mots de chevauchement.** Les deux essais produisent 22 passages et atteignent 10 bonnes réponses sur 15 en première position et 13 sur 15 dans les trois premières. L’indexation dure 48 s contre 62 s dans l’essai de Malak et 70 s contre 115 s dans celui d’Aya.

Les chiffres proviennent des travaux de référence cités dans le [compte rendu](../compte_rendu.md#3-sprint-2--retrouver-des-passages-par-proximité-sémantique).

## Décision

Construire l’index destiné à l’évaluation avec `--taille 150 --chevauchement 30`. Ce réglage a produit moins de vecteurs et obtenu les meilleurs scores aux deux rangs dans les essais de référence. La décision reste à confirmer sur le corpus du TP avec une exécution locale.

## Conséquences

Un passage plus long peut conserver une condition et la consigne qui lui correspond. Il peut aussi mêler plusieurs sujets et faire reculer une consigne courte dans le classement. Une nouvelle évaluation sur des questions ciblées permettra de déterminer si un découpage selon les titres Markdown est préférable.
