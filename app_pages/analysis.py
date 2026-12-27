import json
import os
import random
import time

import pandas as pd
import streamlit as st

from analytics.generator import generate_party
from storage.stats import StatsStore


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
store = StatsStore(os.path.join(BASE_DIR, "data", "stats.db"))

players = store.get_distinct_values("player")
games = store.get_distinct_values("game")
WAR_MODES = [
    "Classique : toutes les cartes",
    "Plus de cartes après un nombre de plis",
    "Score à atteindre",
    "Premier à gagner X plis",
]
OBJECTIVE_TIERS = [5, 10, 15, 20, 30]


def canonical_part_name(party: dict, settings: dict) -> tuple[str, object]:
    if party["game"] == "Blackjack":
        return "blackjack", ""
    war_mode = settings.get("mode", "Classique : toutes les cartes")
    parameter = settings.get("limit", "")
    if war_mode == "Classique : toutes les cartes":
        return "bataille classique", ""
    if war_mode == "Plus de cartes après un nombre de plis":
        return "bataille nombre de plis", parameter
    if war_mode == "Score à atteindre":
        return "bataille score", parameter
    if war_mode == "Premier à gagner X plis":
        return "bataille nombre de victoire", parameter
    return "bataille classique", ""

st.subheader("Données automatiques")
generation_col, deletion_col = st.columns(2)
with generation_col:
    with st.container(border=True):
        st.markdown("**Générer des parties**")
        generation_game = st.selectbox("Jeu à générer", ["Blackjack", "Bataille"], key="generation_game")
        generation_war_mode = None
        if generation_game == "Bataille":
            generation_war_mode = st.selectbox(
                "Mode de Bataille",
                WAR_MODES,
                key="generation_war_mode",
            )
        generation_war_limit = 20
        if generation_game == "Bataille" and generation_war_mode in {
            "Plus de cartes après un nombre de plis",
            "Score à atteindre",
            "Premier à gagner X plis",
        }:
            generation_war_limit = st.selectbox(
                "Objectif",
                OBJECTIVE_TIERS,
                index=OBJECTIVE_TIERS.index(20),
                key="generation_war_limit",
            )
        generation_player = st.text_input("Nom du joueur", value="Simulé", key="generation_player")
        generation_count = st.number_input("Nombre de parties", min_value=1, value=100, step=100, key="generation_count")
        time_limit = st.number_input("Limite par utilisation (secondes)", min_value=1, max_value=300, value=30, step=5, key="generation_time_limit")
        if st.button("Générer les parties", type="primary"):
            if not generation_player.strip():
                st.error("Le nom du joueur est obligatoire.")
            else:
                rng = random.Random()
                settings = (
                    {"mode": generation_war_mode, "limit": generation_war_limit}
                    if generation_game == "Bataille"
                    else {}
                )
                started_clock = time.monotonic()
                generated = 0
                while generated < int(generation_count):
                    if time.monotonic() - started_clock >= float(time_limit):
                        break
                    result, final_state, events = generate_party(generation_game, rng, settings)
                    store.insert_generated_party(
                        player=generation_player.strip(),
                        game=generation_game,
                        result=result,
                        settings=settings,
                        final_state=final_state,
                        events=events,
                    )
                    generated += 1
                remaining = int(generation_count) - generated
                if remaining:
                    st.warning(f"{remaining} partie(s) restante(s) : limite d'utilisation atteinte.")
                else:
                    st.success(f"{generated} partie(s) générée(s).")
                st.rerun()

with deletion_col:
    with st.container(border=True):
        st.markdown("**Supprimer des données**")
        st.caption("Les suppressions sont permanentes.")
        deletion_game = st.selectbox(
            "Jeu à supprimer",
            ["Tous les jeux", "Blackjack", "Bataille"],
            key="deletion_game",
        )
        deletion_war_mode = None
        if deletion_game == "Bataille":
            deletion_war_mode = st.selectbox(
                "Mode de Bataille",
                ["Tous les modes", *WAR_MODES],
                key="deletion_war_mode",
            )
        deletion_game_filter = None if deletion_game == "Tous les jeux" else deletion_game
        deletion_mode_filter = (
            None
            if deletion_war_mode in {None, "Tous les modes"}
            else deletion_war_mode
        )
        delete_generated_confirm = st.toggle("Confirmer la suppression des parties simulées", key="delete_generated_confirm")
        if st.button("Supprimer les parties simulées"):
            if not delete_generated_confirm:
                st.error("Confirmez d'abord la suppression.")
            else:
                deleted = store.delete_data(
                    generated_only=True,
                    game=deletion_game_filter,
                    mode=deletion_mode_filter,
                )
                st.success(f"{deleted} partie(s) simulée(s) supprimée(s).")
                st.rerun()
        delete_all_confirm = st.toggle("Confirmer la suppression de toutes les données", key="delete_all_confirm")
        if st.button("Supprimer toutes les données"):
            if not delete_all_confirm:
                st.error("Confirmez d'abord la suppression.")
            else:
                deleted = store.delete_data(
                    generated_only=False,
                    game=deletion_game_filter,
                    mode=deletion_mode_filter,
                )
                if deleted:
                    st.success(
                        f"{deleted} partie(s) correspondant aux critères "
                        "ont été supprimées."
                    )
                else:
                    st.info("Aucune partie ne correspond aux critères.")
                st.rerun()

