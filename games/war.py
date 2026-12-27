from typing import List, Optional, Tuple

import streamlit as st

from core.card import Card, RANK_ORDER
from core.deck import Deck

from .registry import register_game


def rank_strength(card: Card) -> int:
    return RANK_ORDER.index(card.rank.value)


def card_data(card: Card, owner: str) -> dict:
    return {
        "owner": owner,
        "rank": card.rank.value,
        "suit": card.suit.value,
    }


@register_game("Bataille")
class WarGame:
    name = "Bataille"

    def rules_md(self) -> str:
        return """
**But :** gagner la partie selon le mode choisi.

**Tour :** chaque joueur retourne une carte. La carte la plus forte gagne le pli.

**Égalité :** une bataille est déclenchée. Chaque joueur pose des cartes supplémentaires.

**Modes disponibles :**

- **Classique :** gagner toutes les cartes.
- **Plus de cartes après un nombre de plis :** le joueur qui possède le plus de cartes gagne.
- **Score à atteindre :** le premier joueur à atteindre le score choisi gagne.
- **Premier à gagner X plis :** le premier joueur à gagner le nombre de plis choisi gagne.
"""

    def start(self, settings=None) -> dict:
        settings = settings or {}
        deck = Deck()
        half = len(deck) // 2
        return {
            "p_deck": deck.cards[:half],
            "b_deck": deck.cards[half:],
            "pile": [],
            "finished": False,
            "outcome": None,
            "tricks": 0,
            "player_tricks": 0,
            "bot_tricks": 0,
            "player_score": 0,
            "bot_score": 0,
            "mode": settings.get("mode", "Classique : toutes les cartes"),
            "limit": int(settings.get("limit", 20)),
            "analytics": {
                "turns": 0,
                "battles": 0,
                "events": [{
                    "event_type": "deal",
                    "cards": [
                        card_data(card, "player") for card in deck.cards[:half]
                    ] + [
                        card_data(card, "bot") for card in deck.cards[half:]
                    ],
                }]
            },
        }

    @staticmethod
    def _render_card(card: Card) -> None:
        suit = card.suit.value
        suit_class = "red" if suit in {"♥", "♦"} else "black"
        st.html(f"<div class='card {suit_class}'>{suit}{card.rank.value}</div>")

    def _render_stack(
        self,
        label: str,
        stack: List[Card],
        hide_top: bool = False,
    ) -> None:
        st.markdown(f"**{label}** — cartes : {len(stack)}")
        if not stack:
            st.caption("_Épuisé_")
        elif hide_top:
            st.html("<div class='card back'>🂠</div>")
        else:
            self._render_card(stack[-1])

    @staticmethod
    def _take(
        winner_stack: List[Card],
        pile: List[Card],
        state: dict,
        winner: str,
    ) -> None:
        winner_stack[:0] = pile[:]
        pile.clear()
        state["tricks"] += 1
        if winner == "player":
            state["player_tricks"] += 1
            state["player_score"] += 1
        else:
            state["bot_tricks"] += 1
            state["bot_score"] += 1

    @staticmethod
    def _check_special_victory(
        state: dict,
        player: List[Card],
        bot: List[Card],
    ) -> Optional[str]:
        mode = state["mode"]
        limit = state["limit"]

        if mode == "Premier à gagner X plis":
            if state["player_tricks"] >= limit:
                return "win"
            if state["bot_tricks"] >= limit:
                return "loss"

        if mode == "Score à atteindre":
            if state["player_score"] >= limit:
                return "win"
            if state["bot_score"] >= limit:
                return "loss"

        if (
            mode == "Plus de cartes après un nombre de plis"
            and state["tricks"] >= limit
        ):
            if len(player) > len(bot):
                return "win"
            if len(bot) > len(player):
                return "loss"
            return "push"

        return None

    def _finish_from_card_counts(
        self,
        state: dict,
        player: List[Card],
        bot: List[Card],
    ) -> Optional[str]:
        if player and bot:
            return None

        state["finished"] = True
        if len(player) > len(bot):
            state["outcome"] = "win"
        elif len(bot) > len(player):
            state["outcome"] = "loss"
        else:
            state["outcome"] = "push"
        return state["outcome"]

    def render(self, state: dict) -> Tuple[dict, Optional[str]]:
        player = state["p_deck"]
        bot = state["b_deck"]
        pile = state["pile"]

        st.metric("Plis joués", state.get("tricks", 0))
        player_col, bot_col = st.columns(2)
        with player_col:
            self._render_stack("Toi", player, hide_top=True)
        with bot_col:
            self._render_stack("Bot", bot, hide_top=True)

        st.write(
            f"Plis gagnés — **Toi : {state['player_tricks']}** | "
            f"**Bot : {state['bot_tricks']}**"
        )
        st.write(
            f"Score — **Toi : {state['player_score']}** | "
            f"**Bot : {state['bot_score']}**"
        )
        st.caption(f"Mode : {state['mode']} | Objectif : {state['limit']}")

        if state["finished"]:
            return state, state["outcome"]

        if not st.button("Jouer le pli"):
            return state, None

        special_outcome = self._check_special_victory(state, player, bot)
        if special_outcome is not None:
            state["finished"] = True
            state["outcome"] = special_outcome
            state["analytics"]["events"].append({
                "event_type": "result",
                "outcome": special_outcome,
            })
            return state, special_outcome

        if not player or not bot:
            natural_outcome = self._finish_from_card_counts(state, player, bot)
            if natural_outcome is not None:
                state["analytics"]["events"].append({
                    "event_type": "result",
                    "outcome": natural_outcome,
                })
                return state, natural_outcome

        player_card = player.pop()
        bot_card = bot.pop()
        pile.extend([player_card, bot_card])
        trick_result = "tie"
        if rank_strength(player_card) < rank_strength(bot_card):
            trick_result = "player"
        elif rank_strength(player_card) > rank_strength(bot_card):
            trick_result = "bot"

        trick_cards = [
            card_data(player_card, "player"),
            card_data(bot_card, "bot"),
        ]

        st.markdown("### Cartes révélées")
        player_col, bot_col = st.columns(2)
        with player_col:
            self._render_card(player_card)
        with bot_col:
            self._render_card(bot_card)

        if rank_strength(player_card) < rank_strength(bot_card):
            self._take(player, pile, state, "player")
        elif rank_strength(player_card) > rank_strength(bot_card):
            self._take(bot, pile, state, "bot")
        else:
            state["analytics"]["battles"] += 1
            for _ in range(2):
                if player:
                    battle_card = player.pop()
                    pile.append(battle_card)
                    trick_cards.append(card_data(battle_card, "player"))
                if bot:
                    battle_card = bot.pop()
                    pile.append(battle_card)
                    trick_cards.append(card_data(battle_card, "bot"))

        state["analytics"]["turns"] += 1
        state["analytics"]["events"].append({
            "event_type": "trick",
            "trick": state["tricks"],
            "winner": trick_result,
            "cards": trick_cards,
        })

        special_outcome = self._check_special_victory(state, player, bot)
        if special_outcome is not None:
            state["finished"] = True
            state["outcome"] = special_outcome
            state["analytics"]["events"].append({
                "event_type": "result",
                "outcome": special_outcome,
            })
            return state, special_outcome

        if not player or not bot:
            natural_outcome = self._finish_from_card_counts(state, player, bot)
            if natural_outcome is not None:
                state["analytics"]["events"].append({
                    "event_type": "result",
                    "outcome": natural_outcome,
                })
                return state, natural_outcome

        return state, None
