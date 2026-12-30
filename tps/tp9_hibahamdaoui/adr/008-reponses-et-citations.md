# ADR 008 · Réponses et citations

**Hiba Hamdaoui**

## Contexte

L’assistant doit pouvoir orienter le technicien vers une source et signaler quand les passages récupérés ne suffisent pas.

## Options

Donner davantage de passages peut augmenter les chances de trouver une preuve. Cela augmente aussi le volume de texte à traiter et le nombre de passages voisins susceptibles d’être confondus. Un seuil de similarité réduit les appels sur les questions éloignées du corpus, avec un risque d’écarter des formulations inhabituelles.

## Décision

Retenir au plus trois passages autorisés et un seuil de 0,35. Valider la structure de la réponse et conserver les citations qui correspondent aux documents transmis. Retourner une abstention sans citation si aucun passage ou aucune source ne peut être retenu.

## Conséquences

Le contrôle établit la provenance des noms de fichiers cités. La vérification des faits demande de relire les passages et de comparer chaque affirmation à son contexte.
