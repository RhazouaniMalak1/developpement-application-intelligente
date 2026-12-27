"""Interface Streamlit DelivAI : tableau de bord, prédiction, assistant, historique.

Lancement, depuis le dossier projet_github :
    python -m streamlit run ui/app.py
"""
import json
import os
from datetime import datetime

import httpx
import pandas as pd
import streamlit as st

from delivai.client import APIError, DelivaiClient
import delivai.config as cfg
from delivai.config import FEATURES, TARGET
from delivai.libelles import (
    NOMS_ETATS,
    NOMS_PAIEMENTS,
    NOMS_VARIABLES,
    nom_categorie,
)
from delivai.referentiel import CATEGORIES, ETATS, JOURS, PAIEMENTS

PHRASE_ALERTE = "Alerte : la commande est à vérifier. Suivez la procédure « Que faire si la commande est à vérifier »."
PHRASE_SANS_ALERTE = "Pas d'alerte : le score reste sous le seuil. La commande n'est pas signalée."

NUMERIQUES = [
    "delai_promis_jours",
    "meme_etat",
    "nb_articles",
    "prix_total",
    "frais_port",
    "poids_g",
]

STYLE = """
<style>
  .stApp, [data-testid="stHeader"], [data-testid="stToolbar"] {
    background: #f4f7fb !important;
    color: #0f172a !important;
  }
  [data-testid="stMain"],
  [data-testid="stMain"] p,
  [data-testid="stMain"] span,
  [data-testid="stMain"] label,
  [data-testid="stMain"] li,
  [data-testid="stMain"] h1,
  [data-testid="stMain"] h2,
  [data-testid="stMain"] h3,
  [data-testid="stMetricLabel"],
  [data-testid="stMetricLabel"] *,
  [data-testid="stMetricValue"],
  [data-testid="stMetricValue"] * {
    color: #0f172a !important;
  }
  section[data-testid="stSidebar"] { background: #0b1f4b !important; }
  section[data-testid="stSidebar"] * { color: #f8fafc; }
  section[data-testid="stSidebar"] input,
  section[data-testid="stSidebar"] [data-baseweb="input"],
  section[data-testid="stSidebar"] [data-baseweb="base-input"] {
    color: #0f172a !important;
    background: #ffffff !important;
  }
  section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #dbe4f0; }
  div[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #e6edf5;
    border-radius: 14px;
    padding: 12px 14px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
  }
  div[data-testid="stForm"], div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #ffffff;
    border-radius: 14px;
  }
  .stButton > button[kind="primary"], .stFormSubmitButton > button {
    background: #1d4ed8;
    color: white !important;
    border: 0;
    border-radius: 10px;
  }
  h1, h2, h3 { color: #0f172a; }
  @media (max-width: 768px) {
    div[data-testid="stAppViewContainer"]:has(section[data-testid="stSidebar"] button[aria-label="Collapse sidebar"]) {
      flex-direction: column !important;
      align-items: stretch !important;
    }
    section[data-testid="stSidebar"]:has(button[aria-label="Collapse sidebar"]) {
      width: 100% !important;
      min-width: 100% !important;
      max-width: 100% !important;
      height: auto !important;
      transform: none !important;
    }
    section[data-testid="stSidebar"]:has(button[aria-label="Collapse sidebar"]) > div {
      width: 100% !important;
    }
    div[data-testid="stAppViewContainer"]:has(section[data-testid="stSidebar"] button[aria-label="Collapse sidebar"]) [data-testid="stMain"] {
      position: relative !important;
      top: auto !important;
      left: auto !important;
      width: 100% !important;
    }
  }
</style>
"""


def message_erreur(erreur: Exception) -> str:
    texte = str(erreur)
    if "timed out" in texte.lower() or "timeout" in texte.lower():
        return "L'assistant a mis trop de temps à répondre. Réessayez dans un instant."
    if "401" in texte:
        return "La clé est absente ou incorrecte. Demandez-la à un responsable."
    if "403" in texte:
        return "Cette action est réservée au responsable."
    if "503" in texte:
        return "Le service n'est pas prêt. Réessayez dans un instant."
    return texte


@st.cache_data
def charger(chemin) -> pd.DataFrame:
    return pd.read_csv(chemin)


