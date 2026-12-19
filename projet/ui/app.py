import os

import httpx
import pandas as pd
import streamlit as st

import delivai.config as cfg
from delivai.client import APIError, DelivaiClient

NUM_FEATURES = [
    "Discount_offered",
    "Weight_in_gms",
    "Cost_of_the_Product",
    "Customer_care_calls",
    "Prior_purchases",
    "Customer_rating",
]


@st.cache_data
def charger_donnees(path_str: str) -> pd.DataFrame:
    return pd.read_csv(path_str)


st.set_page_config(page_title="DelivAI", layout="wide")
st.title("DelivAI — Prédiction de retard & Assistant RAG")

with st.sidebar:
    st.header("Connexion à l'API")
    api_url = st.text_input(
        "URL de l'API",
        value=os.getenv("DELIVAI_API_URL", "http://127.0.0.1:8000"),
    )
    api_key = st.text_input("Clé API (opérateur ou admin)", type="password")

onglet_donnees, onglet_pred, onglet_rag = st.tabs(
    ["Données", "Prédiction", "Assistant RAG"]
)

with onglet_donnees:
    if not cfg.DATA_PATH.exists():
        st.warning(f"Jeu de données introuvable : {cfg.DATA_PATH}")
    else:
        df = charger_donnees(str(cfg.DATA_PATH))
        c1, c2, c3 = st.columns(3)
        c1.metric("Commandes", len(df))
        c2.metric("Taux de retard", f"{df[cfg.TARGET].mean():.1%}")
        c3.metric("Remise moyenne", f"{df['Discount_offered'].mean():.1f} %")

        variable = st.selectbox("Variable à analyser", NUM_FEATURES)
        tranches = pd.cut(df[variable], bins=10)
        taux = df.groupby(tranches, observed=True)[cfg.TARGET].mean()
        taux.index = [round(i.mid, 1) for i in taux.index]
        st.caption(f"Taux de retard par tranche de {variable}")
        st.bar_chart(taux)

        df_plot = df.copy()
        df_plot["Statut"] = df_plot[cfg.TARGET].map(
            {1: "En retard", 0: "À l'heure"}
        )
        st.caption("Remise (%) vs Poids (g) selon le statut de livraison")
        st.scatter_chart(
            df_plot,
            x="Discount_offered",
            y="Weight_in_gms",
            color="Statut",
        )

with onglet_pred:
    with st.form("commande"):
        col1, col2 = st.columns(2)
        with col1:
            warehouse = st.selectbox("Bloc entrepôt", ["A", "B", "C", "D", "F"])
            mode = st.selectbox("Mode de transport", ["Flight", "Road", "Ship"])
            importance = st.selectbox("Importance", ["low", "medium", "high"])
            gender = st.selectbox("Genre client", ["F", "M"])
            rating = st.slider("Note client", 1, 5, 4)
        with col2:
            calls = st.slider("Appels service client", 0, 20, 3)
            prior = st.slider("Achats précédents", 0, 20, 3)
            cost = st.number_input("Coût du produit", min_value=1.0, value=200.0)
            discount = st.slider("Remise (%)", 0.0, 100.0, 15.0)
            weight = st.number_input("Poids (grammes)", min_value=1.0, value=2500.0)

        envoye = st.form_submit_button("Prédire le retard")

    if envoye:
        releve = {
            "Warehouse_block": warehouse,
            "Mode_of_Shipment": mode,
            "Customer_care_calls": calls,
            "Customer_rating": rating,
            "Cost_of_the_Product": float(cost),
            "Prior_purchases": prior,
            "Product_importance": importance,
            "Gender": gender,
            "Discount_offered": float(discount),
            "Weight_in_gms": float(weight),
        }
        client = DelivaiClient(base_url=api_url, api_key=api_key)
        try:
            res = client.predict(releve)
        except APIError as exc:
            st.warning(f"Erreur {exc.status_code} : {exc.detail}")
        except httpx.HTTPError:
            st.error("API injoignable : uvicorn est-il démarré ?")
        else:
            pct = round(res["late_probability"] * 100)
            st.metric("Probabilité de retard", f"{pct} %")
            if res["is_late"]:
                st.error(f"ALERTE RETARD (seuil {res['threshold']})")
            else:
                st.success(f"Livraison estimée à l'heure (seuil {res['threshold']})")

with onglet_rag:
    with st.form("assistant"):
        question = st.text_area(
            "Posez votre question (procédures, entrepôt, contrats)",
            max_chars=500,
            placeholder="Ex : Quel est le délai standard pour le mode Flight ?",
        )
        envoye_q = st.form_submit_button("Interroger l'assistant")

    if envoye_q:
        client = DelivaiClient(base_url=api_url, api_key=api_key)
        try:
            res = client.ask(question)
        except APIError as exc:
            st.warning(f"Erreur {exc.status_code} : {exc.detail}")
        except httpx.HTTPError:
            st.error("API injoignable : uvicorn est-il démarré ?")
        else:
            st.write(res["reponse"])
            if res["sources"]:
                st.caption("Sources : " + ", ".join(res["sources"]))