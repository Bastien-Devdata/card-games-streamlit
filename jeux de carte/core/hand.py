from typing import List, Tuple
from .card import Card

def bj_total(cards: List[Card]) -> Tuple[int, bool]:
    """
    Total Blackjack avec As comptés 11 puis ramenés à 1 si dépasse 21.
    Retourne (total, blackjack_naturel)
    """
    total = 0
    aces = 0
    for c in cards:
        v = c.value_blackjack()
        total += v
        if v == 11:
            aces += 1
    # ajuster les As
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    natural = (len(cards) == 2) and total == 21
    return total, natural
