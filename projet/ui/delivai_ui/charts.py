"""Graphiques Altair au style DelivAI (Altair est fourni avec Streamlit).

Principes : une seule série = une seule couleur, axes et grille discrets,
étiquettes directes sélectives, infobulles au survol, couleurs de statut
(vert/rouge) réservées au statut de livraison et toujours doublées d'un libellé.
"""

import altair as alt
import pandas as pd
import streamlit as st

from delivai_ui import theme

STATUS_DOMAIN = ["À l'heure", "En retard"]
STATUS_RANGE = [theme.SUCCESS, theme.DANGER]

# Typographie française des graduations : « 8,000 » -> « 8 000 », « 4.2 » -> « 4,2 ».
FR_LABELS = "replace(replace(datum.label, /,/g, '\u202f'), /\\./g, ',')"


def _style(chart: alt.Chart, height: int) -> alt.Chart:
    return (
        chart.properties(height=height, background="transparent")
        .configure(font=theme.FONT)
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=theme.SLATE,
            labelFontSize=11.5,
            titleColor=theme.SLATE,
            titleFontSize=11.5,
            titleFontWeight=500,
            titlePadding=10,
            gridColor=theme.GRID,
            domain=False,
            tickColor=theme.GRID,
            tickSize=4,
            labelExpr=FR_LABELS,
        )
        .configure_axisX(grid=False, domain=True, domainColor=theme.BORDER)
        .configure_legend(
            labelColor="#344054",
            labelFontSize=12,
            titleColor=theme.SLATE,
            titleFontSize=11.5,
            titleFontWeight=500,
            symbolType="circle",
            orient="top",
            direction="horizontal",
        )
        .configure_text(font=theme.FONT)
    )


def show(chart: alt.Chart, height: int = 260) -> None:
    st.altair_chart(_style(chart, height), theme=None, width="stretch")


