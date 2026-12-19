# Procédure de gestion des retards de livraison

## Seuils d'alerte et délais par mode de transport
- **Flight (aérien) :** délai standard de 24 heures. Au-delà de 36 heures, déclencher une alerte prioritaire.
- **Road (routier) :** délai standard de 48 heures. Un retard supérieur à 24 heures nécessite un appel au transporteur.
- **Ship (maritime) :** délai standard de 7 jours. En cas de blocage portuaire, prévenir le client sous 48 heures.

## Actions en cas de probabilité de retard élevée (>= 50 %)
1. Vérifier l'importance du produit (`high`, `medium`, `low`).
2. Pour les commandes `high` ou avec plus de 4 appels service client (`Customer_care_calls`), basculer l'expédition en mode `Flight` si possible.
3. Envoyer un e-mail proactif au client avec un nouveau créneau estimé.