st.divider()

with st.sidebar:
    st.markdown("## Filtres")
    player = st.selectbox("Joueur", ["Tous les joueurs", *players], key="analysis_player")
    game = st.selectbox("Jeu", ["Tous les jeux", *games], key="analysis_game")
    result = st.selectbox("Résultat", ["Tous", "Victoire", "Défaite", "Égalité", "Abandon"], key="analysis_result")
    include_abandoned = st.toggle("Inclure les abandons", value=False, key="analysis_abandoned")

selected_player = None if player == "Tous les joueurs" else player
selected_game = None if game == "Tous les jeux" else game
result_map = {"Victoire": "win", "Défaite": "loss", "Égalité": "push", "Abandon": None}
selected_result = None if result in {"Tous", "Abandon"} else result_map[result]
parties = store.get_parties(
    player=selected_player,
    game=selected_game,
    result=selected_result,
    include_abandoned=include_abandoned or result == "Abandon",
)
if result == "Abandon":
    parties = [row for row in parties if row["aborted"] == 1]

if not parties:
    st.info("Aucune partie ne correspond aux filtres sélectionnés.")
    st.stop()

df = pd.DataFrame(parties)
df["label_result"] = df["result"].map({
    "win": "Victoire",
    "loss": "Défaite",
    "push": "Égalité",
}).fillna("Abandon")
completed = df[df["aborted"] == 0]
decisive = completed[completed["result"].isin(["win", "loss"])]
wins = int((completed["result"] == "win").sum())
win_rate = wins / len(completed) * 100 if len(completed) else 0
decisive_win_rate = wins / len(decisive) * 100 if len(decisive) else 0
abandon_rate = int(df["aborted"].sum()) / len(df) * 100 if len(df) else 0

metric_cols = st.columns(5)
metric_cols[0].metric("Parties", len(df))
metric_cols[1].metric("Taux de victoire", f"{win_rate:.1f}%")
metric_cols[2].metric("Victoire / décision", f"{decisive_win_rate:.1f}%")
metric_cols[3].metric("Égalités", int((completed["result"] == "push").sum()))
metric_cols[4].metric("Taux d'abandon", f"{abandon_rate:.1f}%")
st.caption(
    "Indicateurs clés : volume de parties, réussite globale, réussite lorsqu'une "
    "issue décisive existe, égalités et fréquence des abandons."
)

st.divider()

left, right = st.columns(2)
with left:
    st.subheader("Répartition des résultats")
    results_df = df["label_result"].value_counts().rename_axis("Résultat").reset_index(name="Parties")
    st.bar_chart(results_df, x="Résultat", y="Parties", horizontal=True, alt="Répartition des résultats")
    st.caption(
        "Répartition des issues : utile pour distinguer un faible taux de victoire "
        "d'une forte proportion d'égalités ou d'abandons."
    )
with right:
    st.subheader("Taux de victoire par jeu")
    rows = []
    for name, group in completed.groupby("game"):
        total = len(group)
        rows.append({"Jeu": name, "Taux de victoire": int((group["result"] == "win").sum()) / total * 100})
    if rows:
        st.bar_chart(pd.DataFrame(rows), x="Jeu", y="Taux de victoire", alt="Taux de victoire par jeu")
    st.caption(
        "Compare la réussite entre les jeux avec les mêmes données filtrées."
    )

st.subheader("Performance par mode")
mode_rows = []
for party in parties:
    try:
        settings = json.loads(party["settings_json"]) if party["settings_json"] else {}
    except json.JSONDecodeError:
        settings = {}
    canonical_name, parameter = canonical_part_name(party, settings)
    mode_rows.append({
        "Mode": canonical_name,
        "Paramètre": parameter,
        "Résultat": "Victoire" if party["result"] == "win" else "Défaite" if party["result"] == "loss" else "Égalité" if party["result"] == "push" else "Abandon",
    })