def rate_by_category(
    df: pd.DataFrame,
    column: str,
    target: str,
    labels: dict[str, str] | None = None,
    title: str = "",
) -> alt.Chart:
    """Taux de retard par modalité, avec repère de la moyenne globale."""
    agg = (
        df.groupby(column, observed=True)[target]
        .agg(taux="mean", commandes="size")
        .reset_index()
    )
    agg["modalite"] = agg[column].map(labels or {}).fillna(agg[column].astype(str))
    agg["etiquette"] = (agg["taux"] * 100).round(1).astype(str).str.replace(".", ",") + " %"
    moyenne = float(df[target].mean())

    base = alt.Chart(agg).encode(
        x=alt.X("modalite:N", title=title or None, sort=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(
            "taux:Q",
            title="Taux de retard",
            axis=alt.Axis(format="%", tickCount=5),
            scale=alt.Scale(domain=[0, 1]),
        ),
        tooltip=[
            alt.Tooltip("modalite:N", title=title or "Modalité"),
            alt.Tooltip("taux:Q", title="Taux de retard", format=".1%"),
            alt.Tooltip("commandes:Q", title="Commandes", format="d"),
        ],
    )
    bars = base.mark_bar(
        color=theme.NAVY, cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=34
    )
    text = base.mark_text(dy=-8, fontSize=11.5, fontWeight=500, color="#344054").encode(
        text="etiquette:N"
    )
    rule = (
        alt.Chart(pd.DataFrame({"m": [moyenne], "lib": ["Moyenne globale"]}))
        .mark_rule(color=theme.GOLD, strokeDash=[4, 4], strokeWidth=1.5)
        .encode(y="m:Q", tooltip=[alt.Tooltip("m:Q", title="Moyenne globale", format=".1%")])
    )
    return bars + text + rule


def rate_by_bins(df: pd.DataFrame, variable: str, target: str, label: str) -> alt.Chart:
    """Taux de retard par tranche (10 tranches égales) d'une variable numérique."""
    tranches = pd.cut(df[variable], bins=10)
    agg = (
        df.groupby(tranches, observed=True)[target]
        .agg(taux="mean", commandes="size")
        .reset_index()
    )
    agg["centre"] = [round(i.mid, 1) for i in agg[variable]]
    agg["intervalle"] = [f"{i.left:.0f} – {i.right:.0f}" for i in agg[variable]]
    agg = agg.drop(columns=[variable])

    return (
        alt.Chart(agg)
        .mark_bar(color=theme.NAVY, cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("centre:O", title=f"{label} (centre de tranche)", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("taux:Q", title="Taux de retard", axis=alt.Axis(format="%", tickCount=5),
                    scale=alt.Scale(domain=[0, 1])),
            tooltip=[
                alt.Tooltip("intervalle:N", title="Tranche"),
                alt.Tooltip("taux:Q", title="Taux de retard", format=".1%"),
                alt.Tooltip("commandes:Q", title="Commandes", format="d"),
            ],
        )
    )


def status_scatter(df: pd.DataFrame, target: str) -> alt.Chart:
    """Remise vs poids selon le statut réel de livraison."""
    plot = df[["Discount_offered", "Weight_in_gms", target]].copy()
    plot["Statut"] = plot[target].map({1: "En retard", 0: "À l'heure"})
    return (
        alt.Chart(plot)
        .mark_circle(size=26, opacity=0.55, stroke="#FFFFFF", strokeWidth=0.6)
        .encode(
            x=alt.X("Discount_offered:Q", title="Remise accordée (%)"),
            y=alt.Y("Weight_in_gms:Q", title="Poids du colis (g)", axis=alt.Axis(format="d")),
            color=alt.Color(
                "Statut:N",
                title="Statut",
                scale=alt.Scale(domain=STATUS_DOMAIN, range=STATUS_RANGE),
            ),
            tooltip=[
                alt.Tooltip("Statut:N"),
                alt.Tooltip("Discount_offered:Q", title="Remise (%)"),
                alt.Tooltip("Weight_in_gms:Q", title="Poids (g)", format="d"),
            ],
        )
    )


def probability_histogram(probas: pd.Series, threshold: float) -> alt.Chart:
    """Distribution des probabilités de retard journalisées (tranches de 10 %)."""
    data = pd.DataFrame({"p": probas.astype(float)})
    bars = (
        alt.Chart(data)
        .mark_bar(color=theme.NAVY, cornerRadiusTopLeft=4, cornerRadiusTopRight=4, binSpacing=2)
        .encode(
            x=alt.X("p:Q", bin=alt.Bin(extent=[0, 1], step=0.1),
                    title="Probabilité de retard estimée", axis=alt.Axis(format="%")),
            y=alt.Y("count():Q", title="Prédictions", axis=alt.Axis(tickMinStep=1)),
            tooltip=[alt.Tooltip("count():Q", title="Prédictions")],
        )
    )
    rule = (
        alt.Chart(pd.DataFrame({"s": [threshold]}))
        .mark_rule(color=theme.GOLD, strokeDash=[4, 4], strokeWidth=1.5)
        .encode(x="s:Q", tooltip=[alt.Tooltip("s:Q", title="Seuil de décision")])
    )
    return bars + rule


def drift_bars(shifts: dict[str, float], labels: dict[str, str], threshold: float) -> alt.Chart:
    """Écart normalisé des moyennes par variable, avec seuil d'alerte."""
    data = pd.DataFrame(
        {
            "variable": [labels.get(k, k) for k in shifts],
            "ecart": list(shifts.values()),
        }
    )
    data["etat"] = ["Dérive" if v > threshold else "Stable" for v in data["ecart"]]
    base = alt.Chart(data).encode(
        y=alt.Y("variable:N", title=None, sort="-x"),
        x=alt.X("ecart:Q", title="Écart normalisé des moyennes (en écarts-types)"),
        tooltip=[
            alt.Tooltip("variable:N", title="Variable"),
            alt.Tooltip("ecart:Q", title="Écart", format=".3f"),
            alt.Tooltip("etat:N", title="État"),
        ],
    )
    bars = base.mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4, size=16).encode(
        color=alt.Color(
            "etat:N",
            title="État",
            scale=alt.Scale(domain=["Stable", "Dérive"], range=[theme.SLATE_LIGHT, theme.DANGER]),
        )
    )
    text = base.mark_text(align="left", dx=6, fontSize=11.5, color="#344054").encode(
        text="etat:N"
    )
    rule = (
        alt.Chart(pd.DataFrame({"s": [threshold]}))
        .mark_rule(color=theme.GOLD, strokeDash=[4, 4], strokeWidth=1.5)
        .encode(x="s:Q", tooltip=[alt.Tooltip("s:Q", title="Seuil d'alerte")])
    )
    return bars + text + rule


def http_status_bars(by_status: dict[str, int]) -> alt.Chart:
    data = pd.DataFrame({"code": list(by_status), "n": list(by_status.values())})
    data["classe"] = data["code"].map(
        lambda c: "Succès (2xx)" if c.startswith("2")
        else "Erreur client (4xx)" if c.startswith("4")
        else "Erreur serveur (5xx)" if c.startswith("5")
        else "Autre"
    )
    base = alt.Chart(data).encode(
        x=alt.X("code:N", title="Code HTTP", sort="ascending", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("n:Q", title="Requêtes", axis=alt.Axis(tickMinStep=1)),
        tooltip=[
            alt.Tooltip("code:N", title="Code"),
            alt.Tooltip("classe:N", title="Catégorie"),
            alt.Tooltip("n:Q", title="Requêtes"),
        ],
    )
    bars = base.mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=30).encode(
        color=alt.Color(
            "classe:N",
            title=None,
            scale=alt.Scale(
                domain=["Succès (2xx)", "Erreur client (4xx)", "Erreur serveur (5xx)", "Autre"],
                range=[theme.SUCCESS, theme.WARNING, theme.DANGER, theme.SLATE_LIGHT],
            ),
        )
    )
    text = base.mark_text(dy=-8, fontSize=11.5, color="#344054").encode(text="n:Q")
    return bars + text
