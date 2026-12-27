import random
from datetime import datetime, timedelta

from core.card import RANK_ORDER, Rank, Suit
from core.deck import Deck
from core.hand import bj_total


SUITS = [suit.value for suit in Suit]


def card_event(card, owner):
    return {
        "owner": owner,
        "rank": card.rank.value,
        "suit": card.suit.value,
    }


def generate_blackjack(rng: random.Random) -> tuple:
    deck = Deck(seed=rng.randrange(1 << 32))
    player = deck.draw(2)
    dealer = deck.draw(2)
    events = [{
        "event_type": "deal",
        "cards": [card_event(card, "player") for card in player]
        + [card_event(card, "dealer") for card in dealer],
    }]

    player_total, player_natural = bj_total(player)
    dealer_total, dealer_natural = bj_total(dealer)
    initial_player_cards = [str(card) for card in player]
    visible_dealer_initial_cards = [str(card) for card in dealer[1:]]
    drawn_cards = []
    actions = []
    blackjacks = int(player_natural) + int(dealer_natural)
    busts = 0
    if player_natural or dealer_natural:
        if player_natural and dealer_natural:
            result = "push"
        elif player_natural:
            result = "win"
        else:
            result = "loss"
        return result, {
            "initial_player_cards": initial_player_cards,
            "visible_dealer_initial_cards": visible_dealer_initial_cards,
            "drawn_cards": drawn_cards,
            "player_actions": actions,
            "blackjacks": blackjacks,
            "busts": busts,
        }, events

    while player_total < 21 and rng.random() < 0.35:
        drawn = deck.draw(1)
        player += drawn
        actions.append("tirer")
        drawn_cards.extend([str(card) for card in drawn])
        events.append({
            "event_type": "player_draw",
            "cards": [card_event(card, "player") for card in drawn],
        })
        player_total, _ = bj_total(player)

    if player_total > 21:
        busts += 1
        result = "loss"
        return result, {
            "initial_player_cards": initial_player_cards,
            "visible_dealer_initial_cards": visible_dealer_initial_cards,
            "drawn_cards": drawn_cards,
            "player_actions": actions,
            "blackjacks": blackjacks,
            "busts": busts,
        }, events
    actions.append("arrêter")

    while bj_total(dealer)[0] < 17:
        drawn = deck.draw(1)
        dealer += drawn
        events.append({
            "event_type": "dealer_draw",
            "cards": [card_event(card, "dealer") for card in drawn],
        })

    dealer_total, dealer_natural = bj_total(dealer)
    if dealer_total > 21:
        busts += 1
    if dealer_total > 21 or player_total > dealer_total:
        result = "win"
    elif player_total < dealer_total:
        result = "loss"
    elif player_natural and not dealer_natural:
        result = "win"
    elif dealer_natural and not player_natural:
        result = "loss"
    else:
        result = "push"
    return result, {
        "initial_player_cards": initial_player_cards,
        "visible_dealer_initial_cards": visible_dealer_initial_cards,
        "drawn_cards": drawn_cards,
        "player_actions": actions,
        "blackjacks": blackjacks,
        "busts": busts,
    }, events


def generate_war(rng: random.Random, settings: dict) -> tuple:
    deck = Deck(seed=rng.randrange(1 << 32))
    half = len(deck) // 2
    player = deck.cards[:half]
    bot = deck.cards[half:]
    pile = []
    events = [{
        "event_type": "deal",
        "cards": [card_event(card, "player") for card in player]
        + [card_event(card, "bot") for card in bot],
    }]
    tricks = player_tricks = bot_tricks = battles = 0
    player_score = bot_score = 0
    limit = int(settings.get("limit", 20))
    mode = settings.get("mode", "Classique : toutes les cartes")
    rank_strength = {rank: index for index, rank in enumerate(RANK_ORDER)}

    while player and bot:
        player_card = player.pop()
        bot_card = bot.pop()
        pile.extend([player_card, bot_card])
        player_strength = rank_strength[player_card.rank.value]
        bot_strength = rank_strength[bot_card.rank.value]
        winner = "tie"
        if player_strength < bot_strength:
            winner = "player"
            player[:0] = pile
            pile = []
            player_tricks += 1
            player_score += 1
        elif player_strength > bot_strength:
            winner = "bot"
            bot[:0] = pile
            pile = []
            bot_tricks += 1
            bot_score += 1
        else:
            battles += 1
            for _ in range(2):
                if player:
                    pile.append(player.pop())
                if bot:
                    pile.append(bot.pop())

        tricks += 1
        events.append({
            "event_type": "trick",
            "trick": tricks,
            "winner": winner,
            "cards": [card_event(player_card, "player"), card_event(bot_card, "bot")],
        })

        if mode == "Premier à gagner X plis" and (
            player_tricks >= limit or bot_tricks >= limit
        ):
            break
        if mode == "Score à atteindre" and (
            player_score >= limit or bot_score >= limit
        ):
            break
        if mode == "Plus de cartes après un nombre de plis" and tricks >= limit:
            break

        if tricks >= 500:
            break

    if mode == "Premier à gagner X plis":
        result = "win" if player_tricks >= bot_tricks else "loss"
    elif mode == "Score à atteindre":
        result = "win" if player_score >= bot_score else "loss"
    elif mode == "Plus de cartes après un nombre de plis" and tricks >= limit:
        result = "win" if len(player) > len(bot) else "loss" if len(bot) > len(player) else "push"
    else:
        result = "win" if len(player) > len(bot) else "loss" if len(bot) > len(player) else "push"

    events.append({"event_type": "result", "outcome": result})
    return result, {
        "player_cards": len(player),
        "bot_cards": len(bot),
        "tricks": tricks,
        "battles": battles,
    }, events


def generate_party(game: str, rng: random.Random, settings: dict):
    if game == "Blackjack":
        return generate_blackjack(rng)
    if game == "Bataille":
        return generate_war(rng, settings)
    raise ValueError(f"Jeu non pris en charge : {game}")
