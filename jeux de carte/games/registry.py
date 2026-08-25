import importlib
import pkgutil
from typing import Dict, Callable
from .base import Game
import games

GAMES: Dict[str, Game] = {}
_REGISTER: Dict[str, Callable[[], Game]] = {}

def register_game(name: str):
    """
    Décorateur pour enregistrer un jeu.
    Usage:
      @register_game("Blackjack")
      class BlackjackGame: ...
    """
    def deco(cls):
        def factory():
            return cls()
        _REGISTER[name] = factory
        return cls
    return deco

def load_games():
    """Importe tous les modules du package games (sauf base/registry/__init__)."""
    for _, module_name, _ in pkgutil.iter_modules(games.__path__):
        if module_name in {"base", "registry", "__init__"}:
            continue
        importlib.import_module(f"games.{module_name}")
    # instancie
    GAMES.clear()
    for name, factory in _REGISTER.items():
        GAMES[name] = factory()
