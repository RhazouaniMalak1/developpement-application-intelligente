# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** 1  ·  **Membres :** Najim Aya  ·  **Date :**23/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                       ID              SIZE      MODIFIED       
qwen2.5:1.5b               65ec06548149    986 MB    22 minutes ago    
qwen3-embedding:0.6b       ac6da0dfba84    639 MB    30 minutes ago    
nomic-embed-text:latest    0a109f422b47    274 MB    2 weeks ago       
qwen3-vl:2b-instruct       afc393e3572c    1.9 GB    3 weeks ago    
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
======================== 18 failed, 55 passed, 4 warnings in 69.14s (0:01:09) =========================
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 3/5 · Avec : 5/5  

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
    for tentative in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as exc:
            if tentative == 0:
                consigne = (
                    f"{consigne}\n\nRéponse invalide :\n{exc}\n"
                    "Corrige et renvoie uniquement un JSON valide."
                )
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
Message 1 ("la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin") — 22,55 s :
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}

Message 2 ("fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine") — 8,31 s :
{"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Pour le message « la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin », la réponse `{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}` est valide au sens du schéma Pydantic, mais elle est fausse sur le symptôme principal : le modèle a retenu `"vibration"` au lieu de `"surchauffe"` alors que le message met d'abord en avant la chauffe à 85 °C.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

150 mots aura le meilleur hit@3 et sera globalement le meilleur (plus de contexte, donc plus de chances de garder la réponse complète). 30 mots aura le meilleur hit@1 (morceaux plus ciblés, donc plus directs quand la question vise un fait précis).

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    if not mots:
        return []
    if len(mots) <= taille:
        return [" ".join(mots)]

    pas = taille - chevauchement
    morceaux: list[str] = []
    for debut in range(0, len(mots), pas):
        morceaux.append(" ".join(mots[debut : debut + taille]))
        if debut + taille >= len(mots):
            break
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    vecteur_q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ vecteur_q
    k_effectif = min(k, len(index.morceaux))
    indices = np.argsort(scores)[::-1][:k_effectif]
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
(.venv) PS C:\Users\ad\Downloads\Session10-tp8\maintai-starter-tp8> python -m maintai.rag.index --taille 30 --chevauchement 10
>> python -m maintai.rag.evaluate -k 1
>> python -m maintai.rag.evaluate
118 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 115 s -> C:\Users\ad\Downloads\Session10-tp8\maintai-starter-tp8\index
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
  ratée : Combien de temps faut-il pour recharger un chariot élévateur ?
hit@3 = 0.80 (12/15 questions)
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, chevauchement 10 | 118 | 115 | 0.53 (8/15) | 0.80 (12/15) |
| 150, chevauchement 30 | 22 | 70 | 0.67 (10/15) | 0.87 (13/15) |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

Pour « Où faut-il jeter les chiffons pleins d'huile ? », la recherche a rendu en premier manuel_atelier.md (score 0.434, extrait : les poubelles ordinaires. Les huiles usagées sont vidées dans la cuve ...), suivi de procedure_lubrification.md (0.369) et notice_tour.md (0.347). L'extrait commence déjà en milieu de phrase, ce qui suggère un découpage à taille fixe (150 mots, chevauchement 30) peu aligné sur les limites de phrases/sections ; de plus, la similarité cosinus sur le vocabulaire commun (huile, atelier) fait remonter des passages connexes plutôt que la réponse exacte attendue.

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?
   Recevoir le LLM en paramètre (injection de dépendance) permet de passer un faux modèle ou un *mock* dans les tests unitaires. Sans cela, la CI GitHub tenterait de contacter un serveur local (comme Ollama) indisponible sur le runner, ce qui ferait échouer les tests ou les rendrait lents et non déterministes.

2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?
   Non. Il prouve uniquement que la boucle de validation et de relance fonctionne sur un scénario contrôlé. Un vrai LLM peut répéter la même erreur de schéma, inventer un champ ou dériver sémantiquement malgré le message d'erreur.

3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?
   Chaque modèle projette le texte dans son propre espace vectoriel (dimension, métrique, conventions). Comparer un vecteur d'index produit par un modèle avec une question encodée par un autre modèle donne un produit scalaire sans signification fiable.

4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?
   C'est une correspondance faible à modérée (plutôt un signal à vérifier qu'une certitude). En similarité cosinus sur des embeddings texte, un score autour de 0,40 laisse souvent passer des extraits partiellement hors sujet ou tronqués (comme l'a montré la question ratée remontée à `0.434`).

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :


## 7. Ce qui reste flou

L'impact exact d'un découpage respectant les titres/sections Markdown plutôt qu'un nombre fixe de mots sur les questions courtes (chiffons huileux, dates d'intervention), ainsi que le calibrage d'un seuil de score minimal avant génération pour éviter de répondre sur un contexte à 0.40.
