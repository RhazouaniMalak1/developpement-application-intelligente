"""Données & Monitoring : exploration de l'historique, santé de l'API, dérive."""

import pandas as pd
import streamlit as st

import delivai.config as cfg
from delivai.drift import detect_drift
from delivai_ui import charts
from delivai_ui import components as ui
from delivai_ui import services as svc
from delivai_ui.labels import (
    CAT_FEATURES,
    CATEGORY_LABELS,
    FEATURE_LABELS,
    NUM_FEATURES,
    display_value,
)

SCATTER_MAX = 3000
DRIFT_THRESHOLD = 0.5
DRIFT_MIN_SAMPLES = 30


def render() -> None:
    t_explore, t_monitor, t_table = st.tabs(
        [":material/insights: Exploration", ":material/monitor_heart: Monitoring",
         ":material/table_view: Jeu de données"]
    )
    df = svc.dataset()
    with t_explore:
        _exploration(df)
    with t_monitor:
        _monitoring(df)
    with t_table:
        _table(df)


# --- Exploration ------------------------------------------------------------------
def _dataset_missing() -> None:
    ui.empty_state(
        "dataset",
        "Jeu de données introuvable",
        f"Fichier attendu : {cfg.DATA_PATH}. Récupérez-le avec « dvc pull ».",
    )


def _exploration(df: pd.DataFrame | None) -> None:
    if df is None:
        _dataset_missing()
        return

    c1, c2, c3 = st.columns(3)
    c1.metric(":material/inventory_2: Commandes", ui.fmt_int(len(df)))
    c2.metric(":material/percent: Taux de retard", ui.fmt_pct(df[cfg.TARGET].mean()))
    c3.metric(
        ":material/sell: Remise moyenne",
        f"{ui.fmt_num(df['Discount_offered'].mean(), 1)}\u202f%",
    )

    left, right = st.columns(2)
    with left, st.container(key="card-bins"):
        ui.card_title(
            "bar_chart", "Taux de retard par tranche",
            "Découpage de la variable en 10 tranches de largeur égale.",
        )
        variable = st.selectbox(
            "Variable à analyser",
            NUM_FEATURES,
            format_func=lambda c: FEATURE_LABELS.get(c, c),
            key="explore_num",
        )
        charts.show(
            charts.rate_by_bins(df, variable, cfg.TARGET, FEATURE_LABELS[variable]),
            height=250,
        )
    with right, st.container(key="card-cat"):
        ui.card_title(
            "category", "Taux de retard par segment",
            "La ligne pointillée indique la moyenne globale.",
        )
        dim = st.selectbox(
            "Segment",
            CAT_FEATURES,
            format_func=lambda c: FEATURE_LABELS.get(c, c),
            key="explore_cat",
        )
        charts.show(
            charts.rate_by_category(df, dim, cfg.TARGET, CATEGORY_LABELS.get(dim)),
            height=250,
        )

    with st.container(key="card-scatter"):
        sample = df if len(df) <= SCATTER_MAX else df.sample(SCATTER_MAX, random_state=cfg.SEED)
        ui.card_title(
            "scatter_plot",
            "Remise et poids selon le statut de livraison",
            (
                f"Échantillon aléatoire de {ui.fmt_int(len(sample))} commandes sur "
                f"{ui.fmt_int(len(df))} pour la lisibilité."
                if len(sample) < len(df)
                else f"{ui.fmt_int(len(df))} commandes."
            ),
        )
        charts.show(charts.status_scatter(sample, cfg.TARGET), height=330)


