```python
import os
import sys
from datetime import datetime

import streamlit as st

# ---------- Compatibilité Streamlit ----------
if not hasattr(st, "rerun") and hasattr(st, "experimental_rerun"):
    st.rerun = st.experimental_rerun

# ---------- Chemins ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# ---------- Imports ----------
from games.registry import load_games, GAMES
from storage.stats import StatsStore
from ui.components import inject_theme, game_header, stats_box

# ---------- Configuration ----------
st.set_page_config(
    page_title="Jeux de cartes",
    page_icon="🃏",
    layout="wide"
)

inject_theme()

# ---------- Statistiques ----------
os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)

STORE = StatsStore(
    os.path.join(BASE_DIR, "data", "stats.db")
)

# ---------- Jeux ----------
load_games()

# ---------- Session State ----------
ss = st.session_state

ss.setdefault("player_name", "Anonyme")
ss.setdefault(
    "selected_game",
    sorted(GAMES.keys())[0] if GAMES else None
)
ss.setdefault("game_state", None)
ss.setdefault("started_at", None)
ss.setdefault("aborted", False)
ss.setdefault("counted", False)
ss.setdefault("show_rules", False)

ss.setdefault(
    "war_mode",
    "Classique : toutes les cartes"
)
ss.setdefault("war_limit", 20)

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## 👤 Joueur")

    ss.player_name = st.text_input(
        "Nom",
        ss.player_name,
        max_chars=32
    )

    st.divider()

    st.markdown("## 🎮 Choisir un jeu")

    if not GAMES:
        st.error("Aucun jeu trouvé dans le dossier `games/`.")
        st.stop()

    options = sorted(GAMES.keys())

    current_index = (
        options.index(ss.selected_game)
        if ss.selected_game in options
        else 0
    )

    selected = st.selectbox(
        "Jeu",
        options,
        index=current_index
    )

    if selected != ss.selected_game:
        ss.selected_game = selected
        ss.game_state = None
        ss.started_at = None
        ss.aborted = False
        ss.counted = False
        ss.show_rules = False
        st.rerun()

    # ---------- Modes de victoire pour Bataille ----------
    if ss.selected_game == "Bataille":
        st.divider()
        st.markdown("## 🏆 Mode de victoire")

        modes = [
            "Classique : toutes les cartes",
            "Plus de cartes après un nombre de plis",
            "Score à atteindre",
            "Premier à gagner X plis",
        ]

        previous_mode = ss.war_mode

        ss.war_mode = st.selectbox(
            "Choisir le mode",
            modes,
            index=modes.index(ss.war_mode)
        )

        if ss.war_mode != previous_mode:
            if ss.game_state is not None:
                st.warning(
                    "Le nouveau mode sera appliqué à la prochaine partie."
                )
            else:
                ss.war_limit = 20

        if ss.war_mode != "Classique : toutes les cartes":
            ss.war_limit = st.number_input(
                "Objectif",
                min_value=1,
                value=int(ss.war_limit),
                step=1
            )

    st.divider()

    st.markdown("## 📈 Stats globales")

    all_stats = STORE.get_all_stats_for_player(
        ss.player_name
    )

    if all_stats:
        for row in all_stats:
            stats_box(
                row["game"],
                row["wins"],
                row["losses"],
                row.get("pushes", 0)
            )
    else:
        st.caption(
            "Aucune partie enregistrée pour ce joueur."
        )

# ---------- Corps principal ----------
if not ss.selected_game:
    st.stop()

game = GAMES[ss.selected_game]

# ---------- Header ----------
col1, col2 = st.columns([3, 1])

with col1:
    game_header(game.name)

with col2:
    if st.button(
        "📜 Règles",
        key="show_rules_btn",
        type="secondary",
        use_container_width=True
    ):
        ss.show_rules = True
        st.rerun()

# ---------- Règles ----------
if ss.get("show_rules", False):
    with st.expander(
        f"Règles — {game.name}",
        expanded=True
    ):
        st.markdown(
            game.rules_md(),
            unsafe_allow_html=True
        )

        if st.button(
            "Fermer les règles",
            key="close_rules_btn"
        ):
            ss.show_rules = False
            st.rerun()

# ---------- Actions ----------
c1, c2, _ = st.columns([1, 1, 6])

with c1:
    if st.button(
        "🆕 Nouvelle partie",
        type="primary",
        use_container_width=True
    ):
        if ss.selected_game == "Bataille":
            settings = {
                "mode": ss.war_mode,
                "limit": ss.war_limit,
            }
            ss.game_state = game.start(settings)
        else:
            ss.game_state = game.start()

        ss.started_at = datetime.utcnow().isoformat()
        ss.aborted = False
        ss.counted = False

        st.toast(
            "Nouvelle partie démarrée",
            icon="🎲"
        )

with c2:
    if st.button(
        "⏹️ Abandonner",
        use_container_width=True
    ):
        if ss.game_state is not None and not ss.counted:
            STORE.log_game(
                game=game.name,
                player=ss.player_name,
                result=None,
                started_at=ss.started_at,
                ended_at=datetime.utcnow().isoformat(),
                aborted=True,
            )

        ss.game_state = None
        ss.aborted = True
        ss.started_at = None
        ss.counted = False

        st.success(
            "Partie abandonnée (non comptée)."
        )

st.divider()

# ---------- Aire de jeu ----------
if ss.game_state is None:
    st.info(
        "Clique sur **Nouvelle partie** pour commencer."
    )
else:
    new_state, outcome = game.render(
        ss.game_state
    )

    if outcome is not None:
        if not ss.counted and not ss.aborted:
            STORE.update_stats(
                player=ss.player_name,
                game=game.name,
                outcome=outcome
            )

            STORE.log_game(
                game=game.name,
                player=ss.player_name,
                result=outcome,
                started_at=ss.started_at,
                ended_at=datetime.utcnow().isoformat(),
                aborted=False,
            )

            ss.counted = True

        if outcome == "win":
            st.success("✅ Victoire !")
        elif outcome == "loss":
            st.error("❌ Défaite.")
        else:
            st.warning("➖ Égalité.")

        if st.button("↩️ Rejouer"):
            if ss.selected_game == "Bataille":
                settings = {
                    "mode": ss.war_mode,
                    "limit": ss.war_limit,
                }
                ss.game_state = game.start(settings)
            else:
                ss.game_state = game.start()

            ss.started_at = datetime.utcnow().isoformat()
            ss.aborted = False
            ss.counted = False

            st.rerun()
    else:
        ss.game_state = new_state
```