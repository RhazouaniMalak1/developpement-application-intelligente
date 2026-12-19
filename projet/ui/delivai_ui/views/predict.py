"""Prédiction : saisie guidée d'une expédition et lecture du résultat.

Les bornes des champs reprennent exactement celles du schéma ``ShipmentReading``
(delivai/api/schemas.py) ; le serveur reste l'autorité de validation.
"""

from datetime import datetime

import httpx
import pandas as pd
import streamlit as st

from delivai.client import APIError
from delivai_ui import components as ui
from delivai_ui import services as svc
from delivai_ui import shell, theme
from delivai_ui.labels import (
    FEATURE_LABELS,
    GENDER_LABELS,
    IMPORTANCE_LABELS,
    MODE_LABELS,
    display_value,
)

# Marge autour du seuil de décision considérée comme « zone d'incertitude ».
# Lecture purement indicative du résultat : elle ne modifie pas la décision du modèle.
UNCERTAINTY_MARGIN = 0.15

PROCEDURE_QUESTION = "Quelles actions mener lorsqu'une livraison risque d'être en retard ?"


def render() -> None:
    if not shell.require_connection("La prédiction de retard"):
        return

    form_col, result_col = st.columns([7, 5], gap="large")
    with form_col:
        releve = _form()
    if releve is not None:
        _submit(releve)
    with result_col:
        _result()
    _history()


# --- Formulaire ------------------------------------------------------------------
def _form() -> dict | None:
    with st.form("commande", border=False):
        with st.container(key="card-shipment"):
            ui.card_title("local_shipping", "Expédition", "Origine, transport et colis.")
            c1, c2 = st.columns([1, 1])
            warehouse = c1.selectbox(
                FEATURE_LABELS["Warehouse_block"],
                ["A", "B", "C", "D", "F"],
                index=3,
                format_func=lambda b: f"Bloc {b}",
                help="Bloc de préparation d'où part la commande.",
            )
            weight = c2.number_input(
                FEATURE_LABELS["Weight_in_gms"],
                min_value=1.0,
                max_value=1_000_000.0,
                value=2500.0,
                step=100.0,
                format="%.0f",
                help="Poids total du colis en grammes (1 g à 1 tonne).",
            )
            mode = st.segmented_control(
                FEATURE_LABELS["Mode_of_Shipment"],
                list(MODE_LABELS),
                default="Flight",
                format_func=lambda m: MODE_LABELS[m],
                required=True,
                width="stretch",
            )

        with st.container(key="card-product"):
            ui.card_title("inventory_2", "Produit & commande", "Valeur, remise et priorité.")
            c1, c2 = st.columns(2)
            cost = c1.number_input(
                FEATURE_LABELS["Cost_of_the_Product"],
                min_value=0.01,
                max_value=100_000.0,
                value=200.0,
                step=10.0,
                format="%.2f",
                help="Coût unitaire du produit (strictement positif, 100 000 max).",
            )
            discount = c2.slider(
                FEATURE_LABELS["Discount_offered"],
                min_value=0.0,
                max_value=100.0,
                value=15.0,
                step=1.0,
                format="%.0f %%",
                help="Remise accordée sur la commande, en pourcentage.",
            )
            importance = st.segmented_control(
                FEATURE_LABELS["Product_importance"],
                list(IMPORTANCE_LABELS),
                default="medium",
                format_func=lambda i: IMPORTANCE_LABELS[i],
                required=True,
                width="stretch",
            )

        with st.container(key="card-customer"):
            ui.card_title("person", "Client", "Historique et relation client.")
            c1, c2 = st.columns(2)
            calls = c1.number_input(
                FEATURE_LABELS["Customer_care_calls"],
                min_value=0, max_value=50, value=3, step=1,
                help="Nombre d'appels passés au service client pour cette commande (0 à 50).",
            )
            prior = c2.number_input(
                FEATURE_LABELS["Prior_purchases"],
                min_value=0, max_value=500, value=3, step=1,
                help="Nombre de commandes déjà passées par ce client (0 à 500).",
            )
            c3, c4 = st.columns([3, 2])
            with c3:
                rating = st.segmented_control(
                    FEATURE_LABELS["Customer_rating"],
                    [1, 2, 3, 4, 5],
                    default=4,
                    format_func=lambda n: f"{n} ★",
                    required=True,
                    width="stretch",
                    help="Note de satisfaction attribuée par le client (1 à 5).",
                )
            with c4:
                gender = st.segmented_control(
                    FEATURE_LABELS["Gender"],
                    list(GENDER_LABELS),
                    default="F",
                    format_func=lambda g: GENDER_LABELS[g],
                    required=True,
                    width="stretch",
                )

        envoye = st.form_submit_button(
            "Analyser la livraison",
            type="primary",
            icon=":material/analytics:",
            width="stretch",
        )

    if not envoye:
        return None
    manquants = [
        FEATURE_LABELS[k]
        for k, v in {
            "Mode_of_Shipment": mode,
            "Product_importance": importance,
            "Customer_rating": rating,
            "Gender": gender,
        }.items()
        if v is None
    ]
    if manquants:
        st.error("Champs à compléter : " + ", ".join(manquants), icon=":material/error:")
        return None
    return {
        "Warehouse_block": warehouse,
        "Mode_of_Shipment": mode,
        "Customer_care_calls": int(calls),
        "Customer_rating": int(rating),
        "Cost_of_the_Product": float(cost),
        "Prior_purchases": int(prior),
        "Product_importance": importance,
        "Gender": gender,
        "Discount_offered": float(discount),
        "Weight_in_gms": float(weight),
    }


