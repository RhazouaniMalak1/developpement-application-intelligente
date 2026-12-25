# Audit du jeu d'expédition

Le fichier `data/expeditions_kaggle.csv` a 10 999 lignes et 12 colonnes. Ce n'est plus le jeu servi par le projet. Chaque `ID` est unique. Aucune valeur manquante. Aucune ligne dupliquée.

La cible `Reached.on.Time_Y.N` vaut 1 quand le colis n'est pas arrivé à l'heure. Le taux est 59,7 %.

| Colonne | Valeurs distinctes | Lien observé avec le retard |
| --- | ---: | --- |
| ID | 10 999 | identifiant, exclu |
| Warehouse_block | 5 | taux entre 58,6 % et 60,2 % |
| Mode_of_Shipment | 3 | route 58,8 %, bateau 59,8 %, avion 60,2 % |
| Customer_care_calls | 6 | corrélation −0,067 |
| Customer_rating | 5 | corrélation 0,013 |
| Cost_of_the_Product | 215 | corrélation −0,074 |
| Prior_purchases | 8 | corrélation −0,056 |
| Product_importance | 3 | high 65,0 %, low 59,3 %, medium 59,0 % |
| Gender | 2 | F 59,4 %, M 59,9 % |
| Discount_offered | 65 | corrélation 0,397 |
| Weight_in_gms | 4 034 | corrélation −0,269 |
| Reached.on.Time_Y.N | 2 | cible |

Le poids n'agit pas comme une droite. De 2 000 à 4 000 g, 1 787 colis sur 1 788 sont en retard (99,9 %). De 4 000 à 6 000 g, le taux tombe à 43,1 %. Sous 2 000 g, il est de 67,8 %. Au-dessus de 6 000 g, il n'y a que 8 colis.

Aucune colonne n'est une date. On ne peut pas dire, à partir du fichier, si la note client et le nombre d'appels ont été enregistrés avant l'arrivée. L'entrepôt, le mode, le coût, le poids, la remise, l'importance, le genre et les achats précédents sont les champs que le schéma du projet GitHub présente comme connus à l'expédition. Le fichier ne contient pas l'horodatage qui le prouverait.

Les tables Olist, le délai promis, les États brésiliens et les avis n'existent pas dans ce jeu.
