import os

import streamlit as st

from core.card import Card
from core.deck import Deck
from games.registry import GAMES
from storage.stats import StatsStore
from ui.components import game_header, stats_box


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
store = StatsStore(os.path.join(BASE_DIR, "data", "stats.db"))

WAR_MODES = [
    "Classique : toutes les cartes",
    "Plus de cartes après un nombre de plis",
    "Score à atteindre",
    "Premier à gagner X plis",
]
OBJECTIVE_TIERS = [5, 10, 15, 20, 30]
PARAMETERIZED_WAR_MODES = {
    "Plus de cartes après un nombre de plis",
    "Score à atteindre",
    "Premier à gagner X plis",
}


def reset_game_state() -> None:
    st.session_state.game_state = None
    st.session_state.aborted = False
    st.session_state.counted = False
    st.session_state.show_rules = False
    st.session_state.party_id = None


def sanitize_for_json(value):
    if isinstance(value, Card):
        return {"rank": value.rank.value, "suit": value.suit.value}
    if isinstance(value, Deck):
        return [sanitize_for_json(card) for card in value.cards]
    if isinstance(value, dict):
        return {key: sanitize_for_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize_for_json(item) for item in value]
    return value


def start_game(game) -> None:
    settings = {}
    if game.name == "Bataille":
        settings = {
            "mode": st.session_state.war_mode,
            "limit": st.session_state.war_limit,
        }
        st.session_state.game_state = game.start(settings)
    else:
        st.session_state.game_state = game.start()

    st.session_state.party_id = store.start_party(
        player=st.session_state.player_name,
        game=game.name,
        settings=settings,
    )
    st.session_state.aborted = False
    st.session_state.counted = False
    st.toast("Nouvelle partie démarrée", icon="🎲")


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown("## Joueur")
        st.session_state.player_name = st.text_input(
            "Nom",
            st.session_state.player_name,
            max_chars=32,
        )

        st.divider()
        st.markdown("## Choisir un jeu")
        if not GAMES:
            st.error("Aucun jeu trouvé dans le dossier `games/`.")
            st.stop()

        options = sorted(GAMES)
        current_index = (
            options.index(st.session_state.selected_game)
            if st.session_state.selected_game in options
            else 0
        )
        selected = st.selectbox("Jeu", options, index=current_index)
        if selected != st.session_state.selected_game:
            st.session_state.selected_game = selected
            reset_game_state()
            st.rerun()

        if st.session_state.selected_game == "Bataille":
            st.divider()
            st.markdown("## Mode de victoire")
            previous_mode = st.session_state.war_mode
            st.session_state.war_mode = st.selectbox(
                "Choisir le mode",
                WAR_MODES,
                index=WAR_MODES.index(st.session_state.war_mode),
            )
            if st.session_state.war_mode != previous_mode:
                if st.session_state.game_state is not None:
                    st.warning("Le nouveau mode sera appliqué à la prochaine partie.")
                else:
                    st.session_state.war_limit = 20
            if st.session_state.war_mode in {
                "Plus de cartes après un nombre de plis",
                "Score à atteindre",
                "Premier à gagner X plis",
            }:
                if st.session_state.war_limit not in OBJECTIVE_TIERS:
                    st.session_state.war_limit = OBJECTIVE_TIERS[0]
                st.session_state.war_limit = st.selectbox(
                    "Objectif",
                    OBJECTIVE_TIERS,
                    index=OBJECTIVE_TIERS.index(int(st.session_state.war_limit)),
                )
            elif st.session_state.war_mode != "Classique : toutes les cartes":
                st.session_state.war_limit = st.number_input(
                    "Objectif",
                    min_value=1,
                    value=int(st.session_state.war_limit),
                    step=1,
                )

        st.divider()
        st.markdown("## Stats globales")
        all_stats = store.get_all_stats_for_player(st.session_state.player_name)
        if all_stats:
            for row in all_stats:
                stats_box(
                    row["game"],
                    row["wins"],
                    row["losses"],
                    row.get("pushes", 0),
                )
        else:
            st.caption("Aucune partie enregistrée pour ce joueur.")


def abandon_game(game) -> None:
    if st.session_state.game_state is not None and not st.session_state.counted:
        store.log_game(
            game=game.name,
            player=st.session_state.player_name,
            result=None,
            started_at=None,
            ended_at=None,
            aborted=True,
        )
        if st.session_state.party_id is not None:
            store.finish_party(
                party_id=st.session_state.party_id,
                result=None,
                aborted=True,
                final_state=sanitize_for_json(st.session_state.game_state),
            )
            store.log_events(
                st.session_state.party_id,
                st.session_state.game_state.get("analytics", {}).get("events", []),
            )

    st.session_state.game_state = None
    st.session_state.aborted = True
    st.session_state.party_id = None
    st.session_state.counted = False
    st.success("Partie abandonnée (non comptée).")


def record_outcome(game, state: dict, outcome: str) -> None:
    if st.session_state.counted or st.session_state.aborted:
        return
    store.update_stats(
        player=st.session_state.player_name,
        game=game.name,
        outcome=outcome,
    )
    store.log_game(
        game=game.name,
        player=st.session_state.player_name,
        result=outcome,
        started_at=None,
        ended_at=None,
        aborted=False,
    )
    if st.session_state.party_id is not None:
        store.finish_party(
            party_id=st.session_state.party_id,
            result=outcome,
            aborted=False,
            final_state=sanitize_for_json(state),
        )
        store.log_events(
            st.session_state.party_id,
            state.get("analytics", {}).get("events", []),
        )
    st.session_state.counted = True


render_sidebar()
if not st.session_state.selected_game:
    st.stop()

game = GAMES[st.session_state.selected_game]

header_col, rules_col = st.columns([3, 1])
with header_col:
    game_header(game.name)
with rules_col:
    if st.button("Règles", key="show_rules_btn", type="secondary", width="stretch"):
        st.session_state.show_rules = True
        st.rerun()

if st.session_state.show_rules:
    with st.expander(f"Règles — {game.name}", expanded=True):
        st.markdown(game.rules_md())
        if st.button("Fermer les règles", key="close_rules_btn"):
            st.session_state.show_rules = False
            st.rerun()

new_game_col, abandon_col, _ = st.columns([1, 1, 6])
with new_game_col:
    if st.button("Nouvelle partie", type="primary", width="stretch"):
        start_game(game)
with abandon_col:
    if st.button("Abandonner", width="stretch"):
        abandon_game(game)

st.divider()

if st.session_state.game_state is None:
    st.info("Clique sur **Nouvelle partie** pour commencer.")
else:
    new_state, outcome = game.render(st.session_state.game_state)
    if outcome is not None:
        record_outcome(game, st.session_state.game_state, outcome)
        if outcome == "win":
            st.success("Victoire.")
        elif outcome == "loss":
            st.error("Défaite.")
        else:
            st.warning("Égalité.")
        if st.button("Rejouer"):
            start_game(game)
            st.rerun()
    else:
        st.session_state.game_state = new_state
