from typing import Protocol, Any, Tuple, Optional

class Game(Protocol):
    name: str
    def rules_md(self) -> str: ...
    def start(self) -> dict: ...
    def render(self, state: dict) -> Tuple[dict, Optional[str]]:
        """
        Rendu + logique UI avec Streamlit.
        Retourne (new_state, outcome) où outcome ∈ {"win","loss","push", None}
        """
        ...
