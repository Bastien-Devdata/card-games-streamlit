from dataclasses import dataclass
from enum import Enum

class Suit(Enum):
    SPADES = "♠"
    HEARTS = "♥"
    DIAMONDS = "♦"
    CLUBS = "♣"

RANK_ORDER = ["A","K","Q","J","10","9","8","7","6","5","4","3","2"]  # utile pour la Bataille

class Rank(Enum):
    TWO = "2"
    THREE = "3"
    FOUR = "4"
    FIVE = "5"
    SIX = "6"
    SEVEN = "7"
    EIGHT = "8"
    NINE = "9"
    TEN = "10"
    JACK = "J"
    QUEEN = "Q"
    KING = "K"
    ACE = "A"

@dataclass(frozen=True)
class Card:
    rank: Rank
    suit: Suit

    def __str__(self) -> str:
        return f"{self.suit.value}{self.rank.value}"

    def value_blackjack(self) -> int:
        if self.rank in {Rank.JACK, Rank.QUEEN, Rank.KING}:
            return 10
        if self.rank == Rank.ACE:
            return 11  # ajustement As géré dans le total
        return int(self.rank.value)
