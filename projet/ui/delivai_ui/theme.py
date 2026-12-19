"""Système de design DelivAI : jetons (couleurs, espacements) et feuille de style.

Toute la personnalisation visuelle passe par ce module : les écrans n'écrivent
jamais de CSS eux-mêmes, ils utilisent les classes ``dv-*`` définies ici ou les
conteneurs à clé (``st-key-card-*``, ``st-key-nav``…).
"""

import base64

import streamlit as st

# --- Couleurs -----------------------------------------------------------------
NAVY = "#101827"
GRAPHITE = "#182230"
BG = "#F7F8FA"
WHITE = "#FFFFFF"
SLATE = "#64748B"
SLATE_LIGHT = "#94A3B8"
BORDER = "#E4E7EC"
GOLD = "#C5A46D"
GOLD_DARK = "#8A6D3B"
SUCCESS = "#16856A"
DANGER = "#C94C4C"
WARNING = "#D99A35"
GRID = "#EEF0F3"

FONT = "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"

_LOGO_RAW = (
    '<svg width="34" height="34" viewBox="0 0 32 32" fill="none" '
    'xmlns="http://www.w3.org/2000/svg">'
    f'<rect width="32" height="32" rx="8" fill="{GOLD}"/>'
    f'<path d="M10 8.5h5.6a7.5 7.5 0 0 1 0 15H10z" stroke="{NAVY}" '
    'stroke-width="2.4" stroke-linejoin="round"/>'
    f'<circle cx="15.6" cy="16" r="2.2" fill="{NAVY}"/>'
    "</svg>"
)
# st.html (DOMPurify) retire les <svg> en ligne : le logo est servi en data-URI.
LOGO_SVG = (
    '<img alt="" width="34" height="34" style="display:block" src="data:image/svg+xml;base64,'
    + base64.b64encode(_LOGO_RAW.encode("utf-8")).decode("ascii")
    + '">'
)