def limites_du_modele(df: pd.DataFrame) -> tuple[str, str, str] | None:
    info_path = cfg.MODELS_DIR / "model_info.json"
    if not info_path.exists() or "date_achat" not in df.columns:
        return None
    info = json.loads(info_path.read_text(encoding="utf-8"))
    precision = float(info["metrics_test"]["precision"])
    ordre = pd.to_datetime(df["date_achat"]).argsort()
    periode = df.iloc[ordre]
    coupe = int(len(periode) * (1 - cfg.TEST_SIZE))
    taux_train = float(periode.iloc[:coupe][TARGET].mean())
    taux_test = float(periode.iloc[coupe:][TARGET].mean())
    return (
        f"{precision:.3f}".replace(".", ","),
        f"{taux_train * 100:.1f}".replace(".", ","),
        f"{taux_test * 100:.1f}".replace(".", ","),
    )


def client_courant() -> DelivaiClient:
    return DelivaiClient(st.session_state.url_api, api_key=st.session_state.cle_api)


def role_courant() -> str | None:
    if not st.session_state.cle_api:
        return None
    try:
        return client_courant().session()["role"]
    except (APIError, httpx.HTTPError):
        return None


def lire_estimations() -> list[dict] | None:
    if not st.session_state.cle_api:
        return None
    try:
        return client_courant().predictions()
    except (APIError, httpx.HTTPError):
        return None


def formater_date(valeur: str) -> str:
    try:
        return datetime.fromisoformat(valeur).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return valeur


def libelle_commande(commande: dict) -> dict:
    return {
        "Délai promis (jours)": commande.get("delai_promis_jours"),
        "État du client": NOMS_ETATS.get(str(commande.get("etat_client")), commande.get("etat_client")),
        "État du vendeur": NOMS_ETATS.get(str(commande.get("etat_vendeur")), commande.get("etat_vendeur")),
        "Même État": "Oui" if commande.get("meme_etat") == 1 else "Non",
        "Catégorie": nom_categorie(str(commande.get("categorie", ""))),
        "Nombre d'articles": commande.get("nb_articles"),
        "Prix total (réais)": commande.get("prix_total"),
        "Frais de port (réais)": commande.get("frais_port"),
        "Poids (grammes)": commande.get("poids_g"),
        "Paiement": NOMS_PAIEMENTS.get(str(commande.get("type_paiement")), commande.get("type_paiement")),
        "Jour": commande.get("jour_semaine"),
    }


def libelle_statut_reel(valeur) -> str:
    if valeur is None:
        return "Non disponible"
    return "Livré en retard" if int(valeur) == 1 else "Livré à temps"


def tableau_estimations(lignes: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Date et heure": formater_date(ligne["date"]),
                "Identifiant": ligne["id"],
                "Score": f"{float(ligne['late_probability']) * 100:.1f} %",
                "Résultat": "À vérifier" if ligne["is_late"] else "Sous le seuil",
                "Statut réel": libelle_statut_reel(ligne.get("statut_reel")),
            }
            for ligne in lignes
        ]
    )


