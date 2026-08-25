# games/blackjack.py
import streamlit as st
from typing import Tuple, Optional
from core.deck import Deck
from core.card import Card
from core.hand import bj_total
from .registry import register_game

# Polyfills compat
if not hasattr(st, "rerun") and hasattr(st, "experimental_rerun"):
    st.rerun = st.experimental_rerun  # type: ignore[attr-defined]
if not hasattr(st, "html"):
    def _html(x): st.markdown(x, unsafe_allow_html=True)
    st.html = _html  # type: ignore[attr-defined]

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
- Le croupier tire jusqu’à **17** (le **17 souple** compte comme 17).
- **Blackjack naturel (21 en 2 cartes)** : **victoire immédiate** sauf si le croupier a aussi un blackjack naturel (→ **égalité**).
"""

    def start(self) -> dict:
        deck = Deck()
        player = deck.draw(2)
        dealer = deck.draw(2)

        p_total, p_nat = bj_total(player)
        d_total, d_nat = bj_total(dealer)

        state = {
            "deck": deck,
            "player": player,
            "dealer": dealer,
            "finished": False,
            "outcome": None,      # "win","loss","push"
            "reveal": False,
            "msg": None           # message informatif
        }

        # --- Résolution immédiate du blackjack naturel au départ ---
        if p_nat or d_nat:
            state["reveal"] = True   # on montre la main du croupier
            state["finished"] = True
            if p_nat and d_nat:
                state["outcome"] = "push"
                state["msg"] = "Blackjack naturel des deux côtés : égalité."
            elif p_nat:
                state["outcome"] = "win"
                state["msg"] = "Blackjack naturel ! Victoire immédiate."
            else:  # d_nat
                state["outcome"] = "loss"
                state["msg"] = "Croupier blackjack naturel."
        return state

    # ---------- helpers UI ----------
    def _render_hand(self, label: str, cards: list[Card], hide_first: bool = False):
        st.markdown(f"**{label}**")
        cols = st.columns(max(1, len(cards)))
        for i, c in enumerate(cards):
            with cols[min(i, len(cols)-1)]:
                if hide_first and i == 0:
                    st.html("<div class='card back'>🂠</div>")
                else:
                    suit = c.suit.value
                    rank = c.rank.value
                    suit_class = "red" if suit in {"♥","♦"} else "black"
                    st.html(f"<div class='card {suit_class}'>{suit}{rank}</div>")

    def _dealer_play(self, state: dict):
        deck: Deck = state["deck"]
        dealer: list[Card] = state["dealer"]
        total, _ = bj_total(dealer)
        # croupier tire jusqu’à 17 (soft 17 = 17)
        while total < 17:
            dealer += deck.draw(1)
            total, _ = bj_total(dealer)
        state["dealer"] = dealer

    def _resolve(self, state: dict):
        p_total, p_nat = bj_total(state["player"])
        d_total, d_nat = bj_total(state["dealer"])
        if p_total > 21:
            state["outcome"] = "loss"
        elif d_total > 21:
            state["outcome"] = "win"
        else:
            if p_total > d_total:
                state["outcome"] = "win"
            elif p_total < d_total:
                state["outcome"] = "loss"
            else:
                # égalité
                if p_nat and not d_nat:
                    state["outcome"] = "win"
                elif d_nat and not p_nat:
                    state["outcome"] = "loss"
                else:
                    state["outcome"] = "push"
        state["finished"] = True
        state["reveal"] = True

    # ---------- rendu principal ----------
    def render(self, state: dict) -> Tuple[dict, Optional[str]]:
        # Affichage des mains (selon l'état courant)
        p_total, _ = bj_total(state["player"])
        d_total, _ = bj_total(state["dealer"])

        # Croupier
        self._render_hand("Croupier", state["dealer"], hide_first=not state["reveal"])
        if state["reveal"]:
            st.caption(f"Total croupier : **{d_total}**")
        st.write("")

        # Joueur
        self._render_hand("Toi", state["player"], hide_first=False)
        st.caption(f"Ton total : **{p_total}**")

        # Message d’info (blackjack naturel, etc.)
        if state.get("msg"):
            st.info(state["msg"])

        st.write("")
        outcome: Optional[str] = None

        # Si la partie est déjà finie (ex. blackjack naturel), retourner l’issue
        if state["finished"]:
            return state, state["outcome"]

        # Actions tant que la partie n'est pas finie
        c1, c2 = st.columns(2)

        # --- Tirer ---
        with c1:
            if st.button("🃏 Tirer"):
                state["player"] += state["deck"].draw(1)
                p_total, _ = bj_total(state["player"])
                if p_total > 21:
                    state["reveal"] = True
                    self._dealer_play(state)
                    self._resolve(state)
                    st.rerun()
                else:
                    st.rerun()

        # --- Arrêter ---
        with c2:
            if st.button("✋ Arrêter"):
                state["reveal"] = True
                self._dealer_play(state)
                self._resolve(state)
                st.rerun()

        return state, outcome
