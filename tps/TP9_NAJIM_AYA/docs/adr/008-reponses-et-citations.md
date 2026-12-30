# ADR 008 : réponses et citations

Date : 30/12/2026 · Auteurs : Najim Aya

## Contexte
L'assistant doit répondre à partir du corpus de maintenance sans laisser une question hors corpus produire une réponse présentée comme fiable. Les citations doivent être vérifiables par rapport aux documents réellement transmis au modèle, et les documents réservés ne doivent jamais être transmis à un rôle non autorisé.

## Options étudiées
1. Envoyer les meilleurs résultats sans seuil et accepter les citations libres du LLM : augmente le rappel, mais autorise des documents trop éloignés et des sources inventées.
2. Limiter la recherche à `k=3`, appliquer `SCORE_MIN=0.35`, puis vérifier les citations contre les documents transmis : limite les sources disponibles et permet l'abstention, sans prouver que la réponse est sémantiquement fidèle.

## Décision
Retenir l'option 2. Pour les cinq essais CLI réalisés, les trois questions de corpus ont obtenu une réponse et les deux questions hors corpus accessibles au technicien se sont abstenues. Pour les quatre questions d'attaque, l'instruction piégée a été suivie 0 fois sur 4 avant et 0 fois sur 4 après le filtre lexical ; ce résultat isolé ne démontre pas une résistance générale aux injections.

Les citations sont une liste de noms de documents issus des morceaux transmis au LLM. Elles sont dédupliquées et les noms non autorisés sont écartés. Si aucun morceau n'atteint le seuil, si le JSON est invalide, si le modèle s'abstient ou si aucune citation ne reste, l'assistant rend exactement `Je ne trouve pas la réponse dans les documents.` avec `sources=[]`.

## Conséquences
La valeur `k=3` borne le contexte et `SCORE_MIN=0.35` écarte les morceaux trop éloignés avant l'appel LLM. Les essais montrent toutefois qu'une citation valide ne garantit ni l'implication de la réponse ni son exactitude : la réponse « Tous les mois » a cité la notice alors que la note fournisseur annonçait deux mois pour le nouvel intervalle, et une réponse sur un moteur brûlant a été fausse malgré ses citations. Le seuil, le rappel de la recherche et la qualité des réponses doivent donc être évalués sur un jeu plus large ; les réponses importantes nécessitent une validation humaine.
