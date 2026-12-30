# ADR 007 · Découpage des documents

**Hiba Hamdaoui**

## Contexte

L’index doit fournir des passages autonomes pour que le modèle puisse citer le document qui soutient sa réponse.

## Options

Les passages courts ciblent une expression précise. Les passages longs peuvent réunir la règle, ses conditions et ses exceptions. Les essais de référence du TP8 ont obtenu 10/15 au premier résultat et 13/15 dans les trois premiers avec 150 mots et 30 de chevauchement. [Mesures de référence du TP8](../../tp8_hibahamdaoui/compte_rendu.md)

## Décision

Utiliser 150 mots avec 30 mots de chevauchement comme réglage par défaut de l’index TP9.

## Conséquences

Trois passages représentent jusqu’à 450 mots de contexte. Une règle courte peut être diluée dans un passage long. Mesurer séparément les questions qui exigent une exception ou une condition précise.