# --- Monitoring ---------------------------------------------------------------------
def _monitoring(df: pd.DataFrame | None) -> None:
    top_l, top_r = st.columns([4, 1], vertical_alignment="bottom")
    with top_l:
        ui.section("Santé de l'API", "Compteurs depuis le dernier démarrage du serveur (/stats).")
    with top_r:
        st.button("Actualiser", icon=":material/refresh:", key="refresh_monitoring",
                  on_click=svc.refresh, width="stretch")

    stats = svc.fetch_stats(st.session_state.api_url)
    if stats is None:
        ui.empty_state(
            "cloud_off", "API injoignable",
            "Les statistiques de service s'afficheront dès que l'API répondra.",
        )
    else:
        req, err = stats.get("requests", 0), stats.get("errors", 0)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(":material/swap_vert: Requêtes traitées", ui.fmt_int(req))
        c2.metric(":material/error: Réponses en erreur", ui.fmt_int(err),
                  help="Réponses HTTP de code ≥ 400 (dont clés invalides et validations refusées).")
        c3.metric(":material/percent: Taux d'erreur", ui.fmt_pct(err / req) if req else "—")
        c4.metric(":material/speed: Latence moyenne",
                  f"{ui.fmt_num(stats.get('mean_latency_ms', 0.0), 1)} ms")
        if stats.get("by_status"):
            with st.container(key="card-http"):
                ui.card_title("lan", "Réponses par code HTTP")
                charts.show(charts.http_status_bars(stats["by_status"]), height=210)

    ui.section("Journal des prédictions", "Prédictions enregistrées par l'API (logs/predictions.jsonl).")
    journal = svc.journal()
    if journal is None or journal.empty or "late_probability" not in journal:
        ui.empty_state(
            "receipt_long", "Aucune prédiction journalisée",
            "Le journal se remplit à chaque prédiction réalisée via l'API. "
            "Lancez une première analyse depuis l'écran Prédiction.",
        )
        return

    info = svc.model_info() or {}
    threshold = float(journal["threshold"].iloc[-1]) if "threshold" in journal else float(
        info.get("threshold", cfg.THRESHOLD)
    )
    n = len(journal)
    alerts = int(journal["is_late"].sum())
    c1, c2, c3 = st.columns(3)
    c1.metric(":material/query_stats: Prédictions", ui.fmt_int(n))
    c2.metric(":material/notification_important: Alertes retard", ui.fmt_int(alerts),
              help=f"Probabilité ≥ seuil de décision ({ui.fmt_num(threshold, 2)}).")
    c3.metric(":material/functions: Probabilité moyenne", ui.fmt_pct(journal["late_probability"].mean()))

    left, right = st.columns([3, 2])
    with left, st.container(key="card-hist"):
        ui.card_title(
            "equalizer", "Distribution des probabilités estimées",
            "La ligne pointillée marque le seuil de décision.",
        )
        charts.show(charts.probability_histogram(journal["late_probability"], threshold), height=240)
    with right, st.container(key="card-recent"):
        ui.card_title("history", "Dernières prédictions")
        recent = journal.tail(8).iloc[::-1]
        table = pd.DataFrame(
            {
                "Mode": [display_value("Mode_of_Shipment", v) for v in recent.get("Mode_of_Shipment", [])],
                "Bloc": recent.get("Warehouse_block", pd.Series(dtype=str)).tolist(),
                "Probabilité": recent["late_probability"].tolist(),
                "Statut": ["En retard" if v else "À l'heure" for v in recent["is_late"]],
            }
        )
        st.dataframe(
            table,
            hide_index=True,
            width="stretch",
            column_config={
                "Probabilité": st.column_config.ProgressColumn(
                    "Probabilité", min_value=0.0, max_value=1.0, format="percent"
                ),
            },
        )

    _drift(df, svc.journal_path())


def _drift(df: pd.DataFrame | None, logs_path) -> None:
    ui.section(
        "Détection de dérive",
        f"Écart des moyennes entre les données reçues et l'historique, normalisé par "
        f"l'écart-type. Alerte au-delà de {ui.fmt_num(DRIFT_THRESHOLD, 1)}.",
    )
    if df is None:
        _dataset_missing()
        return
    try:
        drifted, shifts = detect_drift(
            df, logs_path, threshold=DRIFT_THRESHOLD, min_samples=DRIFT_MIN_SAMPLES
        )
    except FileNotFoundError:
        ui.empty_state("receipt_long", "Journal absent", "Aucune donnée de production à comparer.")
        return
    except ValueError:
        journal = svc.journal()
        n = len(journal) if journal is not None else 0
        ui.empty_state(
            "hourglass_top",
            "Volume insuffisant pour mesurer la dérive",
            f"Il faut au moins {DRIFT_MIN_SAMPLES} prédictions journalisées pour une "
            f"comparaison fiable (actuellement : {n}).",
        )
        return

    if drifted:
        derives = [FEATURE_LABELS.get(k, k) for k, v in shifts.items() if v > DRIFT_THRESHOLD]
        ui.callout(
            "<b>Dérive détectée</b> sur : " + ui.esc(", ".join(derives))
            + ". Les données reçues s'écartent de l'historique d'entraînement : "
            "envisagez un réentraînement du modèle.",
            "danger", "warning",
        )
    else:
        ui.callout(
            "<b>Aucune dérive significative.</b> Les données reçues restent cohérentes "
            "avec l'historique d'entraînement.",
            "success", "check_circle",
        )
    with st.container(key="card-drift"):
        charts.show(charts.drift_bars(shifts, FEATURE_LABELS, DRIFT_THRESHOLD), height=230)


# --- Table brute ------------------------------------------------------------------------
def _table(df: pd.DataFrame | None) -> None:
    if df is None:
        _dataset_missing()
        return
    ui.section(
        "Historique des livraisons",
        f"{ui.fmt_int(len(df))} commandes · cible : livrée en retard (1) ou à l'heure (0).",
    )
    view = df.drop(columns=[c for c in cfg.DROP_COLUMNS if c in df.columns])
    view = view.rename(columns={**FEATURE_LABELS, cfg.TARGET: "En retard"})
    view["En retard"] = view["En retard"].astype(bool)
    st.dataframe(
        view,
        hide_index=True,
        width="stretch",
        height=460,
        column_config={"En retard": st.column_config.CheckboxColumn("En retard")},
    )