def page_tableau() -> None:
    st.title("Tableau de bord")
    st.caption("Les chiffres viennent des commandes déjà livrées et des estimations enregistrées. Aucun chiffre n'est inventé.")

    estimations = lire_estimations()
    if cfg.DATA_PATH.exists():
        df = charger(cfg.DATA_PATH)
        retards = int(df[TARGET].sum())
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Commandes livrées", f"{len(df):,}".replace(",", " "))
        if estimations is None:
            c2.metric("Estimations enregistrées", "Clé requise")
            c4.metric("Commandes à vérifier", "Clé requise")
        else:
            signalees = sum(1 for ligne in estimations if ligne["is_late"])
            c2.metric("Estimations enregistrées", str(len(estimations)))
            c4.metric("Commandes à vérifier", str(signalees))
        c3.metric("Retards réellement constatés", f"{retards:,}".replace(",", " "))
        st.caption(
            "Les commandes livrées et les retards constatés viennent du fichier historique. "
            "Les estimations et les commandes à vérifier viennent du journal des prédictions. "
            "Une commande à vérifier est une estimation dont le score atteint le seuil."
        )

        limites = limites_du_modele(df)
        if limites:
            precision, taux_train, taux_test = limites
            st.write(
                f"Précision de test : {precision}. "
                "Sur le test, la plupart des alertes ne correspondaient pas à un retard réel."
            )
            st.write(
                f"Part de retards : {taux_train} % sur la période d'entraînement, "
                f"{taux_test} % sur la période de test."
            )

        st.subheader("Évolution des retards constatés")
        evolution = df.copy()
        evolution["periode"] = pd.to_datetime(evolution["date_achat"]).dt.to_period("M").astype(str)
        taux = evolution.groupby("periode", observed=False)[TARGET].mean() * 100
        st.line_chart(taux.rename("Taux de retard (%)"))
        st.caption("Chaque point est le pourcentage de commandes livrées en retard pendant le mois d'achat.")

        st.subheader("Où le retard est le plus fréquent")
        variable = st.selectbox(
            "Comparer selon",
            FEATURES,
            format_func=lambda code: NOMS_VARIABLES.get(code, code),
        )
        if variable in NUMERIQUES:
            analyse = df.copy()
            analyse["tranche"] = pd.cut(analyse[variable], bins=5)
            taux_variable = analyse.groupby("tranche", observed=False)[TARGET].mean() * 100
            taux_variable.index = taux_variable.index.astype(str)
        else:
            taux_variable = (
                df.groupby(variable, observed=False)[TARGET].mean().sort_values(ascending=False) * 100
            )
            if variable == "categorie":
                taux_variable.index = [nom_categorie(str(code)) for code in taux_variable.index]
            elif variable in {"etat_client", "etat_vendeur"}:
                taux_variable.index = [NOMS_ETATS.get(str(code), str(code)) for code in taux_variable.index]
            elif variable == "type_paiement":
                taux_variable.index = [NOMS_PAIEMENTS.get(str(code), str(code)) for code in taux_variable.index]
            elif variable == "meme_etat":
                taux_variable.index = [
                    "Même État" if str(code) == "1" else "Autre État" for code in taux_variable.index
                ]
        st.bar_chart(taux_variable)
        st.caption("La hauteur de chaque barre est le pourcentage de commandes en retard.")
    else:
        st.warning(f"Jeu de données introuvable : {cfg.DATA_PATH}")

    st.subheader("Répartition des estimations par résultat")
    if estimations is None:
        st.info("Indiquez la clé pour lire les estimations enregistrées.")
    elif not estimations:
        st.info("Aucune estimation n'est encore enregistrée.")
    else:
        repartition = pd.Series(
            {
                "Sous le seuil": sum(1 for ligne in estimations if not ligne["is_late"]),
                "À vérifier": sum(1 for ligne in estimations if ligne["is_late"]),
            }
        )
        st.bar_chart(repartition)
        st.subheader("Historique récent des prédictions")
        recentes = list(reversed(estimations[-8:]))
        st.dataframe(tableau_estimations(recentes), hide_index=True, use_container_width=True)

    st.subheader("Assistant DelivAI")
    st.write(
        "L'assistant explique les procédures à partir des documents de l'équipe. "
        "Ouvrez la page Assistant RAG pour poser une question."
    )
    if st.session_state.echanges:
        dernier = st.session_state.echanges[-1]
        st.caption("Dernière réponse")
        st.write(dernier["reponse"])


def page_prediction() -> None:
    st.title("Prédiction")
    st.write(
        "Renseignez seulement ce qui est connu au moment de l'achat. "
        "Si le score atteint 60 %, la commande est à vérifier. "
        "Ce score n'est pas une chance exacte de retard."
    )
    with st.form("commande"):
        gauche, droite = st.columns(2)
        with gauche:
            delai = st.slider("Délai promis au client (jours)", 1, 365, 24)
            etat_client = st.selectbox(
                "État du client",
                ETATS,
                index=ETATS.index("SP"),
                format_func=lambda code: NOMS_ETATS.get(code, code),
            )
            etat_vendeur = st.selectbox(
                "État du vendeur",
                ETATS,
                index=ETATS.index("SP"),
                format_func=lambda code: NOMS_ETATS.get(code, code),
            )
            categorie = st.selectbox(
                "Catégorie du produit",
                CATEGORIES,
                index=CATEGORIES.index("housewares"),
                format_func=nom_categorie,
            )
        with droite:
            nb_articles = st.number_input("Nombre d'articles", 1, 100, 1)
            prix = st.number_input("Prix total (réais)", 0.0, 50000.0, 29.99)
            frais = st.number_input("Frais de port (réais)", 0.0, 2000.0, 8.72)
            poids = st.number_input("Poids total (grammes)", 0.0, 200000.0, 500.0)
            paiement = st.selectbox(
                "Moyen de paiement",
                PAIEMENTS,
                index=PAIEMENTS.index("credit_card"),
                format_func=lambda code: NOMS_PAIEMENTS.get(code, code),
            )
            jour = st.selectbox("Jour de la commande", JOURS)
        envoyer = st.form_submit_button("Analyser la commande", type="primary")

    if not envoyer:
        return
    commande = {
        "delai_promis_jours": int(delai),
        "etat_client": etat_client,
        "etat_vendeur": etat_vendeur,
        "meme_etat": int(etat_client == etat_vendeur),
        "categorie": categorie,
        "nb_articles": int(nb_articles),
        "prix_total": float(prix),
        "frais_port": float(frais),
        "poids_g": float(poids),
        "type_paiement": paiement,
        "jour_semaine": jour,
    }
    try:
        resultat = client_courant().predict(commande)
    except APIError as erreur:
        st.error(message_erreur(erreur))
        return
    except httpx.HTTPError:
        st.error("Impossible de joindre l'API. Démarrez-la, puis vérifiez l'adresse dans la barre de gauche.")
        return

    score = float(resultat["late_probability"])
    seuil = float(resultat["threshold"])
    st.metric("Score de retard", f"{score * 100:.1f} %")
    st.write(f"Seuil d'alerte : {seuil * 100:.0f} %.")
    st.caption(
        "Ce pourcentage sert à classer la commande. "
        "Il ne veut pas dire que la commande a exactement cette chance d'être en retard."
    )
    if resultat["is_late"]:
        st.error(PHRASE_ALERTE)
    else:
        st.success(PHRASE_SANS_ALERTE)
    st.subheader("Informations utilisées")
    st.dataframe(
        pd.DataFrame(
            [{"Information": nom, "Valeur": valeur} for nom, valeur in libelle_commande(commande).items()]
        ),
        hide_index=True,
        use_container_width=True,
    )