_CSS = f"""
<style>
:root {{
  --dv-navy:{NAVY}; --dv-graphite:{GRAPHITE}; --dv-bg:{BG}; --dv-white:{WHITE};
  --dv-slate:{SLATE}; --dv-slate-light:{SLATE_LIGHT}; --dv-border:{BORDER};
  --dv-gold:{GOLD}; --dv-gold-dark:{GOLD_DARK}; --dv-success:{SUCCESS};
  --dv-danger:{DANGER}; --dv-warning:{WARNING};
  --dv-success-bg:#EAF4F0; --dv-danger-bg:#FAEEEE; --dv-warning-bg:#FBF4E8;
  --dv-gold-bg:rgba(197,164,109,.12);
  --dv-radius:12px; --dv-radius-sm:8px;
  --dv-shadow:0 1px 2px rgba(16,24,39,.04), 0 1px 3px rgba(16,24,39,.04);
  --dv-shadow-hover:0 4px 14px rgba(16,24,39,.07);
  --dv-ease:cubic-bezier(.2,.8,.2,1);
}}

/* ---------- Socle ---------- */
.stApp {{ background:var(--dv-bg); }}
[data-testid="stHeader"] {{ background:transparent; }}
[data-testid="stDecoration"] {{ display:none; }}
[data-testid="stMainBlockContainer"] {{
  max-width:1240px; padding-top:2.25rem; padding-bottom:4rem;
}}
.stApp [data-testid="stMarkdownContainer"] p {{ line-height:1.55; }}
h1, h2, h3 {{ letter-spacing:-.015em; }}
.dv-icon {{
  font-family:'Material Symbols Rounded'; font-weight:400; font-style:normal;
  font-size:20px; line-height:1; letter-spacing:normal; text-transform:none;
  display:inline-block; white-space:nowrap; direction:ltr;
  -webkit-font-feature-settings:'liga'; font-feature-settings:'liga';
  -webkit-font-smoothing:antialiased; vertical-align:middle;
}}
.dv-fade {{ animation:dvFade .35s var(--dv-ease) both; }}
@keyframes dvFade {{ from {{ opacity:0; transform:translateY(4px); }} to {{ opacity:1; transform:none; }} }}
@media (prefers-reduced-motion: reduce) {{ .dv-fade {{ animation:none; }} }}

/* ---------- Barre latérale ---------- */
[data-testid="stSidebar"] {{ border-right:1px solid #1F2937; }}
[data-testid="stSidebarContent"] {{ padding-top:.25rem; }}
[data-testid="stSidebarUserContent"] {{ padding-top:0; }}
.dv-brand {{ display:flex; align-items:center; gap:12px; padding:2px 2px 18px; }}
.dv-brand-name {{ font-size:19px; font-weight:650; color:#fff; letter-spacing:-.01em; line-height:1.1; }}
.dv-brand-tag {{ font-size:11.5px; color:#8B95A7; margin-top:3px; letter-spacing:.02em; }}
.dv-side-label {{
  font-size:10.5px; font-weight:600; color:#6B7689; letter-spacing:.12em;
  text-transform:uppercase; margin:18px 4px 8px;
}}
.dv-side-sep {{ height:1px; background:#222C3B; margin:16px 0 4px; }}
.st-key-nav, .st-key-nav [data-testid="stVerticalBlock"] {{ gap:2px; }}
.st-key-nav [data-testid="stElementContainer"] {{ margin:0; }}
.st-key-nav button {{
  justify-content:flex-start; width:100%; min-height:38px; padding:7px 12px;
  border-radius:8px; border:1px solid transparent; background:transparent;
  color:#AEB6C4; transition:background .18s var(--dv-ease), color .18s var(--dv-ease);
  box-shadow:none;
}}
.st-key-nav button > div {{ justify-content:flex-start; gap:10px; }}
.st-key-nav button p {{ font-size:14px; font-weight:500; }}
.st-key-nav button:hover {{ background:rgba(255,255,255,.05); color:#fff; border-color:transparent; }}
.st-key-nav button:focus-visible {{ outline:2px solid var(--dv-gold); outline-offset:1px; }}
.st-key-nav button[data-testid="stBaseButton-primary"] {{
  background:rgba(197,164,109,.13); color:#fff;
  box-shadow:inset 2px 0 0 var(--dv-gold);
}}
.st-key-nav button[data-testid="stBaseButton-primary"] span[data-testid="stIconMaterial"] {{ color:var(--dv-gold); }}
.dv-side-card {{
  background:#162031; border:1px solid #232E3F; border-radius:10px; padding:12px 14px;
}}
.dv-side-row {{ display:flex; align-items:center; justify-content:space-between; gap:8px;
  font-size:12.5px; color:#AEB6C4; padding:3px 0; }}
.dv-side-row b {{ color:#E6E9EF; font-weight:500; text-align:right; word-break:break-all; }}
.dv-dot {{ width:7px; height:7px; border-radius:50%; display:inline-block; margin-right:7px; }}
.dv-dot.ok {{ background:#2BB38A; box-shadow:0 0 0 3px rgba(43,179,138,.16); }}
.dv-dot.ko {{ background:{DANGER}; box-shadow:0 0 0 3px rgba(201,76,76,.18); }}
.dv-dot.warn {{ background:{WARNING}; box-shadow:0 0 0 3px rgba(217,154,53,.18); }}
.dv-side-foot {{ font-size:11px; color:#6B7689; margin-top:14px; padding:0 4px; line-height:1.6; }}
[data-testid="stSidebar"] [data-testid="stForm"] {{ border:none; padding:0; }}
[data-testid="stSidebar"] [data-testid="stExpander"] details {{ border-color:#232E3F; background:transparent; }}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{ font-size:12.5px; color:#AEB6C4; }}
[data-testid="stSidebar"] button[data-testid*="FormSubmit"],
[data-testid="stSidebar"] .st-key-logout button {{
  width:100%; background:var(--dv-gold); color:{NAVY}; border:none; font-weight:600;
}}
[data-testid="stSidebar"] .st-key-logout button {{ background:transparent; color:#AEB6C4; border:1px solid #2A3445; font-weight:500; }}
[data-testid="stSidebar"] .st-key-logout button:hover {{ color:#fff; border-color:#3A475C; }}
[data-testid="stSidebar"] button[data-testid*="FormSubmit"]:hover {{ background:#D2B583; color:{NAVY}; }}

/* ---------- En-tête de page ---------- */
.dv-header {{ display:flex; align-items:flex-end; justify-content:space-between; gap:24px;
  padding-bottom:20px; margin-bottom:8px; border-bottom:1px solid var(--dv-border); }}
.dv-crumb {{ font-size:12px; color:var(--dv-slate); letter-spacing:.02em; margin-bottom:8px; }}
.dv-crumb span {{ color:var(--dv-slate-light); margin:0 6px; }}
.dv-title {{ font-size:26px; font-weight:650; color:var(--dv-navy); letter-spacing:-.02em; line-height:1.2; margin:0; }}
.dv-subtitle {{ font-size:14.5px; color:var(--dv-slate); margin-top:6px; max-width:680px; }}
.dv-header-meta {{ display:flex; gap:8px; align-items:center; flex-wrap:wrap; justify-content:flex-end; }}

/* ---------- Badges & pastilles ---------- */
.dv-pill {{ display:inline-flex; align-items:center; gap:6px; padding:4px 10px; border-radius:999px;
  font-size:12px; font-weight:500; border:1px solid var(--dv-border); background:#fff; color:var(--dv-navy);
  white-space:nowrap; }}
.dv-pill .dv-icon {{ font-size:15px; }}
.dv-pill.success {{ background:var(--dv-success-bg); border-color:#CFE6DD; color:{SUCCESS}; }}
.dv-pill.danger {{ background:var(--dv-danger-bg); border-color:#F0D5D5; color:#A63E3E; }}
.dv-pill.warning {{ background:var(--dv-warning-bg); border-color:#F2E0BF; color:#9A6A1E; }}
.dv-pill.gold {{ background:var(--dv-gold-bg); border-color:rgba(197,164,109,.35); color:var(--dv-gold-dark); }}
.dv-pill.muted {{ color:var(--dv-slate); }}
.dv-pill.dark {{ background:rgba(255,255,255,.06); border-color:#2A3445; color:#E6E9EF; }}

/* ---------- Sections ---------- */
.dv-section {{ display:flex; align-items:baseline; justify-content:space-between; margin:30px 0 12px; }}
.dv-section h3 {{ font-size:15px; font-weight:600; color:var(--dv-navy); margin:0; padding:0; letter-spacing:-.005em; }}
.dv-section p {{ font-size:12.5px; color:var(--dv-slate); margin:2px 0 0; }}
.dv-eyebrow {{ font-size:11px; font-weight:600; letter-spacing:.12em; text-transform:uppercase; color:var(--dv-gold-dark); }}

/* ---------- Héros (vue d'ensemble) ---------- */
.dv-hero {{ position:relative; overflow:hidden; background:{NAVY}; border-radius:16px; padding:30px 34px;
  color:#fff; margin:6px 0 4px; border:1px solid #1F2937; }}
.dv-hero::after {{ content:""; position:absolute; right:-60px; top:-60px; width:260px; height:260px;
  border-radius:50%; border:1px solid rgba(197,164,109,.25); }}
.dv-hero::before {{ content:""; position:absolute; right:30px; top:30px; width:150px; height:150px;
  border-radius:50%; border:1px solid rgba(197,164,109,.16); }}
.dv-hero h1 {{ font-size:26px; font-weight:650; margin:6px 0 6px; color:#fff; letter-spacing:-.02em; padding:0; }}
.dv-hero p {{ color:#AEB6C4; font-size:15px; margin:0; max-width:620px; }}
.dv-hero .dv-eyebrow {{ color:var(--dv-gold); }}
.dv-hero-meta {{ display:flex; gap:8px; margin-top:18px; flex-wrap:wrap; position:relative; z-index:1; }}

/* ---------- Cartes (conteneurs à clé st-key-card-*) ---------- */
[class*="st-key-card"] {{
  background:#fff; border:1px solid var(--dv-border) !important; border-radius:var(--dv-radius);
  padding:20px 22px; box-shadow:var(--dv-shadow);
  transition:box-shadow .2s var(--dv-ease), border-color .2s var(--dv-ease);
}}
[class*="st-key-card"]:hover {{ box-shadow:var(--dv-shadow-hover); }}
.dv-card-title {{ display:flex; align-items:center; gap:10px; margin-bottom:2px; }}
.dv-card-title .dv-icon {{ font-size:18px; color:var(--dv-gold-dark); background:var(--dv-gold-bg);
  border-radius:8px; padding:6px; }}
.dv-card-title h4 {{ font-size:14.5px; font-weight:600; margin:0; padding:0; color:var(--dv-navy); }}
.dv-card-desc {{ font-size:12.5px; color:var(--dv-slate); margin:4px 0 6px; }}

/* ---------- Indicateurs (st.metric) ---------- */
[data-testid="stMetric"] {{
  background:#fff; border:1px solid var(--dv-border); border-radius:var(--dv-radius);
  padding:16px 18px 14px; box-shadow:var(--dv-shadow);
  transition:transform .2s var(--dv-ease), box-shadow .2s var(--dv-ease);
}}
[data-testid="stMetric"]:hover {{ transform:translateY(-1px); box-shadow:var(--dv-shadow-hover); }}
[data-testid="stMetricLabel"] p {{ font-size:12.5px; font-weight:500; color:var(--dv-slate); }}
[data-testid="stMetricLabel"] [data-testid="stIconMaterial"] {{ color:var(--dv-gold-dark); }}
[data-testid="stMetricValue"] {{ font-size:27px; font-weight:600; color:var(--dv-navy);
  letter-spacing:-.02em; font-variant-numeric:tabular-nums; }}
[data-testid="stMetricDelta"] {{ font-size:12px; }}

/* ---------- Boutons ---------- */
.stApp button {{ transition:background .16s var(--dv-ease), border-color .16s var(--dv-ease),
  color .16s var(--dv-ease), box-shadow .16s var(--dv-ease), transform .16s var(--dv-ease); }}
[data-testid="stMain"] button[data-testid="stBaseButton-primary"],
[data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"] {{
  background:{NAVY}; border:1px solid {NAVY}; color:#fff; font-weight:600;
  box-shadow:0 1px 2px rgba(16,24,39,.12);
}}
[data-testid="stMain"] button[data-testid="stBaseButton-primary"]:hover,
[data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"]:hover {{
  background:{GRAPHITE}; border-color:{GOLD}; box-shadow:0 0 0 3px rgba(197,164,109,.18);
}}
[data-testid="stMain"] button[data-testid="stBaseButton-secondary"] {{
  background:#fff; border:1px solid var(--dv-border); color:var(--dv-navy); font-weight:500;
}}
[data-testid="stMain"] button[data-testid="stBaseButton-secondary"]:hover {{
  border-color:var(--dv-gold); color:var(--dv-navy); background:#FDFBF7;
}}
[data-testid="stMain"] button[data-testid="stBaseButton-tertiary"] {{ color:var(--dv-gold-dark); }}

/* ---------- Actions rapides ---------- */
[class*="st-key-action"] {{
  background:#fff; border:1px solid var(--dv-border); border-radius:var(--dv-radius);
  padding:20px 20px 16px; box-shadow:var(--dv-shadow); height:100%;
  transition:transform .2s var(--dv-ease), box-shadow .2s var(--dv-ease), border-color .2s var(--dv-ease);
}}
[class*="st-key-action"]:hover {{ transform:translateY(-2px); box-shadow:var(--dv-shadow-hover);
  border-color:rgba(197,164,109,.55); }}
.dv-action-icon {{ width:38px; height:38px; border-radius:10px; display:flex; align-items:center;
  justify-content:center; background:{NAVY}; color:var(--dv-gold); margin-bottom:12px; }}
.dv-action-title {{ font-size:15px; font-weight:600; color:var(--dv-navy); }}
.dv-action-desc {{ font-size:13px; color:var(--dv-slate); margin:4px 0 6px; min-height:40px; }}

/* ---------- Formulaires ---------- */
[data-testid="stMain"] [data-testid="stForm"] {{ border:none; padding:0; background:transparent; }}
[data-testid="stMain"] [data-testid="stWidgetLabel"] p {{ font-size:13px; font-weight:500; color:#344054; }}
[data-testid="stMain"] input, [data-testid="stMain"] textarea {{ font-variant-numeric:tabular-nums; }}
[data-testid="stMain"] [data-baseweb="input"]:focus-within,
[data-testid="stMain"] [data-baseweb="select"] > div:focus-within {{
  border-color:var(--dv-gold) !important; box-shadow:0 0 0 3px rgba(197,164,109,.18);
}}
[data-testid="stMain"] [data-baseweb="input"], [data-testid="stMain"] [data-baseweb="select"] > div {{ background:#fff; }}
[data-testid="InputInstructions"] {{ display:none; }}
[data-testid="stMain"] button[data-variant="segmented_control"] {{ background:#fff; color:#344054; font-weight:500; }}
[data-testid="stMain"] button[data-variant="segmented_control"]:hover {{ color:{NAVY}; background:#FDFBF7; }}
[data-testid="stMain"] button[data-variant="segmented_control"][aria-checked="true"] {{
  background:{NAVY}; color:#fff; border-color:{NAVY}; font-weight:600;
}}
[data-testid="stMain"] button[data-variant="segmented_control"][aria-checked="true"]:hover {{ background:{GRAPHITE}; color:#fff; }}

/* ---------- Onglets ---------- */
[data-baseweb="tab-list"] {{ gap:22px; border-bottom:1px solid var(--dv-border); }}
[data-baseweb="tab"] {{ padding:10px 2px; }}
[data-baseweb="tab"] p {{ font-size:14px; font-weight:500; color:var(--dv-slate); }}
[data-baseweb="tab"][aria-selected="true"] p {{ color:var(--dv-navy); }}
[data-baseweb="tab-highlight"] {{ background:var(--dv-gold); height:2px; }}
[data-baseweb="tab-border"] {{ display:none; }}

/* ---------- Divers natifs ---------- */
[data-testid="stMain"] [data-testid="stExpander"] details {{ background:#fff; border-radius:var(--dv-radius-sm); }}
[data-testid="stAlert"] {{ border-radius:var(--dv-radius-sm); }}
[data-testid="stDataFrame"] {{ border:1px solid var(--dv-border); border-radius:var(--dv-radius-sm); overflow:hidden; }}
[data-testid="stVegaLiteChart"] {{ background:transparent; }}
[data-testid="stCaptionContainer"] {{ color:var(--dv-slate); }}

/* ---------- Encadrés (callouts) ---------- */
.dv-callout {{ display:flex; gap:12px; align-items:flex-start; padding:12px 14px; border-radius:10px;
  border:1px solid var(--dv-border); background:#fff; font-size:13px; color:#344054; line-height:1.5; }}
.dv-callout .dv-icon {{ font-size:18px; margin-top:1px; }}
.dv-callout.info .dv-icon {{ color:var(--dv-gold-dark); }}
.dv-callout.success {{ background:var(--dv-success-bg); border-color:#CFE6DD; }}
.dv-callout.success .dv-icon {{ color:{SUCCESS}; }}
.dv-callout.danger {{ background:var(--dv-danger-bg); border-color:#F0D5D5; }}
.dv-callout.danger .dv-icon {{ color:{DANGER}; }}
.dv-callout.warning {{ background:var(--dv-warning-bg); border-color:#F2E0BF; }}
.dv-callout.warning .dv-icon {{ color:{WARNING}; }}
.dv-callout b {{ color:var(--dv-navy); font-weight:600; }}

/* ---------- États vides ---------- */
.dv-empty {{ text-align:center; padding:40px 24px; border:1px dashed #D5D9E0; border-radius:var(--dv-radius);
  background:#fff; }}
.dv-empty .dv-icon {{ font-size:26px; color:var(--dv-gold-dark); background:var(--dv-gold-bg);
  border-radius:12px; padding:10px; margin-bottom:12px; }}
.dv-empty h4 {{ font-size:15px; font-weight:600; color:var(--dv-navy); margin:0 0 6px; padding:0; }}
.dv-empty p {{ font-size:13px; color:var(--dv-slate); margin:0 auto; max-width:440px; }}

/* ---------- Résultat de prédiction ---------- */
.dv-result {{ border-radius:var(--dv-radius); background:#fff; border:1px solid var(--dv-border);
  overflow:hidden; box-shadow:var(--dv-shadow); }}
.dv-result-head {{ padding:20px 22px 18px; border-bottom:1px solid var(--dv-border); position:relative; }}
.dv-result-head::before {{ content:""; position:absolute; left:0; top:0; bottom:0; width:3px; }}
.dv-result.late .dv-result-head::before {{ background:{DANGER}; }}
.dv-result.ontime .dv-result-head::before {{ background:{SUCCESS}; }}
.dv-result-status {{ display:flex; align-items:center; gap:10px; font-size:19px; font-weight:650; color:var(--dv-navy); margin-top:10px; }}
.dv-result.late .dv-result-status .dv-icon {{ color:{DANGER}; font-size:24px; }}
.dv-result.ontime .dv-result-status .dv-icon {{ color:{SUCCESS}; font-size:24px; }}
.dv-result-body {{ padding:18px 22px 20px; }}
.dv-prob-label {{ font-size:12.5px; color:var(--dv-slate); font-weight:500; }}
.dv-prob-value {{ font-size:40px; font-weight:650; color:var(--dv-navy); letter-spacing:-.03em;
  font-variant-numeric:tabular-nums; line-height:1.1; margin:2px 0 14px; }}
.dv-prob-value small {{ font-size:20px; font-weight:600; color:var(--dv-slate); margin-left:2px; }}
.dv-gauge {{ position:relative; height:8px; border-radius:999px; background:#EEF0F3; }}
.dv-gauge-fill {{ position:absolute; left:0; top:0; bottom:0; border-radius:999px;
  animation:dvGrow .6s var(--dv-ease) both; transform-origin:left; }}
@keyframes dvGrow {{ from {{ transform:scaleX(0); }} to {{ transform:scaleX(1); }} }}
.dv-gauge-mark {{ position:absolute; top:-5px; width:2px; height:18px; background:{NAVY}; border-radius:2px; }}
.dv-gauge-scale {{ display:flex; justify-content:space-between; font-size:11px; color:var(--dv-slate-light);
  margin-top:8px; font-variant-numeric:tabular-nums; }}
.dv-kv {{ display:grid; grid-template-columns:1fr auto; gap:7px 16px; font-size:13px; margin:0; }}
.dv-kv dt {{ color:var(--dv-slate); }}
.dv-kv dd {{ margin:0; color:var(--dv-navy); font-weight:500; text-align:right; font-variant-numeric:tabular-nums; }}

/* ---------- Assistant ---------- */
.dv-assist-hero {{ display:flex; gap:16px; align-items:center; padding:22px 24px; border-radius:var(--dv-radius);
  background:#fff; border:1px solid var(--dv-border); box-shadow:var(--dv-shadow); margin-bottom:14px; }}
.dv-assist-mark {{ width:44px; height:44px; flex:0 0 44px; border-radius:12px; background:{NAVY};
  display:flex; align-items:center; justify-content:center; color:var(--dv-gold); }}
.dv-assist-hero h4 {{ margin:0; padding:0; font-size:16px; font-weight:600; color:var(--dv-navy); }}
.dv-assist-hero p {{ margin:3px 0 0; font-size:13px; color:var(--dv-slate); }}
.st-key-suggestions button {{ width:100%; justify-content:flex-start; text-align:left; min-height:52px;
  padding:10px 14px; background:#fff; border:1px solid var(--dv-border); }}
.st-key-suggestions button > div {{ justify-content:flex-start; }}
.st-key-suggestions button:hover {{ border-color:var(--dv-gold); background:#FDFBF7; transform:translateY(-1px); }}
[data-testid="stChatMessage"] {{ background:#fff; border:1px solid var(--dv-border); border-radius:14px;
  padding:14px 16px; box-shadow:var(--dv-shadow); margin-bottom:4px; }}
[class*="st-key-msg-user"] [data-testid="stChatMessage"] {{ background:#F1F3F6; border-color:#E4E7EC;
  box-shadow:none; width:auto; max-width:82%; margin-left:auto; }}
[class*="st-key-msg-assistant"] [data-testid="stChatMessage"] {{ width:auto; max-width:94%; }}
[data-testid="stChatMessage"] [data-testid="stChatMessageAvatarCustom"],
[data-testid="stChatMessage"] [data-testid*="stChatMessageAvatar"] {{ border-radius:8px; }}
.dv-sources {{ margin-top:12px; padding-top:12px; border-top:1px solid #EEF0F3; }}
.dv-sources-label {{ font-size:11px; font-weight:600; letter-spacing:.1em; text-transform:uppercase;
  color:var(--dv-slate); margin-bottom:8px; }}
.dv-source {{ display:inline-flex; align-items:center; gap:8px; padding:6px 10px 6px 8px; border-radius:8px;
  border:1px solid var(--dv-border); background:#FAFBFC; margin:0 6px 6px 0; font-size:12.5px; color:var(--dv-navy); }}
.dv-source .dv-icon {{ font-size:16px; color:var(--dv-gold-dark); }}
.dv-source code {{ font-size:11px; color:var(--dv-slate); background:none; padding:0; }}
[data-testid="stBottom"] > div {{ background:var(--dv-bg); }}
[data-testid="stChatInput"] {{ border-radius:14px; border:1px solid var(--dv-border); background:#fff;
  box-shadow:0 4px 18px rgba(16,24,39,.06); }}
[data-testid="stChatInput"]:focus-within {{ border-color:var(--dv-gold); box-shadow:0 0 0 3px rgba(197,164,109,.18); }}
[data-testid="stChatInputSubmitButton"] {{ background:{NAVY}; color:#fff; border-radius:10px; }}

/* ---------- Pied de page ---------- */
.dv-footer {{ margin-top:40px; padding-top:16px; border-top:1px solid var(--dv-border);
  font-size:12px; color:var(--dv-slate-light); display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; }}

/* ---------- Responsive ---------- */
@media (max-width: 900px) {{
  .dv-header {{ flex-direction:column; align-items:flex-start; }}
  .dv-header-meta {{ justify-content:flex-start; }}
  .dv-hero {{ padding:24px; }}
  [class*="st-key-msg-user"] [data-testid="stChatMessage"],
  [class*="st-key-msg-assistant"] [data-testid="stChatMessage"] {{ max-width:100%; }}
}}
</style>
"""


def inject_css() -> None:
    """Injecte la feuille de style globale (à appeler une fois par exécution)."""
    st.html(_CSS)
