"""Assistant IA : conversation avec la base documentaire (RAG sécurisé).

Le contrôle d'accès est entièrement appliqué par le serveur : l'interface envoie
la question avec la clé de l'utilisateur et affiche uniquement ce que l'API
renvoie (réponse + sources validées). Aucun texte n'est rendu en HTML brut.
"""

import httpx
import streamlit as st

from delivai.client import APIError
from delivai.rag.answer import PAS_TROUVE
from delivai_ui import components as ui
from delivai_ui import services as svc
from delivai_ui import shell

SUGGESTIONS = [
    ("schedule", "Comment gérer une livraison en retard ?"),
    ("support_agent", "Quelle est la procédure de traitement des réclamations ?"),
    ("warehouse", "Quelles sont les règles de stockage ?"),
    ("admin_panel_settings", "Quelles procédures sont réservées aux administrateurs ?"),
]
AVATARS = {"user": ":material/person:", "assistant": ":material/auto_awesome:"}
MIN_LEN, MAX_LEN = 2, 500


def render() -> None:
    if not shell.require_connection("L'assistant IA"):
        return

    # Le champ de saisie est épinglé en bas de page quel que soit l'ordre d'appel.
    question = st.chat_input(
        "Posez votre question sur les procédures, l'entrepôt, les transporteurs…",
        max_chars=MAX_LEN,
        key="chat_box",
    )
    pending = st.session_state.pending_question
    if pending:
        st.session_state.pending_question = None
        question = pending

    chat: list[dict] = st.session_state.chat
    if not chat and not question:
        _welcome()
        return

    left, right = st.columns([5, 1], vertical_alignment="bottom")
    with left:
        ui.section("Conversation", "Réponses fondées sur la documentation interne, sources citées.")
    with right:
        st.button("Effacer", icon=":material/delete_sweep:", key="clear_chat",
                  on_click=_clear, width="stretch")
    for i, msg in enumerate(chat):
        _message(i, msg)
    if question:
        _ask(question.strip())


def _welcome() -> None:
    role = st.session_state.role
    perimetre = (
        "Vous avez accès à l'ensemble de la base documentaire, y compris les documents confidentiels."
        if role == "admin"
        else "Vous avez accès aux documents opérationnels. Les documents confidentiels sont réservés aux administrateurs."
    )
    ui.render(
        '<div class="dv-assist-hero dv-fade">'
        f'<div class="dv-assist-mark">{ui.icon("auto_awesome")}</div>'
        "<div><h4>Assistant documentaire DelivAI</h4>"
        "<p>Je réponds uniquement à partir de la documentation logistique interne et je cite "
        f"mes sources. {ui.esc(perimetre)}</p></div></div>"
    )
    ui.section("Suggestions", "Choisissez une question pour démarrer.")
    with st.container(key="suggestions"):
        c1, c2 = st.columns(2)
        for i, (icon_name, q) in enumerate(SUGGESTIONS):
            (c1 if i % 2 == 0 else c2).button(
                q, icon=f":material/{icon_name}:", key=f"sugg_{i}",
                on_click=_set_pending, args=(q,), width="stretch",
            )
    ui.render("<div style='height:10px'></div>")
    ui.callout(
        "Les réponses sont générées à partir des documents indexés. En l'absence de source "
        "fiable, l'assistant l'indique plutôt que d'inventer une réponse.",
        "info", "verified_user",
    )


def _set_pending(q: str) -> None:
    st.session_state.pending_question = q


def _clear() -> None:
    st.session_state.chat = []


def _sources_html(sources: list[str]) -> str:
    chips = "".join(
        f'<span class="dv-source">{ui.icon("description")}'
        f"{ui.esc(_pretty(s))} <code>{ui.esc(s)}</code></span>"
        for s in sources
    )
    return f'<div class="dv-sources"><div class="dv-sources-label">Sources</div>{chips}</div>'


def _pretty(filename: str) -> str:
    stem = filename.rsplit(".", 1)[0].replace("_", " ").strip()
    return stem[:1].upper() + stem[1:]


def _message(i: int, msg: dict) -> None:
    role = msg["role"]
    with st.container(key=f"msg-{role}-{i}"), st.chat_message(role, avatar=AVATARS[role]):
        _message_body(msg)


def _message_body(msg: dict) -> None:
    if msg.get("error"):
        ui.callout(ui.esc(msg["content"]), "danger", "error")
        return
    st.markdown(msg["content"])
    if msg["role"] != "assistant":
        return
    sources = msg.get("sources") or []
    if sources:
        ui.render(_sources_html(sources))
    else:
        ui.render(
            '<div class="dv-sources">'
            + ui.pill("Aucune source fiable trouvée dans la base documentaire", "warning", "search_off")
            + "</div>"
        )


def _ask(question: str) -> None:
    chat: list[dict] = st.session_state.chat
    if len(question) < MIN_LEN:
        st.toast("Votre question est trop courte.", icon=":material/error:")
        return

    user_msg = {"role": "user", "content": question}
    chat.append(user_msg)
    _message(len(chat) - 1, user_msg)

    idx = len(chat)
    with st.container(key=f"msg-assistant-{idx}"), st.chat_message(
        "assistant", avatar=AVATARS["assistant"]
    ):
        answer = _call_api(question)
        _message_body(answer)
    chat.append(answer)


def _call_api(question: str) -> dict:
    """Interroge /v1/question ; renvoie un message prêt à afficher."""
    client = svc.authed_client()
    try:
        with st.spinner("Recherche dans la base documentaire et rédaction de la réponse…"):
            res = client.ask(question)
    except APIError as exc:
        if exc.status_code == 401:
            texte = "Session expirée ou clé révoquée : reconnectez-vous."
        elif exc.status_code == 503:
            texte = f"Assistant momentanément indisponible. {exc.detail}"
        elif exc.status_code == 422:
            texte = f"Question refusée : elle doit contenir entre {MIN_LEN} et {MAX_LEN} caractères."
        else:
            texte = f"Erreur {exc.status_code} : {exc.detail}"
        return {"role": "assistant", "content": texte, "error": True}
    except httpx.HTTPError:
        return {"role": "assistant", "error": True,
                "content": "API injoignable : vérifiez que le serveur est démarré."}
    finally:
        client.http.close()

    sources = [] if res["reponse"].strip() == PAS_TROUVE else res.get("sources", [])
    return {"role": "assistant", "content": res["reponse"], "sources": sources}