mode_df = pd.DataFrame(mode_rows)
mode_stats = []
for name, group in mode_df.groupby("Mode"):
    completed_group = group[group["Résultat"] != "Abandon"]
    wins_for_mode = int((completed_group["Résultat"] == "Victoire").sum())
    mode_stats.append({
        "Mode": name,
        "Parties": len(completed_group),
        "Victoires": wins_for_mode,
        "Taux de victoire": wins_for_mode / len(completed_group) * 100 if len(completed_group) else 0,
    })
if mode_stats:
    mode_stats_df = pd.DataFrame(mode_stats)
    mode_stats_df["Total"] = mode_stats_df["Parties"]
    st.bar_chart(mode_stats_df, x="Mode", y="Taux de victoire", alt="Taux de victoire selon le mode")
    st.dataframe(mode_stats_df, hide_index=True, alt="Détail des performances par mode")
    st.caption(
        "Compare les taux de victoire selon les règles utilisées. Les petits "
        "échantillons doivent être interprétés avec prudence."
    )

objective_stats = []
for (mode, parameter), group in mode_df.groupby(["Mode", "Paramètre"], dropna=False):
    if mode not in {
        "bataille nombre de plis",
        "bataille score",
        "bataille nombre de victoire",
    }:
        continue
    completed_group = group[group["Résultat"] != "Abandon"]
    if completed_group.empty:
        continue
    wins_for_objective = int((completed_group["Résultat"] == "Victoire").sum())
    objective_stats.append({
        "Mode": mode,
        "Paramètre": parameter,
        "Parties": len(completed_group),
        "Total": len(completed_group),
        "Taux de victoire": wins_for_objective / len(completed_group) * 100,
    })
if objective_stats:
    objective_df = pd.DataFrame(objective_stats)
    st.markdown("**Performance par mode, paramètre et total**")
    st.dataframe(objective_df, hide_index=True, alt="Performance par mode et palier d'objectif")
    st.caption(
        "Analyse dédiée aux paliers fixes des modes Bataille avec paramètres : "
        "elle permet de repérer si la difficulté ou la durée cible influence la réussite."
    )

st.subheader("Bataille : tours et batailles")
war_rows = []
bj_rows = []
for party in parties:
    try:
        final_state = json.loads(party["final_state_json"]) if party["final_state_json"] else {}
    except json.JSONDecodeError:
        final_state = {}
    if party["game"] == "Bataille":
        analytics = final_state.get("analytics", {})
        war_rows.append({
            "Partie": party["id"],
            "Tours": analytics.get("turns", final_state.get("tricks", 0)),
            "Batailles": analytics.get("battles", 0),
            "Résultat": party["result"] or "Abandon",
        })
    if party["game"] == "Blackjack":
        bj_analytics = final_state.get("analytics", {})
        bj_rows.append({
            "Partie": party["id"],
            "Cartes initiales joueur": ", ".join(
                final_state.get("initial_player_cards", bj_analytics.get("initial_player_cards", []))
            ),
            "Cartes visibles croupier": ", ".join(
                final_state.get(
                    "visible_dealer_initial_cards",
                    bj_analytics.get("visible_dealer_initial_cards", []),
                )
            ),
            "Cartes tirées": ", ".join(
                final_state.get("drawn_cards", bj_analytics.get("drawn_cards", []))
            ),
            "Actions joueur": ", ".join(
                final_state.get("player_actions", bj_analytics.get("player_actions", []))
            ),
            "Blackjacks": final_state.get(
                "blackjacks",
                bj_analytics.get("blackjacks", 0),
            ),
            "Dépassements": final_state.get(
                "busts",
                bj_analytics.get("busts", 0),
            ),
        })

if war_rows:
    war_df = pd.DataFrame(war_rows)
    war_left, war_right = st.columns(2)
    with war_left:
        st.markdown("**Distribution des tours**")
        turns_df = war_df["Tours"].value_counts().rename_axis("Tours").reset_index(name="Parties")
        st.bar_chart(turns_df, x="Tours", y="Parties", alt="Nombre de tours par partie")
    with war_right:
        st.markdown("**Distribution des batailles**")
        battles_df = war_df["Batailles"].value_counts().rename_axis("Batailles").reset_index(name="Parties")
        st.bar_chart(battles_df, x="Batailles", y="Parties", alt="Nombre de batailles par partie")
    st.dataframe(war_df, hide_index=True, alt="Tours et batailles enregistrés")
    st.caption(
        "Ces indicateurs mesurent la longueur des parties et la fréquence des "
        "égalités déclenchant une bataille."
    )
else:
    st.caption("Aucune donnée Bataille disponible avec les filtres actuels.")

