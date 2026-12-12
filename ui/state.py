"""Session-state helpers and navigation."""
from __future__ import annotations

import streamlit as st

from core.activity import ActivityLog
from core.conversation_manager import ConversationManager

PAGES = ["🏠  Home", "📚  Document Library", "🎓  AI Tutor", "📝  Quiz Generator",
         "🧭  Knowledge Explorer", "ℹ️  About"]
HOME, LIBRARY, TUTOR, QUIZ, EXPLORER, ABOUT = PAGES


def init_state(settings) -> None:
    ss = st.session_state
    ss.setdefault("nav", HOME)
    ss.setdefault("conversation", ConversationManager(settings.history_max_turns, settings.history_max_chars))
    ss.setdefault("activity", ActivityLog())
    ss.setdefault("quiz_state", None)   # dict, see quiz_interface
    ss.setdefault("knowledge_map", None)
    ss.setdefault("ingest_results", [])
    ss.setdefault("uploader_nonce", 0)


def goto(page: str) -> None:
    """Button callback: switch page (runs before the next script run)."""
    st.session_state["nav"] = page


def log_activity(kind: str, text: str) -> None:
    st.session_state["activity"].add(kind, text)
