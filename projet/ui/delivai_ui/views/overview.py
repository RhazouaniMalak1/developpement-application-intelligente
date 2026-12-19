"""Vue d'ensemble : accueil, indicateurs clés, analyses et actions rapides."""

import streamlit as st

import delivai.config as cfg
from delivai_ui import charts
from delivai_ui import components as ui
from delivai_ui import services as svc
from delivai_ui.labels import MODE_LABELS, WAREHOUSE_LABELS

QUICK_ACTIONS = [
    ("predict", "online_prediction", "Prédire une livraison",
     "Estimez le risque de retard d'une expédition en quelques secondes."),
    ("assistant", "forum", "Interroger l'assistant IA",
     "Retrouvez une procédure ou une règle dans la documentation interne."),
    ("data", "monitoring", "Explorer les données",
     "Analysez l'historique des livraisons et l'activité du modèle."),
]


def render() -> None:
    ui.render(
        '<div class="dv-hero dv-fade">'
        f'<div class="dv-eyebrow">{ui.esc(ui.date_fr())}</div>'
        "<h1>Bonjour, bienvenue sur DelivAI</h1>"
        "<p>Pilotez vos opérations logistiques grâce à l'intelligence prédictive : "
        "anticipez les retards, consultez vos procédures et surveillez la qualité du service.</p>"
        '<div class="dv-hero-meta">'
        + ui.pill("Prédiction de retard", "dark", "online_prediction")
        + ui.pill("Assistant documentaire sécurisé", "dark", "verified_user")
        + ui.pill("Monitoring du modèle", "dark", "monitoring")
        + "</div></div>"
    )

    df = svc.dataset()
    _historique(df)
    _actions_rapides()
    if df is not None:
        _analyses(df)
    _activite_service()


def _historique(df) -> None:
    ui.section(
        "Historique des expéditions",
        "Jeu de référence ayant servi à entraîner le modèle (livraisons réelles passées).",
    )
    if df is None:
        ui.empty_state(
            "dataset",
            "Jeu de données indisponible",
            f"Le fichier {cfg.DATA_PATH.name} est introuvable. Récupérez-le avec "
            "« dvc pull » ou générez un jeu de test avec « python -m delivai.dataset ».",
        )
        return

    total = len(df)
    late = int(df[cfg.TARGET].sum())
    on_time = total - late
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(":material/inventory_2: Commandes analysées", ui.fmt_int(total))
    c2.metric(":material/schedule: Livraisons en retard", ui.fmt_int(late))
    c3.metric(":material/task_alt: Livraisons à l'heure", ui.fmt_int(on_time))
    c4.metric(
        ":material/percent: Taux de retard",
        ui.fmt_pct(late / total if total else 0.0),
        help="Part des commandes livrées en retard dans l'historique.",
    )

    with st.container(key="card-status"):
        ui.card_title(
            "donut_large",
            "Répartition des statuts de livraison",
            f"Sur {ui.fmt_int(total)} commandes historiques.",
        )
        ui.status_split(on_time, late)


def _actions_rapides() -> None:
    ui.section("Accès rapide", "Les tâches les plus courantes, en un clic.")
    cols = st.columns(3)
    for col, (page, icon_name, title, desc) in zip(cols, QUICK_ACTIONS, strict=True):
        with col, st.container(key=f"action-{page}"):
            ui.render(
                f'<div class="dv-action-icon">{ui.icon(icon_name)}</div>'
                f'<div class="dv-action-title">{ui.esc(title)}</div>'
                f'<div class="dv-action-desc">{ui.esc(desc)}</div>'
            )
            st.button(
                "Ouvrir",
                key=f"qa_{page}",
                icon=":material/arrow_forward:",
                icon_position="right",
                type="tertiary",
                on_click=svc.go,
                args=(page,),
            )


def _analyses(df) -> None:
    ui.section(
        "Analyse opérationnelle",
        "Taux de retard observé par segment ; la ligne pointillée indique la moyenne globale.",
    )
    left, right = st.columns(2)
    with left, st.container(key="card-mode"):
        ui.card_title("local_shipping", "Par mode de transport")
        charts.show(
            charts.rate_by_category(df, "Mode_of_Shipment", cfg.TARGET, MODE_LABELS),
            height=240,
        )
    with right, st.container(key="card-block"):
        ui.card_title("warehouse", "Par bloc d'entrepôt")
        charts.show(
            charts.rate_by_category(df, "Warehouse_block", cfg.TARGET, WAREHOUSE_LABELS),
            height=240,
        )


def _activite_service() -> None:
    ui.section(
        "Activité du service",
        "Mesures en temps réel de l'API et du journal des prédictions.",
    )
    h = svc.health()
    stats = svc.fetch_stats(st.session_state.api_url) if h is not None else None
    journal = svc.journal()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        ":material/cloud_done: Disponibilité API",
        "En ligne" if h is not None else "Hors ligne",
        help="Résultat de la sonde /health effectuée à l'instant.",
    )
    if journal is not None and not journal.empty:
        n_pred = len(journal)
        n_alert = int(journal["is_late"].sum()) if "is_late" in journal else 0
        c2.metric(":material/query_stats: Prédictions réalisées", ui.fmt_int(n_pred),
                  help="Nombre total de prédictions enregistrées dans le journal de l'API.")
        c3.metric(":material/notification_important: Alertes retard émises", ui.fmt_int(n_alert),
                  help=f"Soit {ui.fmt_pct(n_alert / n_pred)} des prédictions.")
    else:
        c2.metric(":material/query_stats: Prédictions réalisées", "—",
                  help="Journal des prédictions non disponible pour l'instant.")
        c3.metric(":material/notification_important: Alertes retard émises", "—")
    c4.metric(
        ":material/speed: Latence moyenne",
        f"{ui.fmt_num(stats['mean_latency_ms'], 1)} ms" if stats else "—",
        help="Temps de réponse moyen de l'API depuis son démarrage (sonde /stats).",
    )

    info = svc.model_info()
    if info:
        m = info.get("metrics", {})
        with st.container(key="card-model"):
            ui.card_title(
                "model_training",
                "Modèle en production",
                "Performances mesurées sur le jeu de test lors du dernier entraînement.",
            )
            cols = st.columns(5)
            items = [
                ("Algorithme", str(info.get("model_name", "—")).replace("_", " ").title()),
                ("F1 macro", ui.fmt_num(m["f1_macro"], 3) if "f1_macro" in m else "—"),
                ("Précision", ui.fmt_num(m["precision"], 3) if "precision" in m else "—"),
                ("Rappel", ui.fmt_num(m["recall"], 3) if "recall" in m else "—"),
                ("Seuil de décision", ui.fmt_num(float(info.get("threshold", 0.5)), 2)),
            ]
            for col, (k, v) in zip(cols, items, strict=True):
                col.html(
                    f'<div style="font-size:12px;color:#64748B">{ui.esc(k)}</div>'
                    f'<div style="font-size:17px;font-weight:600;color:#101827;'
                    f'margin-top:2px">{ui.esc(v)}</div>'
                )
