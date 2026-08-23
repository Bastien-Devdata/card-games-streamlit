import random
from typing import List
from .card import Card, Rank, Suit

class Deck:
    def __init__(self, seed: int | None = None, multi: int = 1) -> None:
        self._rng = random.Random(seed)
        self.cards: List[Card] = []
        for _ in range(multi):
            for s in Suit:
                for r in Rank:
                    self.cards.append(Card(r, s))
        self.shuffle()

    def shuffle(self) -> None:
        self._rng.shuffle(self.cards)

    def draw(self, n: int = 1) -> List[Card]:
        out = []
        for _ in range(n):
            if not self.cards:
                raise RuntimeError("Le paquet est vide.")
            out.append(self.cards.pop())
        return out

    def put_bottom(self, cards: List[Card]) -> None:
        self.cards = list(cards) + self.cards

    def __len__(self) -> int:
        return len(self.cards)
