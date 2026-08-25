# games/war.py
import streamlit as st
from typing import Tuple, Optional, List
from core.deck import Deck
from core.card import Card, RANK_ORDER
from .registry import register_game

# ordre de force pour la Bataille : A > K > Q > J > 10 > ... > 2
def rank_strength(c: Card) -> int:
    # plus petit index = plus fort (A>K>Q>...>2)
    return RANK_ORDER.index(c.rank.value)

@register_game("Bataille")
class WarGame:
    name = "Bataille"

    def rules_md(self) -> str:
        return """
**But** : capturer toutes les cartes.  
**Tour** : chaque joueur retourne sa carte du dessus ; la plus forte gagne le pli.  
**Égalité** : “bataille” → chacun pose **1 carte face cachée** puis **1 visible** ; le gagnant prend toutes les cartes du pli.  
**Fin** : un joueur n’a plus de cartes.  
**Compteur** : le nombre de **plis joués** augmente à chaque fois qu’un pli est **remporté**.
"""

    def start(self) -> dict:
        deck = Deck()
        # donner la moitié à chaque joueur
        half = len(deck) // 2
        p_deck = deck.cards[:half]
        b_deck = deck.cards[half:]
        return {
            "p_deck": p_deck,      # liste (dessus à la fin pour pop())
            "b_deck": b_deck,
            "pile": [],            # cartes du pli en cours (cumul en cas de bataille)
            "finished": False,
            "outcome": None,
            "tricks": 0            # <-- compteur de plis remportés dans la partie
        }

    def _render_stack(self, label: str, stack: List[Card], hide_top: bool = False):
        st.markdown(f"**{label}** — cartes: {len(stack)}")
        if stack:
            top = stack[-1]
            if hide_top:
                st.html("<div class='card back'>🂠</div>")
            else:
                suit = top.suit.value
                rank = top.rank.value
                suit_class = "red" if suit in {"♥","♦"} else "black"
                st.html(f"<div class='card {suit_class}'>{suit}{rank}</div>")
        else:
            st.caption("_épuisé_")

    def _take(self, winner_stack: List[Card], pile: List[Card], state: dict):
        """Le gagnant prend tout le pli (mis en bas du paquet) + incrémente les plis joués."""
        winner_stack[:0] = pile[:]   # mettre au bas
        pile.clear()
        state["tricks"] = state.get("tricks", 0) + 1

    def render(self, state: dict) -> Tuple[dict, Optional[str]]:
        p = state["p_deck"]
        b = state["b_deck"]
        pile = state["pile"]

        # --- Bandeau d'info : compteur de plis ---
        st.metric("Plis joués", state.get("tricks", 0))

        # affichage paquets
        col1, col2 = st.columns(2)
        with col1:
            self._render_stack("Toi", p, hide_top=True)
        with col2:
            self._render_stack("Bot", b, hide_top=True)

        st.write("")
        outcome = None

        if state["finished"]:
            outcome = state["outcome"]
            return state, outcome

        # action: jouer un pli
        if st.button("🎴 Jouer le pli"):
            # si l'un n'a plus de cartes, on termine
            if not p or not b:
                state["finished"] = True
                state["outcome"] = "win" if len(p) > len(b) else ("loss" if len(b) > len(p) else "push")
                return state, state["outcome"]

            # chacun retourne une carte
            p_card = p.pop()
            b_card = b.pop()
            pile.extend([p_card, b_card])

            # montrer cartes
            st.markdown("### Cartes révélées")
            c1, c2 = st.columns(2)
            with c1:
                suit = p_card.suit.value; rank = p_card.rank.value
                cls = "red" if suit in {"♥","♦"} else "black"
                st.html(f"<div class='card {cls}'>{suit}{rank}</div>")
            with c2:
                suit = b_card.suit.value; rank = b_card.rank.value
                cls = "red" if suit in {"♥","♦"} else "black"
                st.html(f"<div class='card {cls}'>{suit}{rank}</div>")

            # évaluer le pli
            ps = rank_strength(p_card)
            bs = rank_strength(b_card)
            if ps < bs:                     # joueur gagne → prend le pli (+1 pli)
                self._take(p, pile, state)
            elif ps > bs:                   # bot gagne → prend le pli (+1 pli)
                self._take(b, pile, state)
            else:
                # bataille: si possible, chacun met 1 face cachée puis 1 visible
                # (le pli sera résolu au clic suivant)
                for _ in range(2):
                    if p: pile.append(p.pop())
                    if b: pile.append(b.pop())

            # fin possible ?
            if not p or not b:
                state["finished"] = True
                state["outcome"] = "win" if len(p) > len(b) else ("loss" if len(b) > len(p) else "push")
                return state, state["outcome"]

        return state, None