def page_assistant() -> None:
    st.title("Assistant RAG")
    st.write(
        "Posez une question comme vous la poseriez à un collègue. "
        "L'assistant explique la démarche à partir des documents de l'équipe. "
        "Les montants des pénalités restent réservés au responsable."
    )
    for echange in st.session_state.echanges:
        with st.chat_message("user"):
            st.write(echange["question"])
        with st.chat_message("assistant"):
            st.markdown(echange["reponse"])
            if echange.get("citations"):
                with st.expander("Documents utilisés"):
                    for citation in echange["citations"]:
                        st.markdown(f"**{citation['titre']}** — {citation['section']}")
                        st.caption(citation["passage"])

    question = st.chat_input("Posez votre question")
    if not question:
        return
    try:
        historique = [
            {"question": echange["question"], "reponse": echange["reponse"]}
            for echange in st.session_state.echanges[-3:]
        ]
        resultat = client_courant().ask(question.strip(), historique)
        st.session_state.echanges.append(
            {
                "question": question.strip(),
                "reponse": resultat["reponse"],
                "citations": resultat.get("citations", []),
            }
        )
        st.rerun()
    except APIError as erreur:
        st.error(message_erreur(erreur))
    except httpx.HTTPError:
        st.error("L'assistant n'a pas répondu à temps. Réessayez dans un instant.")


def page_historique() -> None:
    st.title("Historique")
    st.write(
        "Ces lignes sont des estimations enregistrées. "
        "Le statut réel reste non disponible tant que la livraison n'a pas été constatée."
    )
    if not st.session_state.cle_api:
        st.info("Indiquez la clé pour lire l'historique des prédictions.")
        return
    filtre = st.radio("Résultat", ["Toutes", "À vérifier", "Sous le seuil"], horizontal=True)
    alerte = {"Toutes": None, "À vérifier": True, "Sous le seuil": False}[filtre]
    try:
        lignes = client_courant().predictions(alerte)
    except APIError as erreur:
        st.error(message_erreur(erreur))
        return
    except httpx.HTTPError:
        st.error("Impossible de joindre l'API. Démarrez-la, puis vérifiez l'adresse dans la barre de gauche.")
        return
    if not lignes:
        st.info("Aucune estimation pour ce filtre.")
        return
    dates = [datetime.fromisoformat(ligne["date"]).date() for ligne in lignes]
    debut, fin = min(dates), max(dates)
    if debut != fin:
        debut, fin = st.slider(
            "Période",
            min_value=debut,
            max_value=fin,
            value=(debut, fin),
        )
    else:
        st.caption(f"Toutes les estimations affichées datent du {debut.strftime('%d/%m/%Y')}.")
    visibles = [
        ligne
        for ligne in lignes
        if debut <= datetime.fromisoformat(ligne["date"]).date() <= fin
    ]
    st.dataframe(tableau_estimations(visibles), hide_index=True, use_container_width=True)
    if not visibles:
        return
    choix = st.selectbox("Voir le détail", [ligne["id"] for ligne in visibles])
    detail = next(ligne for ligne in visibles if ligne["id"] == choix)
    st.dataframe(
        pd.DataFrame(
            [{"Information": nom, "Valeur": valeur} for nom, valeur in libelle_commande(detail["commande"]).items()]
        ),
        hide_index=True,
        use_container_width=True,
    )
    st.write(f"Statut réel : {libelle_statut_reel(detail.get('statut_reel'))}")
    st.caption("Indiquez le résultat seulement après la livraison. Ce n'est pas le score du modèle.")
    gauche, droite = st.columns(2)
    if gauche.button("Marquer livré à temps"):
        try:
            client_courant().enregistrer_statut(detail["id"], 0)
            st.rerun()
        except APIError as erreur:
            st.error(message_erreur(erreur))
        except httpx.HTTPError:
            st.error("Impossible de joindre l'API. Démarrez-la, puis vérifiez l'adresse dans la barre de gauche.")
    if droite.button("Marquer livré en retard"):
        try:
            client_courant().enregistrer_statut(detail["id"], 1)
            st.rerun()
        except APIError as erreur:
            st.error(message_erreur(erreur))
        except httpx.HTTPError:
            st.error("Impossible de joindre l'API. Démarrez-la, puis vérifiez l'adresse dans la barre de gauche.")


