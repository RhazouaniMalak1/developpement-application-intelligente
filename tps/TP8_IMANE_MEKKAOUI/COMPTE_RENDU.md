# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** G1 ·  **Membres :** Imane Mekkaoui ·  **Date :** 29/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
C:\Users\USER>ollama list
NAME                    ID              SIZE      MODIFIED
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    4 days ago
qwen2.5:1.5b            65ec06548149    986 MB    8 weeks ago
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
=================================== 18 failed, 55 passed, 4 warnings in 41.99s ====================================
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 1 / 5  ·  Avec :  5 / 5

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)





    def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    invite = consigne
    for _ in range(2):
        brut = llm(invite)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as exc:
            invite = f"{consigne}\n\nErreur précédente (corrige le JSON) :\n{exc}"
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
(.venv) PS C:\Users\USER\Downloads\Session10-tp8\maintai-starter-tp8> python -m maintai.llm "Compresseur C2 : bruit métallique au démarrage, rien d'urgent"
>> python -m maintai.llm "fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine"
>> python -m maintai.llm "convoyeur 4 à l'arrêt complet, la ligne est bloquée"
{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
{"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}
{"machine": "Convoyeur 4", "symptome": "arret", "urgence": 3, "temperature_c": null}
(.venv) PS C:\Users\USER\Downloads\Session10-tp8\maintai-starter-tp8> 
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Message : fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine
Réponse : {"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}
Ce qui est faux : Le JSON passe la validation (champs, types et bornes OK), mais le fond est incorrect : la machine devient "T1" au lieu de "tour T1", et l'urgence reste à 2 alors que la fuite s'aggrave et que la machine a déjà été arrêtée (plutôt une urgence 3).

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

Meilleur hit@1 : 30 mots (ou ex-aequo selon la taille des fiches). Un morceau court cible une seule idée (symptôme, valeur, étape), ce qui favorise la 1ʳᵉ place — à condition de ne pas couper une info utile comme le nom de la machine.



Meilleur hit@3 : 150 mots. Un bloc plus long garde machine, problème et action ensemble, donc la bonne info a plus de chances d'apparaître dans le top 3, même si le sens plus large peut parfois empêcher d'être classé #1.

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    if not mots:
        return []
    pas = taille - chevauchement
    morceaux = []
    for i in range(0, len(mots), pas):
        morceaux.append(" ".join(mots[i : i + taille]))
        if i + taille >= len(mots):
            break
    return morceaux



    def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    indices = np.argsort(scores)[::-1][:k]
    return [
        {
            "source": index.morceaux[i]["source"],
            "texte": index.morceaux[i]["texte"],
            "score": round(float(scores[i]), 3),
        }
        for i in indices
    ]

```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
(.venv) PS C:\Users\USER\Downloads\Session10-tp8\maintai-starter-tp8> python -m maintai.rag.index --taille 30 --chevauchement 8
>> python -m maintai.rag.evaluate
>> python -m maintai.rag.evaluate -k 1
111 morceaux de 30 mots (chevauchement 8), vecteurs de 1024 nombres, 62 s -> C:\Users\USER\Downloads\Session10-tp8\maintai-starter-tp8\index
hit@3 = 0.73 (11/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Il y a une flaque d'huile sous le tour, que faire ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 8 | 111| 62 | 0.53 (8/15) | 0.73 (11/15) |
| 150, 30| 22 | 48 | 0.67 (10/15 questions)| 0.87 (13/15) |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?
 
 Morceau rendu en 1re position (au lieu de la bonne procédure) :
`rapport_incident_2024_03.md` (score 0.594 : « # Rapport d'incident : presse 3, mars 2024 ## Faits Le 12 mars, la pre... »), alors que la procédure attendue `procedure_surchauffe.md` (« # Procédure : température excessive... ») n'arrive qu'en 2e position (score 0.530), ce qui fait rater la question en hit@1 (et même en hit@3 avec des morceaux de 30 mots).

Pourquoi :
La question cite « presse » et le mot courant « brûlant ». L'embedding rapproche donc plutôt le rapport d'incident sur la « presse 3 » (`rapport_incident_2024_03.md`) que la procédure générale `procedure_surchauffe.md`, qui parle de « température excessive » sans nommer la presse.

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

1. Pourquoi extraire_incident reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?

    Pourquoi : On injecte le LLM pour pouvoir le remplacer dans les tests. En local on branche Ollama ; dans les tests, un faux_llm répond tout de suite avec des réponses préparées, sans dépendre d'un vrai modèle.

    Dans la CI de GitHub : Les runners n'ont en général ni Ollama démarré, ni modèles téléchargés (ni GPU). Si extraire_incident appelait Ollama en dur, les tests échoueraient sur une erreur de connexion (ou seraient lents et non reproductibles).

2. Votre test test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?

Non. Le test s'appuie sur un faux_llm qui renvoie d'abord un JSON invalide, puis un JSON valide au 2ᵉ appel.
Il montre seulement que notre code détecte ValidationError et renvoie l'erreur au LLM. Il ne prouve pas qu'un vrai modèle (surtout un petit modèle local) saura corriger son JSON au deuxième essai.
3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?

Chaque modèle d'embedding place les textes dans son propre espace vectoriel (dimensions, axes et géométrie différents).
Comparer un vecteur issu d'un modèle A avec un vecteur issu d'un modèle B n'a aucun sens (et peut même planter si les dimensions diffèrent). Pour mesurer une distance question / morceaux, il faut le même espace des deux côtés.
4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?

Pas forcément — un score cosinus ne se lit jamais dans l'absolu.

    L'échelle dépend du modèle d'embedding (certains donnent souvent 0,30–0,60 pour une bonne correspondance, d'autres 0,70–0,90).

    Ce qui compte, c'est surtout le rang relatif : 0,40 peut être bon si les autres morceaux sont à 0,15

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

…

## 7. Ce qui reste flou

…
