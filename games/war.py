import streamlit as st

from typing import Tuple, Optional, List

from core.deck import Deck
from core.card import Card, RANK_ORDER
from .registry import register_game


def rank_strength(card: Card) -> int:
    """
    Ordre de force :
    As > Roi > Dame > Valet > 10 > ... > 2
    """
    return RANK_ORDER.index(card.rank.value)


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

            "mode": settings.get(
                "mode",
                "Classique : toutes les cartes"
            ),
            "limit": int(settings.get("limit", 20)),
        }

    def _render_stack(
        self,
        label: str,
        stack: List[Card],
        hide_top: bool = False
    ):
        st.markdown(
            f"**{label}** — cartes : {len(stack)}"
        )

        if stack:
            top = stack[-1]

            if hide_top:
                st.html(
                    "<div class='card back'>🂠</div>"
                )
            else:
                suit = top.suit.value
                rank = top.rank.value

                suit_class = (
                    "red"
                    if suit in {"♥", "♦"}
                    else "black"
                )

                st.html(
                    f"<div class='card {suit_class}'>"
                    f"{suit}{rank}"
                    f"</div>"
                )
        else:
            st.caption("_Épuisé_")

    def _take(
        self,
        winner_stack: List[Card],
        pile: List[Card],
        state: dict,
        winner: str
    ):
        """
        Le gagnant récupère toutes les cartes du pli.
        """

        winner_stack[:0] = pile[:]
        pile.clear()

        state["tricks"] += 1

        if winner == "player":
            state["player_tricks"] += 1
            state["player_score"] += 1
        else:
            state["bot_tricks"] += 1
            state["bot_score"] += 1

    def _check_special_victory(
        self,
        state: dict,
        p: List[Card],
        b: List[Card]
    ) -> Optional[str]:
        mode = state["mode"]
        limit = state["limit"]

        # Mode : premier à gagner X plis
        if mode == "Premier à gagner X plis":
            if state["player_tricks"] >= limit:
                return "win"

            if state["bot_tricks"] >= limit:
                return "loss"

        # Mode : score à atteindre
        if mode == "Score à atteindre":
            if state["player_score"] >= limit:
                return "win"

            if state["bot_score"] >= limit:
                return "loss"

        # Mode : plus de cartes après X plis
        if (
            mode == "Plus de cartes après un nombre de plis"
            and state["tricks"] >= limit
        ):
            if len(p) > len(b):
                return "win"

            if len(b) > len(p):
                return "loss"

            return "push"

        return None

    def render(
        self,
        state: dict
    ) -> Tuple[dict, Optional[str]]:
        p = state["p_deck"]
        b = state["b_deck"]
        pile = state["pile"]

        # Compteurs
        st.metric(
            "Plis joués",
            state.get("tricks", 0)
        )

        col1, col2 = st.columns(2)

        with col1:
            self._render_stack(
                "Toi",
                p,
                hide_top=True
            )

        with col2:
            self._render_stack(
                "Bot",
                b,
                hide_top=True
            )

        st.write(
            f"Plis gagnés — **Toi : "
            f"{state['player_tricks']}** | "
            f"**Bot : {state['bot_tricks']}**"
        )

        st.write(
            f"Score — **Toi : "
            f"{state['player_score']}** | "
            f"**Bot : {state['bot_score']}**"
        )

        st.caption(
            f"Mode : {state['mode']} "
            f"| Objectif : {state['limit']}"
        )

        st.write("")

        # Partie déjà terminée
        if state["finished"]:
            return state, state["outcome"]

        # Bouton pour jouer
        if st.button("🎴 Jouer le pli"):
            # Vérification du mode spécial avant de jouer
            special_outcome = self._check_special_victory(
                state,
                p,
                b
            )

            if special_outcome is not None:
                state["finished"] = True
                state["outcome"] = special_outcome
                return state, special_outcome

            # Mode classique ou fin naturelle
            if not p or not b:
                state["finished"] = True

                if len(p) > len(b):
                    state["outcome"] = "win"
                elif len(b) > len(p):
                    state["outcome"] = "loss"
                else:
                    state["outcome"] = "push"

                return state, state["outcome"]

            # Chaque joueur retourne une carte
            p_card = p.pop()
            b_card = b.pop()

            pile.extend([p_card, b_card])

            # Affichage des cartes
            st.markdown("### Cartes révélées")

            c1, c2 = st.columns(2)

            with c1:
                suit = p_card.suit.value
                rank = p_card.rank.value
                cls = (
                    "red"
                    if suit in {"♥", "♦"}
                    else "black"
                )

                st.html(
                    f"<div class='card {cls}'>"
                    f"{suit}{rank}"
                    f"</div>"
                )

            with c2:
                suit = b_card.suit.value
                rank = b_card.rank.value
                cls = (
                    "red"
                    if suit in {"♥", "♦"}
                    else "black"
                )

                st.html(
                    f"<div class='card {cls}'>"
                    f"{suit}{rank}"
                    f"</div>"
                )

            # Comparaison des cartes
            player_strength = rank_strength(p_card)
            bot_strength = rank_strength(b_card)

            if player_strength < bot_strength:
                self._take(
                    p,
                    pile,
                    state,
                    "player"
                )

            elif player_strength > bot_strength:
                self._take(
                    b,
                    pile,
                    state,
                    "bot"
                )

            else:
                # Bataille
                for _ in range(2):
                    if p:
                        pile.append(p.pop())

                    if b:
                        pile.append(b.pop())

            # Vérification des modes de victoire
            special_outcome = self._check_special_victory(
                state,
                p,
                b
            )

            if special_outcome is not None:
                state["finished"] = True
                state["outcome"] = special_outcome
                return state, special_outcome

            # Vérification du mode classique
            if not p or not b:
                state["finished"] = True

                if len(p) > len(b):
                    state["outcome"] = "win"
                elif len(b) > len(p):
                    state["outcome"] = "loss"
                else:
                    state["outcome"] = "push"

                return state, state["outcome"]

        return state, None