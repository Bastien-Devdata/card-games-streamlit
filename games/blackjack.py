from typing import Optional, Tuple

import streamlit as st

from core.card import Card
from core.deck import Deck
from core.hand import bj_total

from .registry import register_game


def card_data(card: Card, owner: str) -> dict:
    return {
        "owner": owner,
        "rank": card.rank.value,
        "suit": card.suit.value,
    }


@register_game("Blackjack")
class BlackjackGame:
    name = "Blackjack"

    def rules_md(self) -> str:
        return """
**But** : faire un total supérieur au croupier sans dépasser 21.
**Valeurs** : J/Q/K = 10 ; As = 1 ou 11 (au mieux).
**Déroulé** :
- Deux cartes pour toi, deux pour le croupier (une cachée).
- Tu peux **Tirer** des cartes, ou **Arrêter**.
- Le croupier tire jusqu'à **17** (le **17 souple** compte comme 17).
- **Blackjack naturel (21 en 2 cartes)** : **victoire immédiate** sauf si le croupier a aussi un blackjack naturel (égalité).
"""

    def start(self) -> dict:
        deck = Deck()
        player = deck.draw(2)
        dealer = deck.draw(2)
        _, player_natural = bj_total(player)
        _, dealer_natural = bj_total(dealer)
        state = {
            "deck": deck,
            "player": player,
            "dealer": dealer,
            "finished": False,
            "outcome": None,
            "reveal": False,
            "msg": None,
            "analytics": {
                "events": [],
                "initial_player_cards": [str(card) for card in player],
                "visible_dealer_initial_cards": [str(card) for card in dealer[1:]],
                "drawn_cards": [],
                "player_actions": [],
                "blackjacks": int(player_natural) + int(dealer_natural),
                "busts": 0,
            },
        }
        state["analytics"]["events"].append({
            "event_type": "deal",
            "cards": [
                card_data(card, "player") for card in player
            ] + [
                card_data(card, "dealer") for card in dealer
            ],
        })

        if player_natural or dealer_natural:
            state["reveal"] = True
            state["finished"] = True
            if player_natural and dealer_natural:
                state["outcome"] = "push"
                state["msg"] = "Blackjack naturel des deux côtés : égalité."
            elif player_natural:
                state["outcome"] = "win"
                state["msg"] = "Blackjack naturel ! Victoire immédiate."
            else:
                state["outcome"] = "loss"
                state["msg"] = "Croupier blackjack naturel."
            state["analytics"]["events"].append({
                "event_type": "natural_result",
                "outcome": state["outcome"],
            })
        return state

    @staticmethod
    def _render_hand(
        label: str,
        cards: list[Card],
        hide_first: bool = False,
    ) -> None:
        st.markdown(f"**{label}**")
        cols = st.columns(max(1, len(cards)))
        for index, card in enumerate(cards):
            with cols[min(index, len(cols) - 1)]:
                if hide_first and index == 0:
                    st.html("<div class='card back'>🂠</div>")
                else:
                    suit = card.suit.value
                    rank = card.rank.value
                    suit_class = "red" if suit in {"♥", "♦"} else "black"
                    st.html(f"<div class='card {suit_class}'>{suit}{rank}</div>")

    @staticmethod
    def _dealer_play(state: dict) -> None:
        deck: Deck = state["deck"]
        dealer: list[Card] = state["dealer"]
        total, _ = bj_total(dealer)
        while total < 17:
            drawn = deck.draw(1)
            dealer += drawn
            state["analytics"]["events"].append({
                "event_type": "dealer_draw",
                "cards": [card_data(card, "dealer") for card in drawn],
            })
            total, _ = bj_total(dealer)
        state["dealer"] = dealer

    @staticmethod
    def _resolve(state: dict) -> None:
        player_total, player_natural = bj_total(state["player"])
        dealer_total, dealer_natural = bj_total(state["dealer"])

        if player_total > 21:
            state["outcome"] = "loss"
        elif dealer_total > 21:
            state["analytics"]["busts"] += 1
            state["outcome"] = "win"
        elif player_total > dealer_total:
            state["outcome"] = "win"
        elif player_total < dealer_total:
            state["outcome"] = "loss"
        elif player_natural and not dealer_natural:
            state["outcome"] = "win"
        elif dealer_natural and not player_natural:
            state["outcome"] = "loss"
        else:
            state["outcome"] = "push"

        state["finished"] = True
        state["reveal"] = True

    def render(self, state: dict) -> Tuple[dict, Optional[str]]:
        player_total, _ = bj_total(state["player"])
        dealer_total, _ = bj_total(state["dealer"])

        self._render_hand(
            "Croupier",
            state["dealer"],
            hide_first=not state["reveal"],
        )
        if state["reveal"]:
            st.caption(f"Total croupier : **{dealer_total}**")

        st.write("")
        self._render_hand("Toi", state["player"])
        st.caption(f"Ton total : **{player_total}**")

        if state.get("msg"):
            st.info(state["msg"])

        if state["finished"]:
            return state, state["outcome"]

        draw_col, stand_col = st.columns(2)
        with draw_col:
            if st.button("Tirer"):
                drawn = state["deck"].draw(1)
                state["player"] += drawn
                state["analytics"]["player_actions"].append("tirer")
                state["analytics"]["drawn_cards"].extend(
                    [str(card) for card in drawn]
                )
                state["analytics"]["events"].append({
                    "event_type": "player_draw",
                    "cards": [card_data(card, "player") for card in drawn],
                })
                player_total, _ = bj_total(state["player"])
                if player_total > 21:
                    state["analytics"]["busts"] += 1
                    state["reveal"] = True
                    self._dealer_play(state)
                    self._resolve(state)
                    state["analytics"]["events"].append({
                        "event_type": "result",
                        "outcome": state["outcome"],
                    })
                st.rerun()

        with stand_col:
            if st.button("Arrêter"):
                state["analytics"]["player_actions"].append("arrêter")
                state["reveal"] = True
                self._dealer_play(state)
                self._resolve(state)
                state["analytics"]["events"].append({
                    "event_type": "player_stand",
                })
                state["analytics"]["events"].append({
                    "event_type": "result",
                    "outcome": state["outcome"],
                })
                st.rerun()

        return state, None
