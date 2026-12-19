"""Coque de l'application : barre latérale (marque, menu, session, état) et en-tête."""

import streamlit as st

from delivai import __version__
from delivai_ui import components as ui
from delivai_ui import services as svc
from delivai_ui import theme

# clé -> (libellé, icône, sous-titre, réservé admin)
PAGES: dict[str, tuple[str, str, str, bool]] = {
    "overview": (
        "Vue d'ensemble",
        ":material/space_dashboard:",
        "Synthèse opérationnelle de vos expéditions et de la plateforme.",
        False,
    ),
    "data": (
        "Données & Monitoring",
        ":material/monitoring:",
        "Explorez l'historique des livraisons et surveillez le modèle en production.",
        False,
    ),
    "predict": (
        "Prédiction",
        ":material/online_prediction:",
        "Estimez le risque de retard d'une expédition avant son départ.",
        False,
    ),
    "assistant": (
        "Assistant IA",
        ":material/forum:",
        "Interrogez la documentation logistique, avec sources citées.",
        False,
    ),
    "admin": (
        "Administration",
        ":material/admin_panel_settings:",
        "Maintenance de la base documentaire et supervision du service.",
        True,
    ),
}


def visible_pages() -> list[str]:
    return [k for k, (*_, admin_only) in PAGES.items() if not admin_only or svc.is_admin()]


def sidebar() -> None:
    with st.sidebar:
        ui.render(
            f'<div class="dv-brand">{theme.LOGO_SVG}<div>'
            '<div class="dv-brand-name">DelivAI</div>'
            '<div class="dv-brand-tag">Plateforme logistique intelligente</div>'
            "</div></div>"
        )

        ui.render('<div class="dv-side-label">Navigation</div>')
        with st.container(key="nav"):
            for key in visible_pages():
                label, icon, _, _ = PAGES[key]
                st.button(
                    label,
                    icon=icon,
                    key=f"nav_{key}",
                    type="primary" if st.session_state.page == key else "tertiary",
                    on_click=svc.go,
                    args=(key,),
                    width="stretch",
                )

        ui.render('<div class="dv-side-label">Session</div>')
        _session_block()

        ui.render('<div class="dv-side-label">État du système</div>')
        _status_block()

        api_v = st.session_state.api_version
        ui.render(
            '<div class="dv-side-foot">'
            f"Client v{ui.esc(__version__)}"
            + (f" · API v{ui.esc(api_v)}" if api_v else "")
            + "<br>Accès sécurisé par clé API (X-API-Key)</div>"
        )


def _session_block() -> None:
    if svc.is_connected():
        role = st.session_state.role
        ui.render(
            '<div class="dv-side-card">'
            '<div class="dv-side-row"><span>Statut</span>'
            '<b><span class="dv-dot ok"></span>Connecté</b></div>'
            '<div class="dv-side-row"><span>Rôle</span>'
            f'{ui.pill(svc.ROLE_LABELS.get(role, role), "dark", "badge")}</div>'
            '<div class="dv-side-row"><span>API</span>'
            f"<b>{ui.esc(st.session_state.api_url)}</b></div>"
            "</div>"
        )
        st.button(
            "Se déconnecter",
            icon=":material/logout:",
            key="logout",
            on_click=svc.disconnect,
            width="stretch",
        )
        return

    with st.form("connexion", clear_on_submit=False, border=False):
        api_key = st.text_input(
            "Clé API",
            type="password",
            placeholder="Clé opérateur ou administrateur",
            help="Le rôle (opérateur ou administrateur) est déterminé par le serveur.",
        )
        with st.expander("Paramètres avancés"):
            api_url = st.text_input("URL de l'API", value=st.session_state.api_url)
        submitted = st.form_submit_button("Se connecter", icon=":material/key:", width="stretch")
    if submitted:
        with st.spinner("Vérification de la clé…"):
            erreur = svc.connect(api_url, api_key)
        if erreur:
            st.error(erreur, icon=":material/error:")
        else:
            st.rerun()


def _status_block() -> None:
    h = svc.health()
    if h is None:
        rows = [("API", "ko", "Hors ligne")]
    else:
        rows = [
            ("API", "ok", "En ligne"),
            ("Modèle ML", "ok" if h.get("model_loaded") else "ko",
             "Chargé" if h.get("model_loaded") else "Absent"),
            ("Index RAG", "ok" if h.get("index_loaded") else "ko",
             "Chargé" if h.get("index_loaded") else "Absent"),
        ]
    body = "".join(
        f'<div class="dv-side-row"><span><span class="dv-dot {state}"></span>{ui.esc(name)}</span>'
        f"<b>{ui.esc(value)}</b></div>"
        for name, state, value in rows
    )
    ui.render(f'<div class="dv-side-card">{body}</div>')


def header(page: str, actions_html: str = "") -> None:
    label, _, subtitle, _ = PAGES[page]
    state, state_label = svc.system_state()
    meta = actions_html + ui.dot_pill(state_label, state)
    if svc.is_connected():
        meta += ui.pill(svc.ROLE_LABELS.get(st.session_state.role, ""), "gold", "badge")
    meta += ui.pill(f"v{__version__}", "muted")
    crumbs = ["DelivAI", label] if page != "overview" else ["DelivAI", "Accueil"]
    ui.page_header(label, subtitle, crumbs, meta)


def require_connection(feature: str) -> bool:
    """Affiche un état vide si l'utilisateur n'est pas authentifié."""
    if svc.is_connected():
        return True
    ui.empty_state(
        "key",
        "Connexion requise",
        f"{feature} nécessite une clé API valide. Saisissez votre clé dans le panneau "
        "« Session » de la barre latérale : votre rôle est vérifié par le serveur.",
    )
    return False
