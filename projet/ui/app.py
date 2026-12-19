"""Point d'entrée Streamlit de DelivAI : ``streamlit run ui/app.py``.

Organisation :
- ``delivai_ui/theme.py``      système de design (jetons + CSS centralisé)
- ``delivai_ui/components.py`` composants réutilisables (en-têtes, badges, cartes…)
- ``delivai_ui/services.py``   accès API (via DelivaiClient) et données locales
- ``delivai_ui/shell.py``      barre latérale, navigation, en-tête de page
- ``delivai_ui/views/``        un module par écran
"""

import sys
from pathlib import Path

import streamlit as st

# Streamlit ajoute déjà le dossier du script au chemin ; garde-fou pour les autres lanceurs.
_UI_DIR = str(Path(__file__).resolve().parent)
if _UI_DIR not in sys.path:
    sys.path.insert(0, _UI_DIR)

from delivai import __version__  # noqa: E402
from delivai_ui import components as ui  # noqa: E402
from delivai_ui import services as svc  # noqa: E402
from delivai_ui import shell, theme  # noqa: E402
from delivai_ui.views import admin, assistant, data, overview, predict  # noqa: E402

st.set_page_config(
    page_title="DelivAI · Plateforme logistique intelligente",
    page_icon=":material/local_shipping:",
    layout="wide",
    initial_sidebar_state="expanded",
)

theme.inject_css()
svc.init_state()

# Un opérateur ne peut jamais rester sur l'écran d'administration.
if st.session_state.page not in shell.visible_pages():
    st.session_state.page = "overview"

shell.sidebar()

page = st.session_state.page
shell.header(page)

VIEWS = {
    "overview": overview.render,
    "data": data.render,
    "predict": predict.render,
    "assistant": assistant.render,
    "admin": admin.render,
}
VIEWS[page]()

if page != "assistant":
    ui.footer(__version__)
