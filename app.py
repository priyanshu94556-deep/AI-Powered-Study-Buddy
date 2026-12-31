"""
AI Study Buddy - Streamlit web application.
Run with:  streamlit run app.py
"""

import datetime
import html
from typing import List, cast

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from study_buddy.ai_engine import ask, friendly_error
from study_buddy.auth import send_password_reset, sign_in, sign_up
from study_buddy.explainer import explain_concept
from study_buddy.firebase_setup import is_firebase_configured
from study_buddy.flashcard_generator import Flashcard, generate_flashcards
from study_buddy.quiz_generator import MCQOption, QuizQuestion, generate_quiz
from study_buddy.storage import (
    add_note,
    add_study_session,
    add_task,
    delete_note,
    delete_study_session,
    delete_task,
    get_analytics,
    get_notes,
    get_quiz_scores,
    get_study_plan,
    get_tasks,
    load_history,
    save_history,
    save_profile,
    save_quiz_score,
    update_note,
    update_study_session,
    update_task,
)
from study_buddy.summarizer import summarize_notes

FIREBASE_ON = is_firebase_configured()

st.set_page_config(
    page_title="AI Study Buddy",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Theme: warm paper background, deep green sidebar, teal primary,
# terracotta accent. Serif headings for a calm, academic feel.
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
div[data-testid="stSidebarNav"] { display: none; }
html, body, [class*="css"] {
    font-family: -apple-system, "Segoe UI", system-ui, sans-serif;
}
.stApp { background: #FAF6EF; color: #22312E; }
.main .block-container {
    padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1120px;
}
h1, h2, h3 { font-family: Georgia, "Times New Roman", serif; color: #1C2B27; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #14342F;
    border-right: 1px solid #0E2925;
}
section[data-testid="stSidebar"] * { color: #F7F3E8; }
section[data-testid="stSidebar"] hr {
    border-color: rgba(237,230,214,0.18) !important; margin: 12px 0 !important;
}
.brand { padding: 22px 10px 10px 10px; }
.brand-name {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 1.45rem; font-weight: 700; color: #FAF6EF; line-height: 1.15;
}
.brand-sub { font-size: 0.8rem; color: #D9E4DA; margin-top: 4px; letter-spacing: 0.04em; }
.side-note { font-size: 0.82rem; color: #E3EBE0; font-weight: 600; padding: 2px 10px; line-height: 1.5; }
.side-email {
    font-size: 0.86rem; color: #FAF6EF; padding: 0 10px 10px 10px;
    font-weight: 600; word-break: break-all;
}
.side-foot { text-align: center; padding-top: 10px; font-size: 0.74rem; color: #B9C8BE; }

section[data-testid="stSidebar"] div[data-testid="stButton"] > button {
    background: transparent !important; color: #FFFFFF !important;
    border: 1px solid rgba(255,255,255,0.28) !important;
    font-weight: 600 !important; font-size: 0.96rem !important;
    text-align: left !important; padding: 10px 14px !important;
    border-radius: 9px !important; width: 100% !important;
}
section[data-testid="stSidebar"] div[data-testid="stButton"] > button:hover {
    background: rgba(255,255,255,0.14) !important; color: #FFFFFF !important;
    border-color: rgba(255,255,255,0.55) !important;
}
section[data-testid="stSidebar"] div[data-testid="stButton"] > button p {
    color: #FFFFFF !important; font-weight: 600 !important;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    color: #FFFFFF !important; font-weight: 600 !important; font-size: 0.92rem !important;
}

/* Dashboard hero */
.hero {
    background: #14342F; border-radius: 18px; padding: 40px 44px;
    margin-bottom: 26px; border-bottom: 4px solid #C75B39;
}
.hero-eyebrow {
    display: inline-block; border: 1px solid rgba(237,230,214,0.45);
    color: #E8DCC3; font-size: 0.7rem; font-weight: 700;
    letter-spacing: 0.14em; text-transform: uppercase;
    border-radius: 20px; padding: 4px 14px; margin-bottom: 16px;
}
.hero-title {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 2.2rem; font-weight: 700; color: #FAF6EF; line-height: 1.15; margin-bottom: 8px;
}
.hero-sub { font-size: 1.02rem; color: #E3EBE0; font-weight: 500; margin-bottom: 4px; }
.hero-tagline { font-size: 0.94rem; color: #D9E4DA; }
.hero-tagline strong { color: #FAF6EF; }

/* Cards */
.metric-card {
    background: #FFFFFF; border: 1px solid #D8C9AC; border-top: 4px solid #0E6B5C;
    border-radius: 14px; padding: 22px 14px 18px 14px; text-align: center;
    box-shadow: 0 4px 14px rgba(34,49,46,0.08);
}
.metric-card .mc-value {
    font-family: -apple-system, "Segoe UI", system-ui, sans-serif;
    font-size: 1.85rem; font-weight: 800; color: #10251F; display: block; line-height: 1.1;
    font-variant-numeric: tabular-nums;
}
.metric-card .mc-label {
    font-size: 0.74rem; color: #3F4F47; font-weight: 700; margin-top: 6px;
    display: block; text-transform: uppercase; letter-spacing: 0.07em;
}
.mc-accent { border-top-color: #C75B39; }
.mc-sand { border-top-color: #C9A227; }

.action-tile {
    background: #FFFFFF; border: 1px solid #E7DCCB; border-radius: 14px;
    padding: 24px 18px 20px 18px; text-align: left; min-height: 118px;
    box-shadow: 0 2px 10px rgba(34,49,46,0.05); margin-bottom: 8px;
}
.action-tile-label {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 1.12rem; font-weight: 700; color: #14342F; display: block; margin-bottom: 5px;
}
.action-tile-desc { font-size: 0.86rem; color: #3F4F47; line-height: 1.5; }
.action-tile-rule { width: 34px; height: 3px; background: #C75B39; border-radius: 2px; margin-bottom: 14px; }

.section-hd {
    font-size: 0.72rem; font-weight: 700; text-transform: uppercase;
    letter-spacing: 0.12em; color: #3F4F47; margin: 0 0 12px 0;
    display: flex; align-items: center; gap: 12px;
}
.section-hd::after { content: ""; flex: 1; height: 1px; background: #E0D4BE; }

.page-head { border-bottom: 2px solid #E7DCCB; padding-bottom: 14px; margin-bottom: 24px; }
.page-head h2 { margin: 0 0 4px 0; font-size: 1.65rem; }
.page-head p { margin: 0; font-size: 0.94rem; color: #3F4F47; }

.content-card {
    background: #FFFFFF; border: 1px solid #E7DCCB; border-radius: 14px;
    padding: 22px 24px; margin-bottom: 16px;
    box-shadow: 0 2px 10px rgba(34,49,46,0.04); line-height: 1.7;
}
.result-card {
    background: #FFFFFF; border: 1px solid #E7DCCB; border-left: 4px solid #0E6B5C;
    border-radius: 10px; padding: 22px 24px; margin-bottom: 14px;
    line-height: 1.8; color: #22312E; font-size: 0.95rem;
}

/* Lists */
.task-item, .session-card {
    display: flex; align-items: center; gap: 12px; padding: 12px 16px;
    background: #FFFFFF; border: 1px solid #EDE3D2; border-radius: 10px; margin-bottom: 7px;
}
.task-done, .session-done { background: #EFF5F0; border-color: #CBDCCB; }
.task-done .item-title, .session-done .item-title { text-decoration: line-through; color: #68756F; }
.item-title { font-weight: 600; font-size: 0.94rem; color: #22312E; }
.item-meta { font-size: 0.8rem; color: #3F4F47; margin-top: 2px; }
.priority-high { border-left: 4px solid #C0392B; }
.priority-medium { border-left: 4px solid #C9A227; }
.priority-low { border-left: 4px solid #0E6B5C; }
.status-tag {
    font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em;
    color: #0A4F43; background: #E2EFE9; border-radius: 12px; padding: 3px 10px; white-space: nowrap;
}
.status-tag.pending { color: #8A5A12; background: #F7ECD2; }

/* Flashcards */
.fc-term {
    background: #14342F; border-radius: 16px; padding: 44px 32px; text-align: center;
    font-family: Georgia, "Times New Roman", serif;
    font-size: 1.5rem; font-weight: 700; color: #FAF6EF; margin-bottom: 14px;
    min-height: 130px; display: flex; align-items: center; justify-content: center;
    border-bottom: 4px solid #C75B39;
}
.fc-def {
    background: #EFF5F0; border: 1px solid #CBDCCB; border-radius: 12px;
    padding: 20px 24px; color: #22312E; margin-bottom: 20px; line-height: 1.75; font-size: 0.96rem;
}
.fc-counter {
    text-align: center; font-size: 0.78rem; color: #68756F; margin-bottom: 8px;
    font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
}

/* Quiz */
.quiz-correct {
    background: #EFF5F0; border: 1px solid #A9CBB2; border-radius: 10px;
    padding: 12px 16px; color: #1E4634; margin-bottom: 4px; font-size: 0.94rem; line-height: 1.6;
}
.quiz-wrong {
    background: #FBF0EC; border: 1px solid #E5B7A6; border-radius: 10px;
    padding: 12px 16px; color: #6E2B18; margin-bottom: 4px; font-size: 0.94rem; line-height: 1.6;
}
.quiz-explanation {
    background: #FAF3DF; border-left: 3px solid #C9A227; border-radius: 6px;
    padding: 9px 14px; color: #5C4A12; font-size: 0.88rem; margin: 4px 0 14px 0; line-height: 1.6;
}
.score-badge {
    display: inline-block; padding: 10px 30px; border-radius: 24px;
    font-size: 1.1rem; font-weight: 800;
}

/* Notes */
.note-card {
    background: #FFFFFF; border: 1px solid #E7DCCB; border-left: 4px solid #C9A227;
    border-radius: 10px; padding: 16px 18px; margin-bottom: 10px;
}
.note-card h4 { margin: 0 0 6px 0; color: #22312E; font-size: 1rem; }
.note-card p { margin: 0; color: #33413A; font-size: 0.9rem; line-height: 1.65; }
.note-date { font-size: 0.74rem; font-weight: 400; color: #9AA69E; margin-left: 8px; }

/* Auth */
.auth-head { text-align: center; margin: 26px 0 8px 0; }
.auth-head h1 { font-size: 2rem; margin: 0 0 6px 0; }
.auth-head p { color: #68756F; font-size: 0.95rem; margin: 0; }
.auth-rule { width: 52px; height: 3px; background: #C75B39; border-radius: 2px; margin: 16px auto 0 auto; }
.demo-box {
    background: #F3ECDB; border: 1px solid #E0D4BE; border-radius: 10px;
    padding: 12px 16px; font-size: 0.86rem; color: #4C5A54; line-height: 1.7; margin-top: 14px;
}

/* Controls: button colours fixed so text is visible in Light and Dark */
div[data-testid="stButton"] > button,
div[data-testid="stFormSubmitButton"] > button {
    border-radius: 9px !important; font-weight: 600 !important; font-size: 0.9rem !important;
    background: #FFFFFF !important; color: #14342F !important;
    border: 1px solid #B9A87F !important;
}
div[data-testid="stButton"] > button p,
div[data-testid="stFormSubmitButton"] > button p {
    color: #14342F !important; font-weight: 600 !important;
}
div[data-testid="stButton"] > button:hover,
div[data-testid="stFormSubmitButton"] > button:hover {
    background: #F3ECDB !important; color: #14342F !important;
    border-color: #0E6B5C !important;
}
button[kind="primary"], [data-testid="stBaseButton-primary"] {
    background: #0E6B5C !important; color: #FFFFFF !important;
    border: 1px solid #0E6B5C !important;
}
button[kind="primary"] p, [data-testid="stBaseButton-primary"] p {
    color: #FFFFFF !important;
}
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {
    background: #12836E !important; color: #FFFFFF !important;
}
div[data-testid="stMetric"] {
    background: #FFFFFF; border: 1px solid #E7DCCB; border-top: 3px solid #0E6B5C;
    border-radius: 12px; padding: 16px 14px; color: #14342F !important;
}
div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p,
div[data-testid="stMetricLabel"] div {
    color: #3F4F47 !important; font-weight: 700 !important;
}
div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] div {
    font-family: -apple-system, "Segoe UI", system-ui, sans-serif;
    font-weight: 800; color: #10251F !important;
    font-variant-numeric: tabular-nums;
}
.tag {
    display: inline-block; background: #E2EFE9; color: #0A4F43; border-radius: 20px;
    padding: 3px 12px; font-size: 0.8rem; font-weight: 600; margin: 3px 2px;
}
</style>
""",
    unsafe_allow_html=True,
)

# Theme mode: Light / Dark, chosen from the top-right of the page.
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "Light"

if st.session_state.theme_mode == "Dark":
    st.markdown(
        """
<style>
.stApp { background: #101613; color: #E6EDE8; }
h1, h2, h3 { color: #F2EFE4; }
.page-head { border-bottom-color: #2C3A34; }
.page-head p, .section-hd { color: #9DB4A6; }
.section-hd::after { background: #2C3A34; }
.metric-card, .action-tile, .content-card, .result-card,
.task-item, .session-card, .note-card, div[data-testid="stMetric"] {
    background: #1A2420; border-color: #2C3A34; color: #E6EDE8;
    box-shadow: none;
}
.metric-card .mc-value, .action-tile-label, .item-title,
.note-card h4, div[data-testid="stMetricValue"],
div[data-testid="stMetricValue"] div { color: #F2EFE4 !important; }
div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p,
div[data-testid="stMetricLabel"] div { color: #9DB4A6 !important; }
.metric-card .mc-label, .action-tile-desc, .item-meta,
.note-card p, .fc-counter { color: #9DB4A6; }
.task-done, .session-done { background: #16241C; border-color: #2E4A3A; }
.fc-def { background: #16241C; border-color: #2E4A3A; color: #E6EDE8; }
.quiz-correct { background: #16241C; border-color: #2E4A3A; color: #CDE8D6; }
.quiz-wrong { background: #2A1A16; border-color: #5C3428; color: #F3D2C4; }
.quiz-explanation { background: #26200F; color: #EBD9A0; }
.demo-box { background: #1E2A24; border-color: #2C3A34; color: #C9D6CB; }
.tag { background: #1E3A32; color: #BFE3D4; }
.auth-head p { color: #9DB4A6; }
div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea,
div[data-testid="stNumberInput"] input,
div[data-testid="stDateInput"] input {
    background: #1A2420 !important; color: #E6EDE8 !important;
    border-color: #2C3A34 !important;
}
div[data-baseweb="select"] > div {
    background: #1A2420 !important; color: #E6EDE8 !important;
    border-color: #2C3A34 !important;
}
div[data-testid="stExpander"] {
    background: #1A2420; border-color: #2C3A34; color: #E6EDE8;
}
header[data-testid="stHeader"] { background: #101613 !important; }
div[data-testid="stButton"] > button,
div[data-testid="stFormSubmitButton"] > button {
    background: #1E3A32 !important; color: #FFFFFF !important;
    border: 1px solid #3A5A4E !important;
}
div[data-testid="stButton"] > button p,
div[data-testid="stFormSubmitButton"] > button p {
    color: #FFFFFF !important;
}
div[data-testid="stButton"] > button:hover,
div[data-testid="stFormSubmitButton"] > button:hover {
    background: #28503F !important; color: #FFFFFF !important;
    border-color: #12836E !important;
}
button[kind="primary"], [data-testid="stBaseButton-primary"] {
    background: #12836E !important; color: #FFFFFF !important;
    border: 1px solid #12836E !important;
}
button[kind="primary"] p, [data-testid="stBaseButton-primary"] p {
    color: #FFFFFF !important;
}
section[data-testid="stSidebar"] div[data-testid="stButton"] > button {
    background: transparent !important; color: #FFFFFF !important;
    border: 1px solid rgba(255,255,255,0.28) !important;
}
label p, [data-testid="stRadio"] label p, [data-testid="stCheckbox"] label p,
[data-testid="stCaptionContainer"] p, .stCaption {
    color: #E6EDE8 !important;
}
input::placeholder, textarea::placeholder { color: #8FA89A !important; }
div[data-baseweb="select"] * { color: #E6EDE8 !important; }
button[data-baseweb="tab"] { color: #C9D6CB !important; }
button[data-baseweb="tab"][aria-selected="true"] { color: #FFFFFF !important; }
</style>
""",
        unsafe_allow_html=True,
    )

_current_slug = st.session_state.get("current_page", "Dashboard").lower().replace(" ", "_")
st.markdown(
    f"<style>section[data-testid='stSidebar'] .st-key-navbtn_{_current_slug} button {{"
    "background: #12836E !important; border-color: #12836E !important;"
    "color: #FFFFFF !important; }</style>",
    unsafe_allow_html=True,
)

PAGES_GUEST = ["Dashboard", "AI Flashcards", "AI Quiz", "AI Study Coach", "About"]
PAGES_AUTH = [
    "Dashboard",
    "My Tasks",
    "Study Plan",
    "AI Flashcards",
    "AI Quiz",
    "Notes",
    "Analytics",
    "AI Study Coach",
    "History",
    "About",
]
AUTH_PAGES = {"Login", "Sign Up"}


def _init_state():
    defaults = {
        "current_page": "Dashboard",
        "nav_history": ["Dashboard"],
        "user": None,
        "explain_result": None,
        "summarize_result": None,
        "quiz_questions": [],
        "quiz_submitted": False,
        "quiz_answers": {},
        "quiz_error": None,
        "quiz_loading": False,
        "quiz_topic_used": "",
        "quiz_type_used": "mcq",
        "quiz_score_saved": False,
        "flashcards": [],
        "fc_index": 0,
        "fc_revealed": False,
        "fc_error": None,
        "fc_loading": False,
        "dash_action": None,
        "dash_result": None,
        "dash_error": None,
        "note_edit_id": None,
        "coach_result": None,
        "coach_error": None,
        "coach_loading": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


_init_state()


def esc(text) -> str:
    return html.escape(str(text))


def rich_text(text) -> str:
    """Escape AI / user text, keep line breaks, render **bold** as bold
    so raw markdown stars never show in AI results."""
    import re as _re

    safe = esc(text)
    safe = _re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)
    safe = _re.sub(r"(?m)^#{1,6}\s+", "", safe)
    return safe.replace("\n", "<br>")


def _go(page: str) -> None:
    hist = st.session_state.nav_history
    if not hist or hist[-1] != page:
        hist.append(page)
    st.session_state.current_page = page
    st.rerun()


def _go_back() -> None:
    if st.session_state.current_page in AUTH_PAGES:
        st.session_state.nav_history = ["Dashboard"]
        st.session_state.current_page = "Dashboard"
        st.rerun()
        return
    hist = st.session_state.nav_history
    if len(hist) >= 2:
        hist.pop()
        st.session_state.current_page = hist[-1]
        st.rerun()


def _render_back_button() -> None:
    current = st.session_state.current_page
    if current in AUTH_PAGES:
        col_btn, _ = st.columns([1, 6])
        with col_btn:
            if st.button("Back to Dashboard", key="back_btn", use_container_width=True):
                _go_back()
        return
    hist = st.session_state.nav_history
    if len(hist) < 2:
        return
    col_btn, _ = st.columns([1, 6])
    with col_btn:
        if st.button(f"Back to {hist[-2]}", key="back_btn", use_container_width=True):
            _go_back()


def _uid():
    user = st.session_state.get("user")
    return user["uid"] if user else None


def _save_hist(entry_type: str, user_input: str, result) -> None:
    if not _uid():
        return
    try:
        save_history(_uid(), entry_type, user_input, result)
    except Exception:
        pass


def _page_head(title: str, subtitle: str) -> None:
    st.markdown(
        f"<div class='page-head'><h2>{esc(title)}</h2><p>{esc(subtitle)}</p></div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Login / Sign Up / Reset Password
# ---------------------------------------------------------------------------
def _render_auth_panel(initial_mode: str = "Sign In") -> None:
    _render_back_button()
    _, center, _ = st.columns([1, 1.4, 1])
    with center:
        st.markdown(
            "<div class='auth-head'><h1>AI Study Buddy</h1>"
            "<p>Sign in to save your tasks, notes, study plan, history and progress.</p>"
            "<div class='auth-rule'></div></div>",
            unsafe_allow_html=True,
        )
        modes = ["Sign In", "Sign Up", "Reset Password"]
        mode = st.radio(
            "auth_mode_sel",
            modes,
            index=modes.index(initial_mode),
            horizontal=True,
            label_visibility="collapsed",
            key="auth_mode_radio",
        )
        with st.form("auth_form", clear_on_submit=False):
            email = st.text_input("Email address", placeholder="you@example.com")
            password = ""
            if mode != "Reset Password":
                password = st.text_input("Password", type="password", placeholder="Your password")
            if mode == "Sign Up":
                st.caption("Password must be at least 6 characters.")
            btn_label = {
                "Sign In": "Sign In",
                "Sign Up": "Create Account",
                "Reset Password": "Send Reset Link",
            }[mode]
            submitted = st.form_submit_button(btn_label, type="primary", use_container_width=True)

        if not FIREBASE_ON:
            st.markdown(
                "<div class='demo-box'><strong>Demo account</strong> (local mode, "
                "before Firebase is connected)<br>"
                "Email: demo@studybuddy.local<br>Password: study123</div>",
                unsafe_allow_html=True,
            )

        if submitted:
            email = email.strip()
            if not email:
                st.warning("Please enter your email address.")
                return
            if mode != "Reset Password" and not password:
                st.warning("Please enter your password.")
                return
            try:
                if mode == "Sign In":
                    user = sign_in(email, password)
                elif mode == "Sign Up":
                    user = sign_up(email, password)
                else:
                    send_password_reset(email)
                    st.success("Reset email sent. Please check your inbox.")
                    return
            except RuntimeError as exc:
                st.error(str(exc))
                return
            st.session_state.user = user
            st.session_state.nav_history = ["Dashboard"]
            st.session_state.current_page = "Dashboard"
            try:
                save_profile(user["uid"], user["email"])
            except Exception:
                pass
            st.rerun()


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        "<div class='brand'><div class='brand-name'>AI Study Buddy</div>"
        "<div class='brand-sub'>PERSONAL LEARNING ASSISTANT</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown("<hr>", unsafe_allow_html=True)

    nav_items = PAGES_AUTH if st.session_state.user else PAGES_GUEST
    current = st.session_state.current_page
    for item in nav_items:
        slug = item.lower().replace(" ", "_")
        # NOTE: key must not collide with session-state keys like nav_history
        if st.button(item, key=f"navbtn_{slug}", use_container_width=True):
            _go(item)

    st.markdown("<hr>", unsafe_allow_html=True)

    if st.session_state.user:
        st.markdown("<div class='side-note'>Signed in as</div>", unsafe_allow_html=True)
        st.markdown(
            f"<div class='side-email'>{esc(st.session_state.user.get('email', ''))}</div>",
            unsafe_allow_html=True,
        )
        if st.button("Sign Out", use_container_width=True, key="sign_out_btn"):
            st.session_state.user = None
            st.session_state.nav_history = ["Dashboard"]
            st.session_state.current_page = "Dashboard"
            st.rerun()
    else:
        st.markdown(
            "<div class='side-note'>Browsing as guest. Login to unlock tasks, "
            "study plan, notes, analytics and history.</div>",
            unsafe_allow_html=True,
        )
        col_login, col_signup = st.columns(2)
        with col_login:
            if st.button("Login", use_container_width=True, key="sb_login"):
                _go("Login")
        with col_signup:
            if st.button("Sign Up", use_container_width=True, key="sb_signup"):
                _go("Sign Up")

    st.markdown("<div class='side-foot'>AI Study Buddy</div>", unsafe_allow_html=True)


# Theme toggle at the top-right of the page, next to Streamlit's own
# three-dot menu (custom controls cannot be placed inside that menu).
_theme_spacer, _theme_col = st.columns([5, 1.6])
with _theme_col:
    st.radio(
        "Theme",
        ["Light", "Dark"],
        horizontal=True,
        label_visibility="collapsed",
        key="theme_mode",
    )


# ---------------------------------------------------------------------------
# Shared list renderers
# ---------------------------------------------------------------------------
def _render_tasks(task_list: list, uid, show_complete_btn: bool = True, key_prefix: str = "task") -> None:
    if not task_list:
        st.info("No tasks here.")
        return
    for task in task_list:
        priority = task.get("priority", "Medium")
        done_cls = "task-done" if task.get("completed") else ""
        due = task.get("due_date", "")
        due_str = f" | Due: {esc(due)}" if due else ""
        col_main, col_act = st.columns([4, 1])
        with col_main:
            st.markdown(
                f"<div class='task-item {done_cls} priority-{priority.lower()}'>"
                f"<div><div class='item-title'>{esc(task['title'])}</div>"
                f"<div class='item-meta'>{esc(priority)} priority{due_str}</div></div></div>",
                unsafe_allow_html=True,
            )
        with col_act:
            if uid:
                if show_complete_btn:
                    if st.button("Done", key=f"{key_prefix}_done_{task['id']}", use_container_width=True):
                        update_task(uid, task["id"], completed=True)
                        st.rerun()
                else:
                    if st.button("Reopen", key=f"{key_prefix}_undo_{task['id']}", use_container_width=True):
                        update_task(uid, task["id"], completed=False)
                        st.rerun()
                if st.button("Delete", key=f"{key_prefix}_del_{task['id']}", use_container_width=True):
                    delete_task(uid, task["id"])
                    st.rerun()


def _render_plan(sessions: list, uid, key_prefix: str = "plan") -> None:
    if not sessions:
        st.info("No sessions here.")
        return
    for session in sessions:
        done = session.get("completed", False)
        done_cls = "session-done" if done else ""
        status = "Completed" if done else "Pending"
        tag_cls = "status-tag" if done else "status-tag pending"
        col_info, col_btn = st.columns([5, 1])
        with col_info:
            st.markdown(
                f"<div class='session-card {done_cls}'><div style='flex:1;'>"
                f"<div class='item-title'>{esc(session.get('subject', ''))} - "
                f"{esc(session.get('task', ''))}</div>"
                f"<div class='item-meta'>{esc(session.get('date', ''))} | "
                f"{session.get('duration_min', 0)} minutes</div></div>"
                f"<span class='{tag_cls}'>{status}</span></div>",
                unsafe_allow_html=True,
            )
        with col_btn:
            if uid:
                if not done:
                    if st.button("Done", key=f"{key_prefix}_done_{session['id']}", use_container_width=True):
                        update_study_session(uid, session["id"], completed=True)
                        st.rerun()
                if st.button("Delete", key=f"{key_prefix}_del_{session['id']}", use_container_width=True):
                    delete_study_session(uid, session["id"])
                    st.rerun()


# ---------------------------------------------------------------------------
# Page routing
# ---------------------------------------------------------------------------
page = st.session_state.current_page

if page in AUTH_PAGES:
    if not _uid():
        _render_auth_panel(initial_mode="Sign In" if page == "Login" else "Sign Up")
    else:
        _go("Dashboard")
    st.stop()

_render_back_button()

# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
if page == "Dashboard":
    uid = _uid()
    if uid:
        st.markdown(
            "<div class='hero'><div class='hero-eyebrow'>Your AI-Powered Study Companion</div>"
            "<div class='hero-title'>AI-Powered Study Buddy</div>"
            "<div class='hero-sub'>Your Personal AI Learning Assistant</div>"
            "<div class='hero-tagline'>Learn smarter. Study better. Achieve more.</div></div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            "<div class='hero'><div class='hero-eyebrow'>Your AI-Powered Study Companion</div>"
            "<div class='hero-title'>AI-Powered Study Buddy</div>"
            "<div class='hero-sub'>Your Personal AI Learning Assistant</div>"
            "<div class='hero-tagline'>Use all AI features as a <strong>guest</strong>, or "
            "<strong>Login / Sign Up</strong> to save your progress, tasks, notes and history.</div></div>",
            unsafe_allow_html=True,
        )
        cta1, cta2, _ = st.columns([1, 1, 4])
        with cta1:
            if st.button("Login", type="primary", use_container_width=True, key="hero_login"):
                _go("Login")
        with cta2:
            if st.button("Sign Up", use_container_width=True, key="hero_signup"):
                _go("Sign Up")

    if uid:
        analytics = get_analytics(uid)
        tasks_all = get_tasks(uid)
        total_tasks = analytics["total_tasks"]
        completed_tasks = analytics["completed_tasks"]
        study_min = analytics["total_study_min"]
        streak = analytics.get("streak_days", 0)
        progress_pct = round(completed_tasks / total_tasks * 100) if total_tasks else 0
    else:
        total_tasks = completed_tasks = study_min = progress_pct = streak = 0
        tasks_all = []

    if uid:
        st.markdown("<div class='section-hd'>Your Progress</div>", unsafe_allow_html=True)
        study_hrs = f"{study_min // 60}h {study_min % 60}m"
        metric_cols = st.columns(5)
        for col, value, label, extra in [
            (metric_cols[0], total_tasks, "Total Assignments", ""),
            (metric_cols[1], completed_tasks, "Completed Tasks", ""),
            (metric_cols[2], f"{streak} days", "Study Streak", "mc-accent"),
            (metric_cols[3], study_hrs, "Study Time", "mc-sand"),
            (metric_cols[4], f"{progress_pct}%", "Overall Progress", ""),
        ]:
            col.markdown(
                f"<div class='metric-card {extra}'><span class='mc-value'>{esc(value)}</span>"
                f"<span class='mc-label'>{esc(label)}</span></div>",
                unsafe_allow_html=True,
            )
        st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<div class='section-hd'>AI Tools</div>", unsafe_allow_html=True)
    tile_cols = st.columns(4)
    for col, label, desc in [
        (tile_cols[0], "Explain", "Explain any concept in simple language"),
        (tile_cols[1], "Summarize", "Condense your notes into key points"),
        (tile_cols[2], "AI Quiz", "Test yourself with AI-generated quizzes"),
        (tile_cols[3], "Flashcards", "Generate flip-card study sets"),
    ]:
        col.markdown(
            f"<div class='action-tile'><div class='action-tile-rule'></div>"
            f"<span class='action-tile-label'>{esc(label)}</span>"
            f"<span class='action-tile-desc'>{esc(desc)}</span></div>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        "<div class='content-card'><p style='margin:0; font-weight:600;'>"
        "Enter a topic or paste notes, then choose an action:</p></div>",
        unsafe_allow_html=True,
    )
    dash_input = st.text_area(
        "dash_input",
        height=130,
        placeholder="For example: Photosynthesis, Python loops, causes of World War II...",
        label_visibility="collapsed",
        key="dash_input_area",
    )
    qc1, qc2, qc3, qc4 = st.columns(4)
    with qc1:
        exp_btn = st.button("Explain", use_container_width=True, type="primary", key="dash_exp")
    with qc2:
        sum_btn = st.button("Summarize", use_container_width=True, key="dash_sum")
    with qc3:
        quiz_btn = st.button("Quiz", use_container_width=True, key="dash_quiz")
    with qc4:
        flash_btn = st.button("Flashcards", use_container_width=True, key="dash_flash")

    triggered = None
    if exp_btn:
        triggered = "explain"
    elif sum_btn:
        triggered = "summarize"
    elif quiz_btn:
        triggered = "quiz"
    elif flash_btn:
        triggered = "flashcards"

    if triggered:
        raw = dash_input.strip() if dash_input else ""
        if not raw:
            st.warning("Please enter a topic or notes first.")
        else:
            st.session_state.dash_action = triggered
            st.session_state.dash_result = None
            st.session_state.dash_error = None
            with st.spinner("Generating..."):
                try:
                    if triggered == "explain":
                        result = explain_concept(raw)
                    elif triggered == "summarize":
                        result = summarize_notes(raw)
                    elif triggered == "quiz":
                        result = generate_quiz(raw, 5, "mcq")
                    else:
                        result = generate_flashcards(raw, 6, False)
                    st.session_state.dash_result = result
                    _save_hist(triggered, raw, result)
                except Exception as exc:
                    st.session_state.dash_error = friendly_error(exc)

    if st.session_state.dash_error:
        st.error(st.session_state.dash_error)

    if st.session_state.dash_result is not None and not st.session_state.dash_error:
        action = st.session_state.dash_action
        result = st.session_state.dash_result
        st.markdown("---")
        if action in ("explain", "summarize") and isinstance(result, str):
            heading = "Explanation" if action == "explain" else "Summary"
            st.markdown(f"<div class='section-hd'>{heading}</div>", unsafe_allow_html=True)
            st.markdown(
                f"<div class='result-card'>{rich_text(result)}</div>",
                unsafe_allow_html=True,
            )
        elif action == "quiz" and isinstance(result, list):
            st.markdown("<div class='section-hd'>Quiz Preview</div>", unsafe_allow_html=True)
            for question in cast(List[QuizQuestion], result):
                with st.expander(f"Q{question.number}: {question.question}"):
                    if question.is_mcq and question.options:
                        for option in cast(List[MCQOption], question.options):
                            mark = " (correct)" if option.is_correct else ""
                            st.markdown(f"**{option.label})** {option.text}{mark}")
                    if question.explanation:
                        st.info(question.explanation)
            st.caption("Use AI Quiz in the sidebar for the full interactive experience.")
        elif action == "flashcards" and isinstance(result, list):
            st.markdown("<div class='section-hd'>Flashcard Preview</div>", unsafe_allow_html=True)
            for card in cast(List[Flashcard], result):
                with st.expander(card.term):
                    st.markdown(f"**Definition:** {card.definition}")
            st.caption("Use AI Flashcards in the sidebar for the full flip-card experience.")

    if uid and tasks_all:
        st.markdown("<br>", unsafe_allow_html=True)
        col_left, col_right = st.columns([1.1, 0.9])
        with col_left:
            st.markdown("<div class='section-hd'>Recent Tasks</div>", unsafe_allow_html=True)
            for task in tasks_all[:5]:
                done_cls = "task-done" if task.get("completed") else ""
                priority = task.get("priority", "Medium")
                status = "Completed" if task.get("completed") else "Pending"
                tag_cls = "status-tag" if task.get("completed") else "status-tag pending"
                st.markdown(
                    f"<div class='task-item {done_cls} priority-{priority.lower()}'>"
                    f"<span class='item-title' style='flex:1;'>{esc(task['title'][:50])}</span>"
                    f"<span class='{tag_cls}'>{status}</span></div>",
                    unsafe_allow_html=True,
                )
        with col_right:
            st.markdown("<div class='section-hd'>Weekly Study Progress</div>", unsafe_allow_html=True)
            st.progress(min(progress_pct / 100, 1.0))
            st.caption(f"{progress_pct}% of tasks completed")


# ---------------------------------------------------------------------------
# My Tasks
# ---------------------------------------------------------------------------
elif page == "My Tasks":
    _page_head("My Tasks", "Manage your assignments and to-do items.")
    uid = _uid()

    with st.expander("Add New Task", expanded=False):
        with st.form("add_task_form", clear_on_submit=True):
            task_title = st.text_input("Task title", placeholder="For example: Read Chapter 5")
            tc1, tc2 = st.columns(2)
            with tc1:
                task_priority = st.selectbox("Priority", ["High", "Medium", "Low"])
            with tc2:
                task_due = st.date_input("Due date (optional)", value=None)
            add_submitted = st.form_submit_button("Add Task", type="primary")
        if add_submitted:
            if not task_title.strip():
                st.warning("Please enter a task title.")
            elif uid:
                add_task(uid, task_title.strip(), task_priority, str(task_due) if task_due else "")
                st.success("Task added.")
                st.rerun()

    tasks = get_tasks(uid) if uid else []
    pending = [t for t in tasks if not t.get("completed")]
    completed = [t for t in tasks if t.get("completed")]

    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Total Tasks", len(tasks))
    s2.metric("Completed", len(completed))
    s3.metric("Pending", len(pending))
    s4.metric(
        "Completion",
        f"{round(len(completed) / len(tasks) * 100) if tasks else 0}%",
    )

    st.markdown("---")
    tab_pending, tab_done = st.tabs([f"Pending ({len(pending)})", f"Completed ({len(completed)})"])
    with tab_pending:
        _render_tasks(pending, uid, show_complete_btn=True, key_prefix="pending")
    with tab_done:
        _render_tasks(completed, uid, show_complete_btn=False, key_prefix="completed")

# ---------------------------------------------------------------------------
# Study Plan
# ---------------------------------------------------------------------------
elif page == "Study Plan":
    _page_head("Study Plan", "Plan your study sessions and track progress by subject.")
    uid = _uid()

    with st.expander("Add Study Session", expanded=False):
        with st.form("add_session_form", clear_on_submit=True):
            sc1, sc2 = st.columns(2)
            with sc1:
                sp_subject = st.text_input("Subject", placeholder="For example: Mathematics")
                sp_task = st.text_input("Study task", placeholder="For example: Practice integration")
            with sc2:
                sp_duration = st.number_input(
                    "Duration (minutes)", min_value=5, max_value=480, value=60
                )
                sp_date = st.date_input("Date", value=datetime.date.today())
            sp_submitted = st.form_submit_button("Add Session", type="primary")
        if sp_submitted:
            if not sp_subject.strip() or not sp_task.strip():
                st.warning("Please fill in subject and task.")
            elif uid:
                add_study_session(uid, sp_subject.strip(), sp_task.strip(), int(sp_duration), str(sp_date))
                st.success("Study session added.")
                st.rerun()

    plan = get_study_plan(uid) if uid else []
    today_str = str(datetime.date.today())
    today_sessions = [s for s in plan if s.get("date") == today_str]
    upcoming_sessions = [s for s in plan if s.get("date", "") > today_str]

    m1, m2, m3 = st.columns(3)
    m1.metric("Today's Sessions", len(today_sessions))
    m2.metric("Upcoming Sessions", len(upcoming_sessions))
    total_planned = sum(s.get("duration_min", 0) for s in plan)
    m3.metric("Total Planned Time", f"{total_planned // 60}h {total_planned % 60}m")

    st.markdown("---")
    tab_today, tab_upcoming, tab_all = st.tabs(["Today", "Upcoming", "All Sessions"])
    with tab_today:
        _render_plan(today_sessions, uid, key_prefix="today")
    with tab_upcoming:
        _render_plan(upcoming_sessions, uid, key_prefix="upcoming")
    with tab_all:
        _render_plan(plan, uid, key_prefix="all")


# ---------------------------------------------------------------------------
# AI Flashcards
# ---------------------------------------------------------------------------
elif page == "AI Flashcards":
    _page_head("AI Flashcards", "Generate and flip through smart flashcards on any topic.")

    source_type = st.radio("Generate from", ["Topic", "My Notes"], horizontal=True)
    from_notes = source_type == "My Notes"
    if from_notes:
        source = st.text_area("Paste your notes", height=200, placeholder="Paste notes here...")
    else:
        source = st.text_input(
            "Topic", placeholder="For example: Python data structures, The Solar System..."
        )
    num_cards = st.slider("Number of flashcards", min_value=3, max_value=20, value=8)

    gen_col, reset_col = st.columns([2, 1])
    with gen_col:
        gen_btn = st.button(
            "Generate Flashcards",
            type="primary",
            key="fc_gen_btn",
        )
    with reset_col:
        if st.button("Reset", key="fc_reset"):
            st.session_state.flashcards = []
            st.session_state.fc_index = 0
            st.session_state.fc_revealed = False
            st.session_state.fc_error = None
            st.rerun()

    if gen_btn:
        if not source.strip():
            st.warning("Please enter a topic or notes first.")
        else:
            st.session_state.fc_error = None
            with st.spinner("Generating flashcards..."):
                try:
                    cards = generate_flashcards(source.strip(), num_cards, from_notes)
                    st.session_state.flashcards = cards
                    st.session_state.fc_index = 0
                    st.session_state.fc_revealed = False
                    _save_hist("flashcards", source.strip(), cards)
                except Exception as exc:
                    st.session_state.fc_error = friendly_error(exc)

    if st.session_state.fc_error:
        st.error(st.session_state.fc_error)
        if st.button("Try Again", key="fc_retry"):
            st.session_state.fc_error = None
            st.rerun()

    cards = st.session_state.flashcards
    if cards:
        idx = min(st.session_state.fc_index, len(cards) - 1)
        card = cards[idx]
        total = len(cards)
        st.markdown("---")
        st.markdown(
            f"<div class='fc-counter'>Card {idx + 1} of {total}</div>",
            unsafe_allow_html=True,
        )
        st.progress((idx + 1) / total)
        st.markdown(f"<div class='fc-term'>{esc(card.term)}</div>", unsafe_allow_html=True)
        if st.session_state.fc_revealed:
            st.markdown(
                f"<div class='fc-def'><strong>Definition:</strong><br>{rich_text(card.definition)}</div>",
                unsafe_allow_html=True,
            )
            reveal_label = "Hide Definition"
        else:
            reveal_label = "Reveal Definition"

        b1, b2, b3 = st.columns(3)
        with b1:
            if st.button("Previous", disabled=idx == 0, key="fc_prev", use_container_width=True):
                st.session_state.fc_index -= 1
                st.session_state.fc_revealed = False
                st.rerun()
        with b2:
            if st.button(reveal_label, type="primary", key="fc_reveal", use_container_width=True):
                st.session_state.fc_revealed = not st.session_state.fc_revealed
                st.rerun()
        with b3:
            if st.button("Next", disabled=idx == total - 1, key="fc_next", use_container_width=True):
                st.session_state.fc_index += 1
                st.session_state.fc_revealed = False
                st.rerun()

        if idx == total - 1 and st.session_state.fc_revealed:
            st.success("You have reviewed all flashcards.")

# ---------------------------------------------------------------------------
# AI Quiz
# ---------------------------------------------------------------------------
elif page == "AI Quiz":
    _page_head("AI Quiz", "Generate and take an interactive quiz on any topic.")

    qcol1, qcol2, qcol3 = st.columns([3, 1, 1])
    with qcol1:
        quiz_topic = st.text_input(
            "Topic", placeholder="For example: World War II, Python functions..."
        )
    with qcol2:
        num_q = st.number_input("Questions", min_value=1, max_value=15, value=5)
    with qcol3:
        q_type = st.selectbox(
            "Type",
            ["mcq", "short"],
            format_func=lambda x: "Multiple Choice" if x == "mcq" else "Short Answer",
        )

    gc, rc = st.columns([2, 1])
    with gc:
        gen_btn = st.button(
            "Generate Quiz",
            type="primary",
            key="quiz_gen_btn",
        )
    with rc:
        if st.button("Reset Quiz", key="quiz_reset"):
            st.session_state.quiz_questions = []
            st.session_state.quiz_submitted = False
            st.session_state.quiz_answers = {}
            st.session_state.quiz_error = None
            st.session_state.quiz_topic_used = ""
            st.session_state.quiz_score_saved = False
            st.rerun()

    if gen_btn:
        if not quiz_topic.strip():
            st.warning("Please enter a topic first.")
        else:
            st.session_state.quiz_error = None
            with st.spinner("Generating quiz questions..."):
                try:
                    questions = generate_quiz(quiz_topic.strip(), int(num_q), q_type)
                    st.session_state.quiz_questions = questions
                    st.session_state.quiz_submitted = False
                    st.session_state.quiz_answers = {}
                    st.session_state.quiz_topic_used = quiz_topic.strip()
                    st.session_state.quiz_type_used = q_type
                    st.session_state.quiz_score_saved = False
                    _save_hist("quiz", quiz_topic.strip(), questions)
                except Exception as exc:
                    st.session_state.quiz_error = friendly_error(exc)

    if st.session_state.quiz_error:
        st.error(st.session_state.quiz_error)
        if st.button("Try Again", key="quiz_retry"):
            st.session_state.quiz_error = None
            st.rerun()

    questions = st.session_state.quiz_questions
    if questions:
        st.markdown("---")
        with st.form("quiz_form"):
            for question in questions:
                st.markdown(f"**Q{question.number}.** {question.question}")
                if question.is_mcq and question.options:
                    choice = st.radio(
                        f"q{question.number}",
                        options=[o.label for o in question.options],
                        format_func=lambda lbl, q=question: next(
                            f"{o.label}) {o.text}" for o in q.options if o.label == lbl
                        ),
                        label_visibility="collapsed",
                        index=None,
                        key=f"quiz_radio_{question.number}",
                    )
                    st.session_state.quiz_answers[question.number] = choice
                else:
                    answer = st.text_input(
                        f"Your answer to Q{question.number}",
                        label_visibility="collapsed",
                        placeholder="Type your answer...",
                        key=f"quiz_short_{question.number}",
                    )
                    st.session_state.quiz_answers[question.number] = answer
                st.markdown("")
            if st.form_submit_button("Submit Quiz", type="primary"):
                st.session_state.quiz_submitted = True

        if st.session_state.quiz_submitted:
            st.markdown("<div class='section-hd'>Results</div>", unsafe_allow_html=True)
            score = 0
            has_short = False
            for question in questions:
                user_ans = st.session_state.quiz_answers.get(question.number, "")
                if question.is_mcq:
                    correct = question.correct_answer.upper()
                    is_right = str(user_ans).upper() == correct
                    if is_right:
                        score += 1
                    verdict = "Correct" if is_right else "Incorrect"
                    cls = "quiz-correct" if is_right else "quiz-wrong"
                    correct_text = next(
                        (f"{o.label}) {o.text}" for o in question.options if o.label == correct),
                        correct,
                    )
                    st.markdown(
                        f"<div class='{cls}'><strong>{verdict} - Q{question.number}:</strong> "
                        f"{esc(question.question)}<br>Your answer: <strong>{esc(user_ans or 'Not answered')}</strong>"
                        f" | Correct: <strong>{esc(correct_text)}</strong></div>",
                        unsafe_allow_html=True,
                    )
                    if question.explanation:
                        st.markdown(
                            f"<div class='quiz-explanation'>{rich_text(question.explanation)}</div>",
                            unsafe_allow_html=True,
                        )
                else:
                    has_short = True
                    st.markdown(f"**Q{question.number}.** {question.question}")
                    st.info(f"Model answer: {question.correct_answer}")
                    if st.checkbox(f"I got Q{question.number} right", key=f"self_{question.number}"):
                        score += 1
                st.markdown("")

            total_q = len(questions)
            pct = int(score / total_q * 100) if total_q else 0
            colour = "#0E6B5C" if pct >= 70 else "#B8860B" if pct >= 50 else "#C0392B"
            st.markdown(
                f"<div style='text-align:center; margin-top:20px;'>"
                f"<span class='score-badge' style='background:{colour}1A; "
                f"border:2px solid {colour}; color:{colour};'>"
                f"Score: {score} / {total_q} ({pct}%)</span></div>",
                unsafe_allow_html=True,
            )

            uid = _uid()
            if uid and not st.session_state.quiz_score_saved:
                if has_short:
                    if st.button("Save My Score", type="primary", key="save_score_btn"):
                        save_quiz_score(
                            uid,
                            st.session_state.quiz_topic_used,
                            score,
                            total_q,
                            st.session_state.quiz_type_used,
                        )
                        st.session_state.quiz_score_saved = True
                        st.success("Score saved to Analytics.")
                else:
                    save_quiz_score(
                        uid,
                        st.session_state.quiz_topic_used,
                        score,
                        total_q,
                        st.session_state.quiz_type_used,
                    )
                    st.session_state.quiz_score_saved = True


# ---------------------------------------------------------------------------
# Notes
# ---------------------------------------------------------------------------
elif page == "Notes":
    _page_head("Notes", "Create, search and manage your study notes.")
    uid = _uid()

    search_q = st.text_input(
        "Search notes", placeholder="Search by title or content...", key="note_search"
    )
    edit_id = st.session_state.note_edit_id
    edit_label = "Edit Note" if edit_id else "Add New Note"

    with st.expander(edit_label, expanded=edit_id is not None):
        pre_title = pre_content = ""
        if edit_id and uid:
            for note in get_notes(uid):
                if note["id"] == edit_id:
                    pre_title = note.get("title", "")
                    pre_content = note.get("content", "")
                    break
        with st.form("note_form", clear_on_submit=True):
            n_title = st.text_input("Title", value=pre_title, placeholder="Note title")
            n_content = st.text_area(
                "Content", value=pre_content, height=180, placeholder="Write your notes here..."
            )
            nc1, nc2 = st.columns(2)
            with nc1:
                save_btn = st.form_submit_button("Save Note", type="primary")
            with nc2:
                cancel_btn = st.form_submit_button("Cancel")

        if cancel_btn:
            st.session_state.note_edit_id = None
            st.rerun()
        if save_btn:
            if not n_title.strip() or not n_content.strip():
                st.warning("Please fill in both title and content.")
            elif uid:
                if edit_id:
                    update_note(uid, edit_id, n_title.strip(), n_content.strip())
                    st.session_state.note_edit_id = None
                    st.success("Note updated.")
                else:
                    add_note(uid, n_title.strip(), n_content.strip())
                    st.success("Note saved.")
                st.rerun()

    all_notes = get_notes(uid) if uid else []
    if search_q:
        query = search_q.lower()
        all_notes = [
            n
            for n in all_notes
            if query in n.get("title", "").lower() or query in n.get("content", "").lower()
        ]

    if not all_notes:
        st.info(
            "No notes yet. Add your first note above."
            if not search_q
            else "No notes match your search."
        )
    else:
        st.markdown(
            f"<div class='section-hd'>{len(all_notes)} Note(s)</div>", unsafe_allow_html=True
        )
        for note in all_notes:
            col_note, col_btn = st.columns([5, 1])
            with col_note:
                ts = note.get("updated_at")
                ts_str = ts.strftime("%b %d, %Y") if hasattr(ts, "strftime") else ""
                content = note.get("content", "")
                preview = content[:200] + ("..." if len(content) > 200 else "")
                st.markdown(
                    f"<div class='note-card'><h4>{esc(note.get('title', 'Untitled'))}"
                    f"<span class='note-date'>{esc(ts_str)}</span></h4>"
                    f"<p>{rich_text(preview)}</p></div>",
                    unsafe_allow_html=True,
                )
            with col_btn:
                if uid:
                    if st.button("Edit", key=f"edit_note_{note['id']}", use_container_width=True):
                        st.session_state.note_edit_id = note["id"]
                        st.rerun()
                    if st.button("Delete", key=f"del_note_{note['id']}", use_container_width=True):
                        delete_note(uid, note["id"])
                        st.rerun()

# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------
elif page == "Analytics":
    _page_head("Analytics", "Track your study performance and progress over time.")
    uid = _uid()

    if not uid:
        st.info("Login to view your analytics.")
    else:
        data = get_analytics(uid)
        scores = data["recent_scores"]

        a1, a2, a3, a4 = st.columns(4)
        a1.metric("Completed Tasks", data["completed_tasks"])
        a2.metric("Pending Tasks", data["pending_tasks"])
        a3.metric(
            "Total Study Time",
            f"{data['total_study_min'] // 60}h {data['total_study_min'] % 60}m",
        )
        a4.metric("Average Quiz Score", f"{data['avg_quiz_pct']}%")

        st.markdown("---")
        col_l, col_r = st.columns(2)
        with col_l:
            st.markdown("<div class='section-hd'>Task Completion</div>", unsafe_allow_html=True)
            total_t = data["total_tasks"]
            if total_t:
                done_pct = round(data["completed_tasks"] / total_t * 100)
                st.progress(done_pct / 100)
                st.caption(f"{done_pct}% of {total_t} tasks completed")
            else:
                st.info("No tasks yet.")
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("<div class='section-hd'>Study Streak</div>", unsafe_allow_html=True)
            st.metric("Current Streak", f"{data.get('streak_days', 0)} days")

        with col_r:
            st.markdown("<div class='section-hd'>Recent Quiz Scores</div>", unsafe_allow_html=True)
            if scores:
                for entry in scores[:8]:
                    pct = entry.get("pct", 0)
                    colour = "#0E6B5C" if pct >= 70 else "#B8860B" if pct >= 50 else "#C0392B"
                    ts = entry.get("timestamp")
                    ts_str = ts.strftime("%b %d") if hasattr(ts, "strftime") else ""
                    st.markdown(
                        f"<div style='display:flex; align-items:center; gap:10px; margin-bottom:8px;'>"
                        f"<div style='flex:1; font-size:0.88rem;'>{esc(entry.get('topic', '')[:35])}</div>"
                        f"<div style='font-size:0.8rem; color:#68756F;'>{esc(ts_str)}</div>"
                        f"<div style='font-weight:700; color:{colour};'>{pct}%</div></div>",
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No quiz scores yet. Take a quiz to see results here.")

        if len(scores) >= 2:
            st.markdown("---")
            st.markdown("<div class='section-hd'>Quiz Score Trend</div>", unsafe_allow_html=True)
            import pandas as pd

            recent = list(reversed(scores[:10]))
            frame = pd.DataFrame(
                {
                    "Quiz": [f"#{i + 1} {s.get('topic', '')[:20]}" for i, s in enumerate(recent)],
                    "Score (%)": [s.get("pct", 0) for s in recent],
                }
            ).set_index("Quiz")
            st.bar_chart(frame)

# ---------------------------------------------------------------------------
# AI Study Coach
# ---------------------------------------------------------------------------
elif page == "AI Study Coach":
    _page_head(
        "AI Study Coach",
        "Get a personalised study plan and exam strategy from your AI coach.",
    )
    st.markdown(
        "<div class='content-card'><p style='margin:0;'>Describe your study situation: "
        "upcoming exams, subjects, time available, or any specific challenge. "
        "Your AI coach will create a personalised plan.</p></div>",
        unsafe_allow_html=True,
    )
    coach_input = st.text_area(
        "Describe your situation",
        height=160,
        placeholder=(
            "For example: I have a Mathematics and Physics exam in 7 days. "
            "I am weak in integration and optics. I can study 4 hours a day.\n\n"
            "Give me a detailed study plan with daily schedule and revision tips."
        ),
        key="coach_input",
    )

    if st.button(
        "Get My Study Plan",
        type="primary",
        key="coach_btn",
    ):
        if not coach_input.strip():
            st.warning("Please describe your study situation first.")
        else:
            st.session_state.coach_error = None
            with st.spinner("Your AI coach is preparing your personalised plan..."):
                try:
                    prompt = f"""You are an expert AI Study Coach for students.

A student has described their situation:
---
{coach_input.strip()}
---

Provide a detailed, structured response with clear sections:

1. Study Plan Overview - brief summary
2. Daily Schedule - day-by-day breakdown with specific time slots
3. Priority Topics - what to focus on most (with reasons)
4. Study Techniques - specific methods for each subject/topic
5. Revision Strategy - how to revise effectively
6. Break Schedule - recommended breaks and rest
7. Exam Day Tips - final preparation advice

Use bullet points and short paragraphs. Be specific, practical and encouraging.
Do not use markdown code blocks. Use plain text with clear headings."""
                    result = ask(prompt)
                    st.session_state.coach_result = result
                    _save_hist("coach", coach_input.strip()[:200], result)
                except Exception as exc:
                    st.session_state.coach_error = friendly_error(exc)

    if st.session_state.coach_error:
        st.error(st.session_state.coach_error)
        if st.button("Try Again", key="coach_retry"):
            st.session_state.coach_error = None
            st.rerun()

    if st.session_state.coach_result:
        st.markdown(
            "<div class='section-hd'>Your Personalised Study Plan</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div class='result-card'>{rich_text(st.session_state.coach_result)}</div>",
            unsafe_allow_html=True,
        )

# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------
elif page == "History":
    _page_head("AI History", "Your recent AI-powered study sessions, with date and time.")
    uid = _uid()

    if not uid:
        st.info("Login to view your history.")
    else:
        try:
            entries = load_history(uid, limit=30)
        except Exception as exc:
            st.error(f"Could not load history: {exc}")
            entries = []

        if not entries:
            st.info("No history yet. Use any AI feature to get started.")
        else:
            for entry in entries:
                entry_type = entry.get("type", "")
                entry_input = entry.get("input", "")[:60]
                ts = entry.get("timestamp")
                ts_str = ts.strftime("%b %d, %Y at %H:%M") if hasattr(ts, "strftime") else ""
                result_str = entry.get("result", "")
                with st.expander(f"{entry_type.capitalize()} - {entry_input} | {ts_str}"):
                    st.markdown(
                        f"<div class='result-card'>{rich_text(result_str[:1500])}</div>",
                        unsafe_allow_html=True,
                    )

# ---------------------------------------------------------------------------
# About
# ---------------------------------------------------------------------------
elif page == "About":
    _page_head("About AI Study Buddy", "Learn more about this application.")
    st.markdown(
        "<div class='content-card'><h4 style='margin-top:0;'>What is AI Study Buddy?</h4>"
        "<p>AI Study Buddy is a personal AI-powered learning assistant built for students. "
        "It uses NVIDIA NIM to help you understand any topic, condense your notes, "
        "test your knowledge, and revise using flashcards, all from a single, "
        "easy-to-use interface.</p></div>",
        unsafe_allow_html=True,
    )
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(
            "<div class='content-card'><h4 style='margin-top:0;'>Features</h4>"
            "<ul style='margin:0; padding-left:18px; line-height:2;'>"
            "<li><strong>Dashboard</strong> - productivity overview</li>"
            "<li><strong>My Tasks</strong> - task management</li>"
            "<li><strong>Study Plan</strong> - schedule and tracking</li>"
            "<li><strong>AI Flashcards</strong> - flip-card study</li>"
            "<li><strong>AI Quiz</strong> - MCQ and short-answer</li>"
            "<li><strong>Notes</strong> - persistent note-taking</li>"
            "<li><strong>Analytics</strong> - progress tracking</li>"
            "<li><strong>AI Study Coach</strong> - personalised plans</li>"
            "<li><strong>History</strong> - past AI sessions with timing</li>"
            "</ul></div>",
            unsafe_allow_html=True,
        )
    with col_b:
        st.markdown(
            "<div class='content-card'><h4 style='margin-top:0;'>Technology Stack</h4>"
            "<p style='line-height:2.4;'>"
            "<span class='tag'>Python</span><span class='tag'>Streamlit</span>"
            "<span class='tag'>NVIDIA NIM</span><span class='tag'>Firebase Auth</span>"
            "<span class='tag'>Firestore</span><span class='tag'>pyrebase4</span>"
            "<span class='tag'>firebase-admin</span></p>"
            "<p>Authentication and database run on Firebase when its secrets are "
            "configured. Until then, the app uses a local database so Login, Sign Up "
            "and every personal feature still work.</p></div>",
            unsafe_allow_html=True,
        )
    st.markdown(
        "<div style='text-align:center; color:#68756F; font-size:0.85rem; margin-top:24px; "
        "padding-top:16px; border-top:1px solid #E7DCCB;'>"
        "Built with <strong>Streamlit</strong> and <strong>NVIDIA NIM AI</strong></div>",
        unsafe_allow_html=True,
    )