def _submit(releve: dict) -> None:
    client = svc.authed_client()
    try:
        with st.spinner("Analyse de l'expédition en cours…"):
            res = client.predict(releve)
    except APIError as exc:
        if exc.status_code == 401:
            svc.disconnect()
            st.error("Session expirée ou clé révoquée : reconnectez-vous.", icon=":material/lock:")
        elif exc.status_code == 422:
            st.error("Données refusées par le serveur : vérifiez les valeurs saisies.",
                     icon=":material/error:")
            with st.expander("Détail de la validation"):
                st.code(exc.detail, language=None)
        elif exc.status_code == 503:
            st.error(f"Service de prédiction indisponible. {exc.detail}", icon=":material/cloud_off:")
        else:
            st.error(f"Erreur {exc.status_code} : {exc.detail}", icon=":material/error:")
        return
    except httpx.HTTPError:
        st.error("API injoignable : vérifiez que le serveur est démarré.", icon=":material/cloud_off:")
        return
    finally:
        client.http.close()

    entry = {"input": releve, "result": res, "at": datetime.now().strftime("%H:%M:%S")}
    st.session_state.last_prediction = entry
    st.session_state.pred_history = [entry, *st.session_state.pred_history][:20]
    svc.load_journal.clear()
    st.toast("Analyse terminée", icon=":material/check_circle:")


# --- Résultat --------------------------------------------------------------------------
def _risk(p: float, threshold: float) -> tuple[str, str, str]:
    """(libellé, ton, icône) — lecture de l'écart au seuil, sans recalcul du modèle."""
    if abs(p - threshold) < UNCERTAINTY_MARGIN:
        return "Zone d'incertitude", "warning", "help"
    if p >= threshold:
        return "Risque élevé", "danger", "priority_high"
    return "Risque faible", "success", "verified"


