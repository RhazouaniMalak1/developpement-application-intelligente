"""Administration : réindexation de la base documentaire et supervision.

L'écran n'est proposé qu'au rôle administrateur renvoyé par le serveur ; la route
/v1/reindex reste de toute façon protégée côté API (403 pour un opérateur).
"""

import httpx
import streamlit as st

from delivai.client import APIError
from delivai_ui import components as ui
from delivai_ui import services as svc


def render() -> None:
    if not svc.is_admin():
        ui.empty_state(
            "lock",
            "Accès réservé à l'administrateur",
            "Cet espace n'est disponible qu'avec une clé administrateur.",
        )
        return

    h = svc.health()
    ui.section("Composants du service", "État des ressources chargées par l'API.")
    c1, c2, c3 = st.columns(3)
    c1.metric(":material/cloud_done: API", "En ligne" if h else "Hors ligne")
    c2.metric(":material/model_training: Modèle ML",
              "Chargé" if h and h.get("model_loaded") else "Absent")
    c3.metric(":material/library_books: Index RAG",
              "Chargé" if h and h.get("index_loaded") else "Absent")

    ui.section("Base documentaire", "Reconstruction de l'index de l'assistant IA.")
    with st.container(key="card-reindex"):
        ui.card_title(
            "sync",
            "Réindexer le corpus",
            "Relit tous les documents du corpus, écarte les phrases suspectes (tentatives "
            "d'injection de consignes), recalcule les embeddings et recharge l'index.",
        )
        ui.callout(
            "Opération coûteuse : elle sollicite le serveur d'embeddings (Ollama) pour "
            "l'ensemble des documents. L'assistant reste utilisable pendant le traitement.",
            "warning", "schedule",
        )
        ui.render("<div style='height:8px'></div>")
        if st.button("Lancer la réindexation", icon=":material/sync:", type="primary",
                     key="open_reindex"):
            _confirm_dialog()

    if st.session_state.get("reindex_confirmed"):
        st.session_state.reindex_confirmed = False
        _run_reindex()

    last = st.session_state.get("reindex_result")
    if last:
        _show_result(last)


@st.dialog("Confirmer la réindexation")
def _confirm_dialog() -> None:
    st.write(
        "L'index actuel sera remplacé par un index reconstruit à partir du corpus. "
        "Voulez-vous continuer ?"
    )
    c1, c2 = st.columns(2)
    if c1.button("Annuler", width="stretch", key="dlg_cancel"):
        st.rerun()
    if c2.button("Réindexer", type="primary", width="stretch", key="dlg_ok"):
        st.session_state.reindex_confirmed = True
        st.rerun()


def _run_reindex() -> None:
    client = svc.authed_client()
    try:
        with st.spinner("Réindexation du corpus en cours…"):
            res = client.reindex()
    except APIError as exc:
        if exc.status_code == 403:
            st.error("Accès refusé par le serveur : clé administrateur requise.", icon=":material/lock:")
        elif exc.status_code == 503:
            st.error(f"Serveur d'embeddings indisponible. {exc.detail}", icon=":material/cloud_off:")
        else:
            st.error(f"Erreur {exc.status_code} : {exc.detail}", icon=":material/error:")
        return
    except httpx.HTTPError:
        st.error("API injoignable : vérifiez que le serveur est démarré.", icon=":material/cloud_off:")
        return
    finally:
        client.http.close()
    st.session_state.reindex_result = res
    svc.refresh()
    st.toast("Index reconstruit avec succès", icon=":material/check_circle:")


def _show_result(res: dict) -> None:
    ui.section("Dernière réindexation", "Résultat renvoyé par l'API.")
    retirees = res.get("phrases_retirees", [])
    c1, c2 = st.columns(2)
    c1.metric(":material/segment: Extraits indexés", ui.fmt_int(res.get("nb_morceaux", 0)))
    c2.metric(":material/gpp_bad: Phrases écartées", ui.fmt_int(len(retirees)),
              help="Phrases détectées comme tentatives d'injection et exclues de l'index.")
    if retirees:
        with st.expander("Phrases écartées par le filtre anti-injection", icon=":material/shield:"):
            for phrase in retirees:
                st.text(phrase)