def page_documents() -> None:
    st.title("Documents")
    st.write("Seuls les documents autorisés pour votre clé sont affichés.")
    if not st.session_state.cle_api:
        st.info("Indiquez la clé pour consulter les documents.")
        return
    try:
        documents = client_courant().documents()
    except APIError as erreur:
        st.error(message_erreur(erreur))
        return
    except httpx.HTTPError:
        st.error("Impossible de joindre l'API. Démarrez-la, puis vérifiez l'adresse dans la barre de gauche.")
        return
    if not documents:
        st.info("Aucun document disponible.")
        return
    titres = {doc["titre"]: doc for doc in documents}
    choix = st.selectbox("Document", list(titres))
    document = titres[choix]
    acces = "Réservé au responsable" if document["acces"] == "admin" else "Accessible à l'équipe"
    st.caption(f"{document['fichier']} — {acces}")
    st.markdown(document["contenu"])


def page_administration() -> None:
    st.title("Administration")
    st.write(
        "Cette page est réservée au responsable. "
        "La mise à jour relit les documents et reconstruit l'index de l'assistant."
    )
    if st.button("Mettre à jour les documents", type="primary"):
        try:
            resultat = client_courant().reindex()
            st.success(f"Documents mis à jour : {resultat['nb_morceaux']} passages.")
        except APIError as erreur:
            st.error(message_erreur(erreur))
        except httpx.HTTPError:
            st.error("La mise à jour n'a pas abouti. Réessayez dans un instant.")


st.set_page_config(page_title="DelivAI", layout="wide", page_icon="📦")
st.markdown(STYLE, unsafe_allow_html=True)

def effacer_echanges() -> None:
    st.session_state.echanges = []


if "echanges" not in st.session_state:
    effacer_echanges()

with st.sidebar:
    st.markdown("### DelivAI")
    st.caption("Aide logistique pour les commandes Olist.")
    st.session_state.url_api = st.text_input(
        "Adresse de l'API",
        value=os.getenv("DELIVAI_API_URL", "http://127.0.0.1:8000"),
        on_change=effacer_echanges,
    )
    st.session_state.cle_api = st.text_input(
        "Clé API", value="", type="password", on_change=effacer_echanges
    )
    role = role_courant()
    if role == "admin":
        st.caption("Rôle : responsable")
    elif role == "operateur":
        st.caption("Rôle : opérateur")
    elif st.session_state.cle_api:
        st.caption("Clé non reconnue, ou API arrêtée.")
    else:
        st.caption("Indiquez la clé pour les prédictions, l'assistant et les documents.")

pages = [
    st.Page(page_tableau, title="Tableau de bord", icon=":material/home:", default=True),
    st.Page(page_prediction, title="Prédiction", icon=":material/query_stats:"),
    st.Page(page_assistant, title="Assistant RAG", icon=":material/chat:"),
    st.Page(page_historique, title="Historique", icon=":material/history:"),
    st.Page(page_documents, title="Documents", icon=":material/description:"),
]
if role == "admin":
    pages.append(st.Page(page_administration, title="Administration", icon=":material/settings:"))

navigation = st.navigation(pages)
navigation.run()