st.subheader("Blackjack : mains, actions et exceptions")
if bj_rows:
    bj_df = pd.DataFrame(bj_rows)
    bj_left, bj_right = st.columns(2)
    with bj_left:
        action_counts = pd.Series(
            action
            for actions in bj_df["Actions joueur"].str.split(", ")
            for action in actions
            if action
        ).value_counts()
        action_df = action_counts.rename_axis("Action").reset_index(name="Occurrences")
        st.bar_chart(action_df, x="Action", y="Occurrences", alt="Actions du joueur")
    with bj_right:
        exception_df = pd.DataFrame({
            "Événement": ["Blackjack", "Dépassement"],
            "Occurrences": [
                int(bj_df["Blackjacks"].sum()),
                int(bj_df["Dépassements"].sum()),
            ],
        })
        st.bar_chart(exception_df, x="Événement", y="Occurrences", alt="Blackjacks et dépassements")
    st.dataframe(bj_df, hide_index=True, alt="Données détaillées des parties Blackjack")
    st.caption(
        "Cette vue relie les cartes initiales, les cartes visibles du croupier, "
        "les cartes tirées et les actions aux nombres de blackjack et dépassements."
    )
else:
    st.caption("Aucune donnée Blackjack disponible avec les filtres actuels.")

st.subheader("Cartes observées")
card_rows = store.get_filtered_card_frequencies(
    player=selected_player,
    game=selected_game,
    result=selected_result,
    include_abandoned=include_abandoned or result == "Abandon",
)
if card_rows:
    card_df = pd.DataFrame(card_rows)
    card_df["Carte"] = card_df["suit"].fillna("").astype(str) + card_df["rank"].fillna("").astype(str)
    card_df["Propriétaire"] = card_df["owner"].fillna("Non renseigné")

    card_left, card_right = st.columns(2)
    with card_left:
        rank_df = card_df.groupby("rank", as_index=False)["count"].sum().sort_values("count", ascending=False)
        st.bar_chart(rank_df, x="rank", y="count", alt="Occurrences par rang")
        st.caption("Fréquence des rangs observés dans les événements enregistrés.")
    with card_right:
        suit_df = card_df.groupby("suit", as_index=False)["count"].sum().sort_values("count", ascending=False)
        st.bar_chart(suit_df, x="suit", y="count", alt="Occurrences par couleur")
        st.caption("Fréquence des couleurs observées dans les événements enregistrés.")

    owner_df = card_df.groupby("Propriétaire", as_index=False)["count"].sum().sort_values("count", ascending=False)
    st.bar_chart(owner_df, x="Propriétaire", y="count", alt="Occurrences de cartes par camp")
    st.caption(
        "Répartition des cartes selon le camp propriétaire ; elle renseigne sur "
        "les mains ou événements enregistrés plutôt que sur la probabilité finale."
    )
else:
    st.caption("Aucune carte enregistrée pour cette sélection.")

st.subheader("Événements de jeu")
event_rows = store.get_events_for_parties([int(row["id"]) for row in parties])
event_counts = pd.Series([row["event_type"] for row in event_rows]).value_counts()
if not event_counts.empty:
    event_df = event_counts.rename_axis("Événement").reset_index(name="Occurrences")
    st.bar_chart(event_df, x="Événement", y="Occurrences", horizontal=True, alt="Fréquence des événements")
    st.caption(
        "Volume des types d'événements enregistrés : distributions, tirages, "
        "plis et résultats."
    )

war_winners = []
trick_winners = []
for row in event_rows:
    if row["event_type"] != "trick":
        continue
    try:
        payload = json.loads(row["event_json"]) if row["event_json"] else {}
    except json.JSONDecodeError:
        payload = {}
    if payload.get("winner"):
        trick_winners.append(payload["winner"])
if trick_winners:
    winner_df = pd.Series(trick_winners).value_counts().rename_axis("Gagnant").reset_index(name="Plis")
    st.caption("Répartition des plis gagnés à la Bataille")
    st.bar_chart(winner_df, x="Gagnant", y="Plis", alt="Gagnants des plis à la Bataille")
    st.caption(
        "Compare l'avantage dans les plis à la Bataille ; « tie » représente "
        "les égalités qui déclenchent la bataille."
    )

st.subheader("Parties détaillées")
display_df = df[["id", "player", "game", "label_result", "is_generated"]].rename(columns={
    "id": "ID",
    "player": "Joueur",
    "game": "Jeu",
    "label_result": "Résultat",
    "is_generated": "Simulée",
})
st.dataframe(display_df, hide_index=True, alt="Liste des parties correspondant aux filtres")
st.caption(
    "Détail des parties retenues après filtres, utile pour contrôler les "
    "volumes et distinguer les données réelles des parties simulées."
)
st.download_button(
    "Télécharger les données filtrées",
    display_df.to_csv(index=False).encode("utf-8-sig"),
    file_name="parties_filtrees.csv",
    mime="text/csv",
)
