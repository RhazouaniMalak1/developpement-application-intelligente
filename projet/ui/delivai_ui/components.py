"""Composants d'interface réutilisables (en-têtes, badges, cartes, états vides…).

Règle de sécurité : tout texte dynamique (réponse d'API, saisie, LLM) passe par
``esc()`` avant d'être inséré dans du HTML. Le HTML est rendu avec ``st.html``
(nettoyé par DOMPurify côté navigateur).
"""

from datetime import date
from html import escape

import streamlit as st

from delivai_ui import theme

NNBSP = "\u202f"  # espace fine insécable (typographie française)

_JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
_MOIS = [
    "janvier", "février", "mars", "avril", "mai", "juin", "juillet",
    "août", "septembre", "octobre", "novembre", "décembre",
]


# --- Formatage -----------------------------------------------------------------
def esc(text: object) -> str:
    return escape(str(text), quote=True)


def fmt_int(n: int | float) -> str:
    """10999 -> '10 999' (séparateur de milliers français)."""
    return f"{int(n):,}".replace(",", NNBSP)


def fmt_pct(x: float, decimals: int = 1) -> str:
    """0.5966 -> '59,7 %'."""
    return f"{x * 100:.{decimals}f}".replace(".", ",") + f"{NNBSP}%"


def fmt_num(x: float, decimals: int = 2) -> str:
    return f"{x:,.{decimals}f}".replace(",", NNBSP).replace(".", ",")


def date_fr(d: date | None = None) -> str:
    d = d or date.today()
    return f"{_JOURS[d.weekday()].capitalize()} {d.day} {_MOIS[d.month - 1]} {d.year}"


# --- Fragments HTML -------------------------------------------------------------
def icon(name: str, extra_class: str = "") -> str:
    """Icône Material Symbols (police déjà chargée par Streamlit)."""
    return f'<span class="dv-icon {extra_class}" aria-hidden="true">{esc(name)}</span>'


def pill(text: str, tone: str = "", icon_name: str | None = None) -> str:
    ic = icon(icon_name) if icon_name else ""
    return f'<span class="dv-pill {esc(tone)}">{ic}{esc(text)}</span>'


def dot_pill(text: str, state: str) -> str:
    """Pastille d'état avec point coloré : state = ok | ko | warn."""
    return f'<span class="dv-pill"><span class="dv-dot {esc(state)}"></span>{esc(text)}</span>'


def render(markup: str) -> None:
    st.html(markup)


# --- Blocs de page --------------------------------------------------------------
def page_header(title: str, subtitle: str, crumbs: list[str], meta_html: str = "") -> None:
    sep = "<span>/</span>"
    crumb = sep.join(esc(c) for c in crumbs)
    render(
        '<div class="dv-header dv-fade"><div>'
        f'<div class="dv-crumb">{crumb}</div>'
        f'<h1 class="dv-title">{esc(title)}</h1>'
        f'<div class="dv-subtitle">{esc(subtitle)}</div>'
        f'</div><div class="dv-header-meta">{meta_html}</div></div>'
    )


def section(title: str, description: str | None = None, right_html: str = "") -> None:
    desc = f"<p>{esc(description)}</p>" if description else ""
    render(
        f'<div class="dv-section"><div><h3>{esc(title)}</h3>{desc}</div>'
        f"<div>{right_html}</div></div>"
    )


def card_title(icon_name: str, title: str, description: str | None = None) -> None:
    desc = f'<div class="dv-card-desc">{esc(description)}</div>' if description else ""
    render(
        f'<div class="dv-card-title">{icon(icon_name)}<h4>{esc(title)}</h4></div>{desc}'
    )


def callout(message_html: str, tone: str = "info", icon_name: str = "info") -> None:
    """Encadré d'information. ``message_html`` doit déjà être échappé."""
    render(f'<div class="dv-callout {esc(tone)}">{icon(icon_name)}<div>{message_html}</div></div>')


def empty_state(icon_name: str, title: str, text: str) -> None:
    render(
        f'<div class="dv-empty dv-fade">{icon(icon_name)}'
        f"<h4>{esc(title)}</h4><p>{esc(text)}</p></div>"
    )


def kv_list(items: list[tuple[str, str]]) -> str:
    rows = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in items)
    return f'<dl class="dv-kv">{rows}</dl>'


def status_split(on_time: int, late: int) -> None:
    """Barre segmentée 100 % (part-to-whole) avec libellés directs."""
    total = on_time + late
    if total == 0:
        return
    p_ok, p_late = on_time / total, late / total
    seg = (
        "display:block;height:12px;border-radius:4px;"
        "animation:dvGrow .6s cubic-bezier(.2,.8,.2,1) both;transform-origin:left;"
    )
    render(
        '<div style="display:flex;gap:2px;margin:8px 0 14px">'
        f'<span title="À l\'heure" style="{seg}width:{p_ok * 100:.2f}%;background:{theme.SUCCESS}"></span>'
        f'<span title="En retard" style="{seg}width:{p_late * 100:.2f}%;background:{theme.DANGER}"></span>'
        "</div>"
        '<div style="display:flex;gap:28px;flex-wrap:wrap;font-size:13px;color:#344054">'
        f'<div><span class="dv-dot" style="background:{theme.SUCCESS}"></span>À l\'heure '
        f"<b style=\"margin-left:6px\">{fmt_int(on_time)}</b> "
        f'<span style="color:{theme.SLATE}">· {fmt_pct(p_ok)}</span></div>'
        f'<div><span class="dv-dot" style="background:{theme.DANGER}"></span>En retard '
        f"<b style=\"margin-left:6px\">{fmt_int(late)}</b> "
        f'<span style="color:{theme.SLATE}">· {fmt_pct(p_late)}</span></div>'
        "</div>"
    )


def footer(version: str) -> None:
    render(
        '<div class="dv-footer">'
        f"<span>DelivAI · Plateforme logistique intelligente · v{esc(version)}</span>"
        "<span>Les prédictions sont des estimations d'aide à la décision, non des garanties.</span>"
        "</div>"
    )