def _result() -> None:
    entry = st.session_state.last_prediction
    if entry is None:
        ui.empty_state(
            "query_stats",
            "Aucune analyse pour le moment",
            "Renseignez les caractéristiques de l'expédition puis lancez l'analyse : "
            "le résultat s'affichera ici.",
        )
        ui.callout(
            "Le modèle compare une <b>probabilité de retard</b> à un <b>seuil de décision</b> : "
            "au-delà du seuil, l'expédition est signalée comme à risque.",
            "info", "lightbulb",
        )
        return

    res = entry["result"]
    p = float(res["late_probability"])
    threshold = float(res["threshold"])
    late = bool(res["is_late"])
    risk_label, risk_tone, risk_icon = _risk(p, threshold)
    color = theme.DANGER if late else theme.SUCCESS

    status = "Retard probable" if late else "Livraison à l'heure"
    status_icon = "schedule" if late else "task_alt"
    phrase = (
        "Le modèle estime que cette expédition risque d'arriver en retard."
        if late else
        "Le modèle estime que cette expédition devrait arriver dans les délais."
    )
    ui.render(
        f'<div class="dv-result {"late" if late else "ontime"} dv-fade">'
        '<div class="dv-result-head">'
        f'<div style="display:flex;justify-content:space-between;align-items:center">'
        f"{ui.pill(risk_label, risk_tone, risk_icon)}"
        f'<span style="font-size:12px;color:{theme.SLATE}">Analyse de {ui.esc(entry["at"])}</span></div>'
        f'<div class="dv-result-status">{ui.icon(status_icon)}{status}</div>'
        f'<div class="dv-card-desc" style="margin-bottom:0">{phrase}</div>'
        "</div>"
        '<div class="dv-result-body">'
        '<div class="dv-prob-label">Probabilité de retard estimée par le modèle</div>'
        f'<div class="dv-prob-value">{round(p * 100)}<small>%</small></div>'
        '<div class="dv-gauge">'
        f'<div class="dv-gauge-fill" style="width:{p * 100:.1f}%;background:{color}"></div>'
        f'<div class="dv-gauge-mark" style="left:calc({threshold * 100:.1f}% - 1px)" '
        f'title="Seuil de décision"></div></div>'
        '<div class="dv-gauge-scale"><span>0 %</span>'
        f"<span>Seuil de décision · {round(threshold * 100)} %</span><span>100 %</span></div>"
        "</div></div>"
    )

    if risk_tone == "warning":
        ui.callout(
            "<b>Résultat proche du seuil.</b> La probabilité est à moins de "
            f"{round(UNCERTAINTY_MARGIN * 100)} points du seuil de décision : à traiter avec "
            "prudence et à croiser avec votre connaissance du terrain.",
            "warning", "help",
        )
    ui.callout(
        "Il s'agit d'une <b>probabilité estimée</b>, et non d'un indice de confiance du modèle. "
        "Ce résultat est une aide à la décision et ne constitue pas une garantie de délai.",
        "info", "info",
    )

    ui.render(f'<div class="dv-section" style="margin:18px 0 8px"><div><h3>Prochaines étapes</h3>'
              f'<p>{"Appliquez la procédure de gestion des retards." if late else "Aucune alerte : traitement standard."}</p></div></div>')
    a1, a2 = st.columns(2)
    a1.button(
        "Procédure retards" if late else "Consulter les procédures",
        icon=":material/forum:",
        key="to_assistant",
        on_click=_ask_procedure,
        type="primary" if late else "secondary",
        width="stretch",
        help="Ouvre l'assistant IA et interroge la documentation interne.",
    )
    a2.button(
        "Nouvelle analyse",
        icon=":material/restart_alt:",
        key="new_analysis",
        on_click=_reset,
        width="stretch",
    )

    with st.expander("Récapitulatif des données transmises", icon=":material/list_alt:"):
        ui.render(ui.kv_list([
            (FEATURE_LABELS[k], display_value(k, v)) for k, v in entry["input"].items()
        ]))


def _ask_procedure() -> None:
    st.session_state.pending_question = PROCEDURE_QUESTION
    st.session_state.page = "assistant"


def _reset() -> None:
    st.session_state.last_prediction = None


def _history() -> None:
    hist = st.session_state.pred_history
    if len(hist) < 2:
        return
    ui.section("Analyses de la session", "Vos dernières analyses, de la plus récente à la plus ancienne.")
    table = pd.DataFrame(
        {
            "Heure": [h["at"] for h in hist],
            "Bloc": [h["input"]["Warehouse_block"] for h in hist],
            "Mode": [MODE_LABELS[h["input"]["Mode_of_Shipment"]] for h in hist],
            "Importance": [IMPORTANCE_LABELS[h["input"]["Product_importance"]] for h in hist],
            "Remise": [display_value("Discount_offered", h["input"]["Discount_offered"]) for h in hist],
            "Poids": [display_value("Weight_in_gms", h["input"]["Weight_in_gms"]) for h in hist],
            "Probabilité": [float(h["result"]["late_probability"]) for h in hist],
            "Statut": ["Retard probable" if h["result"]["is_late"] else "À l'heure" for h in hist],
        }
    )
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={
            "Probabilité": st.column_config.ProgressColumn(
                "Probabilité", min_value=0.0, max_value=1.0, format="percent"
            )
        },
    )
