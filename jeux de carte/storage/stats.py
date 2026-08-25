import os, sqlite3
from typing import Optional, List, Dict

class StatsStore:
    def __init__(self, path: str):
        self.path = path
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self._ensure()

    def _conn(self):
        return sqlite3.connect(self.path)

    def _ensure(self):
        with self._conn() as con:
            cur = con.cursor()
            cur.execute("""
            CREATE TABLE IF NOT EXISTS stats(
                player TEXT NOT NULL,
                game   TEXT NOT NULL,
                wins   INTEGER NOT NULL DEFAULT 0,
                losses INTEGER NOT NULL DEFAULT 0,
                pushes INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT
            );
            """)
            cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS stats_uq ON stats(player, game);")
            cur.execute("""
            CREATE TABLE IF NOT EXISTS games_log(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player TEXT,
                game TEXT,
                result TEXT,         -- win/loss/push/NULL
                started_at TEXT,
                ended_at TEXT,
                aborted INTEGER NOT NULL DEFAULT 0
            );
            """)

    # --- Agrégats ---
    def get_stats(self, player: str, game: str) -> Dict:
        with self._conn() as con:
            cur = con.cursor()
            cur.execute("SELECT wins, losses, pushes, updated_at FROM stats WHERE player=? AND game=?", (player, game))
            row = cur.fetchone()
            if not row:
                return {"wins":0,"losses":0,"pushes":0,"updated_at":None}
            return {"wins":row[0],"losses":row[1],"pushes":row[2],"updated_at":row[3]}

    def get_all_stats_for_player(self, player: str) -> List[Dict]:
        with self._conn() as con:
            cur = con.cursor()
            cur.execute("SELECT game, wins, losses, pushes, updated_at FROM stats WHERE player=? ORDER BY game", (player,))
            rows = cur.fetchall()
        return [{"game":r[0], "wins":r[1], "losses":r[2], "pushes":r[3], "updated_at":r[4]} for r in rows]

    def update_stats(self, player: str, game: str, outcome: str):
        assert outcome in {"win","loss","push"}
        field = {"win":"wins","loss":"losses","push":"pushes"}[outcome]
        with self._conn() as con:
            cur = con.cursor()
            # upsert
            cur.execute("SELECT wins,losses,pushes FROM stats WHERE player=? AND game=?", (player, game))
            row = cur.fetchone()
            if row:
                cur.execute(f"UPDATE stats SET {field} = {field} + 1, updated_at = datetime('now') WHERE player=? AND game=?",
                            (player, game))
            else:
                wins, losses, pushes = (1,0,0) if field=="wins" else (0,1,0) if field=="losses" else (0,0,1)
                cur.execute("INSERT INTO stats(player, game, wins, losses, pushes, updated_at) VALUES(?,?,?,?,?, datetime('now'))",
                            (player, game, wins, losses, pushes))

    # --- Journal ---
    def log_game(self, player: str, game: str, result: Optional[str], started_at: Optional[str], ended_at: Optional[str], aborted: bool):
        with self._conn() as con:
            con.execute(
                "INSERT INTO games_log(player, game, result, started_at, ended_at, aborted) VALUES(?,?,?,?,?,?)",
                (player, game, result, started_at, ended_at, 1 if aborted else 0)
            )
