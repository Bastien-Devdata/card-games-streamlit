import os
import sys

import streamlit as st


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from games.registry import GAMES, load_games
from ui.components import inject_theme


st.set_page_config(
    page_title="Jeux de cartes",
    page_icon="🃏",
    layout="wide",
)

inject_theme()
load_games()

defaults = {
    "player_name": "Anonyme",
    "selected_game": sorted(GAMES)[0] if GAMES else None,
    "game_state": None,
    "started_at": None,
    "aborted": False,
    "counted": False,
    "show_rules": False,
    "war_mode": "Classique : toutes les cartes",
    "war_limit": 20,
    "party_id": None,
}
for key, value in defaults.items():
    st.session_state.setdefault(key, value)

pages = [
    st.Page(
        "app_pages/games.py",
        title="Jeux",
        icon=":material/style:",
        url_path="jeux",
        help="Lancer une partie de Blackjack ou de Bataille.",
    ),
    st.Page(
        "app_pages/analysis.py",
        title="Analyses",
        icon=":material/analytics:",
        url_path="analyses",
        help="Explorer les parties enregistrées avec filtres et graphiques.",
    ),
]

page = st.navigation(pages, position="sidebar", expanded=False)
st.title(page.title, icon=page.icon)
page.run()
