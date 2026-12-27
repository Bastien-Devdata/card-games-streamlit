import json
import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional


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
                game TEXT NOT NULL,
                wins INTEGER NOT NULL DEFAULT 0,
                losses INTEGER NOT NULL DEFAULT 0,
                pushes INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT
            );
            """)
            cur.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS stats_uq "
                "ON stats(player, game);"
            )
            cur.execute("""
            CREATE TABLE IF NOT EXISTS games_log(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player TEXT,
                game TEXT,
                result TEXT,
                started_at TEXT,
                ended_at TEXT,
                aborted INTEGER NOT NULL DEFAULT 0
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS parties(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player TEXT NOT NULL,
                game TEXT NOT NULL,
                result TEXT,
                aborted INTEGER NOT NULL DEFAULT 0,
                started_at TEXT,
                ended_at TEXT,
                duration_seconds REAL,
                settings_json TEXT,
                final_state_json TEXT,
                is_generated INTEGER NOT NULL DEFAULT 0
            );
            """)
            columns = {
                row[1] for row in cur.execute("PRAGMA table_info(parties)").fetchall()
            }
            if "is_generated" not in columns:
                cur.execute(
                    "ALTER TABLE parties ADD COLUMN is_generated "
                    "INTEGER NOT NULL DEFAULT 0"
                )
            cur.execute("""
            CREATE TABLE IF NOT EXISTS game_events(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                party_id INTEGER NOT NULL,
                sequence INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                event_json TEXT,
                FOREIGN KEY(party_id) REFERENCES parties(id)
            );
            """)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS card_events(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                party_id INTEGER NOT NULL,
                sequence INTEGER NOT NULL,
                owner TEXT,
                rank TEXT,
                suit TEXT,
                card_code TEXT,
                event_type TEXT NOT NULL,
                FOREIGN KEY(party_id) REFERENCES parties(id)
            );
            """)
            cur.execute(
                "CREATE INDEX IF NOT EXISTS parties_player_game "
                "ON parties(player, game);"
            )
            cur.execute(
                "CREATE INDEX IF NOT EXISTS card_events_card "
                "ON card_events(rank, suit);"
            )

    def delete_data(
        self,
        generated_only: bool = True,
        game: Optional[str] = None,
        mode: Optional[str] = None,
    ) -> int:
        with self._conn() as con:
            rows = con.execute(
                "SELECT id, game, settings_json FROM parties"
            ).fetchall()
            party_ids = []
            for party_id, party_game, settings_json in rows:
                if generated_only and not con.execute(
                    "SELECT is_generated FROM parties WHERE id=?",
                    (party_id,),
                ).fetchone()[0]:
                    continue
                if game and party_game != game:
                    continue
                if mode:
                    try:
                        settings = json.loads(settings_json) if settings_json else {}
                    except json.JSONDecodeError:
                        settings = {}
                    if settings.get("mode") != mode:
                        continue
                party_ids.append(party_id)

            if party_ids:
                placeholders = ",".join("?" for _ in party_ids)
                con.execute(
                    f"DELETE FROM card_events WHERE party_id IN ({placeholders})",
                    party_ids,
                )
                con.execute(
                    f"DELETE FROM game_events WHERE party_id IN ({placeholders})",
                    party_ids,
                )
                con.execute(
                    f"DELETE FROM parties WHERE id IN ({placeholders})",
                    party_ids,
                )
            if not generated_only and not game and not mode:
                con.execute("DELETE FROM card_events")
                con.execute("DELETE FROM game_events")
                con.execute("DELETE FROM parties")
                con.execute("DELETE FROM games_log")
            con.execute("DELETE FROM stats")
            con.execute(
                """
                INSERT INTO stats(player, game, wins, losses, pushes, updated_at)
                SELECT player, game,
                       SUM(result='win'), SUM(result='loss'), SUM(result='push'),
                       datetime('now')
                FROM parties
                WHERE aborted=0 AND result IS NOT NULL
                GROUP BY player, game
                """
            )
        return len(party_ids)

    def insert_generated_party(
        self,
        player: str,
        game: str,
        result: str,
        settings: dict,
        final_state: dict,
        events: list,
    ) -> int:
        with self._conn() as con:
            cursor = con.execute(
                "INSERT INTO parties("
                "player, game, result, aborted, started_at, ended_at, "
                "duration_seconds, settings_json, final_state_json, is_generated"
                ") VALUES(?,?,?,?,NULL,NULL,NULL,?,?,1)",
                (
                    player,
                    game,
                    result,
                    0,
                    json.dumps(settings, ensure_ascii=False),
                    json.dumps(final_state, ensure_ascii=False, default=str),
                ),
            )
            party_id = int(cursor.lastrowid)
            for sequence, event in enumerate(events, start=1):
                event_type = str(event.get("event_type", "event"))
                con.execute(
                    "INSERT INTO game_events(party_id, sequence, event_type, event_json) "
                    "VALUES(?,?,?,?)",
                    (
                        party_id,
                        sequence,
                        event_type,
                        json.dumps(event, ensure_ascii=False, default=str),
                    ),
                )
                for card in event.get("cards", []):
                    con.execute(
                        "INSERT INTO card_events("
                        "party_id, sequence, owner, rank, suit, card_code, event_type"
                        ") VALUES(?,?,?,?,?,?,?)",
                        (
                            party_id,
                            sequence,
                            card.get("owner"),
                            card.get("rank"),
                            card.get("suit"),
                            f"{card.get('suit')}{card.get('rank')}",
                            event_type,
                        ),
                    )
            field = {"win": "wins", "loss": "losses", "push": "pushes"}[result]
            row = con.execute(
                "SELECT wins, losses, pushes FROM stats "
                "WHERE player=? AND game=?",
                (player, game),
            ).fetchone()
            if row:
                con.execute(
                    f"UPDATE stats SET {field}={field}+1, "
                    "updated_at=datetime('now') WHERE player=? AND game=?",
                    (player, game),
                )
            else:
                wins = 1 if result == "win" else 0
                losses = 1 if result == "loss" else 0
                pushes = 1 if result == "push" else 0
                con.execute(
                    "INSERT INTO stats(player, game, wins, losses, pushes, updated_at) "
                    "VALUES(?,?,?,?,?,datetime('now'))",
                    (player, game, wins, losses, pushes),
                )
            con.execute(
                "INSERT INTO games_log(player, game, result, started_at, ended_at, aborted) "
                "VALUES(?,?,?,?,?,0)",
                (player, game, result, None, None),
            )
            return party_id

    def get_stats(self, player: str, game: str) -> Dict:
        with self._conn() as con:
            row = con.execute(
                "SELECT wins, losses, pushes, updated_at FROM stats "
                "WHERE player=? AND game=?",
                (player, game),
            ).fetchone()
        if not row:
            return {"wins": 0, "losses": 0, "pushes": 0, "updated_at": None}
        return {"wins": row[0], "losses": row[1], "pushes": row[2], "updated_at": row[3]}

    def get_all_stats_for_player(self, player: str) -> List[Dict]:
        with self._conn() as con:
            rows = con.execute(
                "SELECT game, wins, losses, pushes, updated_at FROM stats "
                "WHERE player=? ORDER BY game",
                (player,),
            ).fetchall()
        return [
            {"game": r[0], "wins": r[1], "losses": r[2], "pushes": r[3], "updated_at": r[4]}
            for r in rows
        ]

    def update_stats(self, player: str, game: str, outcome: str):
        if outcome not in {"win", "loss", "push"}:
            raise ValueError("Résultat invalide.")
        field = {"win": "wins", "loss": "losses", "push": "pushes"}[outcome]
        with self._conn() as con:
            row = con.execute(
                "SELECT wins, losses, pushes FROM stats WHERE player=? AND game=?",
                (player, game),
            ).fetchone()
            if row:
                con.execute(
                    f"UPDATE stats SET {field} = {field} + 1, "
                    "updated_at = datetime('now') WHERE player=? AND game=?",
                    (player, game),
                )
            else:
                values = {
                    "wins": (1, 0, 0),
                    "losses": (0, 1, 0),
                    "pushes": (0, 0, 1),
                }[field]
                con.execute(
                    "INSERT INTO stats(player, game, wins, losses, pushes, updated_at) "
                    "VALUES(?,?,?,?,?, datetime('now'))",
                    (player, game, *values),
                )

    def log_game(
        self,
        player: str,
        game: str,
        result: Optional[str],
        started_at: Optional[str],
        ended_at: Optional[str],
        aborted: bool,
    ):
        with self._conn() as con:
            con.execute(
                "INSERT INTO games_log(player, game, result, started_at, ended_at, aborted) "
                "VALUES(?,?,?,?,?,?)",
                (player, game, result, started_at, ended_at, 1 if aborted else 0),
            )

    def start_party(
        self,
        player: str,
        game: str,
        settings: dict,
    ) -> int:
        with self._conn() as con:
            cursor = con.execute(
                "INSERT INTO parties(player, game, settings_json) "
                "VALUES(?,?,?)",
                (player, game, json.dumps(settings, ensure_ascii=False)),
            )
            return int(cursor.lastrowid)

    def finish_party(
        self,
        party_id: int,
        result: Optional[str],
        aborted: bool,
        final_state: dict,
    ):
        with self._conn() as con:
            con.execute(
                "UPDATE parties SET result=?, aborted=?, final_state_json=? WHERE id=?",
                (
                    result,
                    1 if aborted else 0,
                    json.dumps(final_state, ensure_ascii=False, default=str),
                    party_id,
                ),
            )

    def log_events(self, party_id: int, events: list[dict]):
        with self._conn() as con:
            for sequence, event in enumerate(events, start=1):
                event_type = str(event.get("event_type", "event"))
                con.execute(
                    "INSERT INTO game_events(party_id, sequence, event_type, event_json) "
                    "VALUES(?,?,?,?)",
                    (
                        party_id,
                        sequence,
                        event_type,
                        json.dumps(event, ensure_ascii=False, default=str),
                    ),
                )
                for card in event.get("cards", []):
                    rank = card.get("rank")
                    suit = card.get("suit")
                    con.execute(
                        "INSERT INTO card_events("
                        "party_id, sequence, owner, rank, suit, card_code, event_type"
                        ") VALUES(?,?,?,?,?,?,?)",
                        (
                            party_id,
                            sequence,
                            card.get("owner"),
                            rank,
                            suit,
                            f"{suit}{rank}",
                            event_type,
                        ),
                    )

    def get_analysis(self, player: str, game: Optional[str] = None) -> Dict:
        query = (
            "SELECT COUNT(*), SUM(result='win'), SUM(result='loss'), "
            "SUM(result='push'), AVG(duration_seconds) FROM parties "
            "WHERE player=? AND aborted=0"
        )
        params = [player]
        if game:
            query += " AND game=?"
            params.append(game)
        with self._conn() as con:
            row = con.execute(query, params).fetchone()
        total = row[0] or 0
        wins = row[1] or 0
        losses = row[2] or 0
        pushes = row[3] or 0
        return {
            "total": total,
            "wins": wins,
            "losses": losses,
            "pushes": pushes,
            "win_rate": (wins / total * 100) if total else 0,
            "average_duration": row[4],
        }

    def get_card_frequencies(
        self,
        player: str,
        game: Optional[str] = None,
        limit: int = 15,
    ) -> List[Dict]:
        query = (
            "SELECT c.rank, c.suit, COUNT(*) FROM card_events c "
            "JOIN parties p ON p.id=c.party_id "
            "WHERE p.player=?"
        )
        params = [player]
        if game:
            query += " AND p.game=?"
            params.append(game)
        query += " GROUP BY c.rank, c.suit ORDER BY COUNT(*) DESC LIMIT ?"
        params.append(limit)
        with self._conn() as con:
            rows = con.execute(query, params).fetchall()
        return [{"rank": r[0], "suit": r[1], "count": r[2]} for r in rows]

    def get_distinct_values(self, column: str) -> List[str]:
        if column not in {"player", "game"}:
            raise ValueError("Colonne invalide.")
        with self._conn() as con:
            rows = con.execute(
                f"SELECT DISTINCT {column} FROM parties "
                f"WHERE {column} IS NOT NULL AND {column} <> '' ORDER BY {column}"
            ).fetchall()
        return [row[0] for row in rows]

    def get_parties(
        self,
        player: Optional[str] = None,
        game: Optional[str] = None,
        result: Optional[str] = None,
        include_abandoned: bool = False,
    ) -> List[Dict]:
        query = """
            SELECT id, player, game, result, aborted, started_at, ended_at,
                   duration_seconds, settings_json, final_state_json, is_generated
            FROM parties WHERE 1=1
        """
        params = []
        if player:
            query += " AND player=?"
            params.append(player)
        if game:
            query += " AND game=?"
            params.append(game)
        if result:
            query += " AND result=?"
            params.append(result)
        if not include_abandoned:
            query += " AND aborted=0"
        query += " ORDER BY id DESC"

        with self._conn() as con:
            rows = con.execute(query, params).fetchall()
        columns = [
            "id", "player", "game", "result", "aborted", "started_at",
            "ended_at", "duration_seconds", "settings_json", "final_state_json",
            "is_generated",
        ]
        return [dict(zip(columns, row)) for row in rows]

    def get_filtered_card_frequencies(
        self,
        player: Optional[str] = None,
        game: Optional[str] = None,
        result: Optional[str] = None,
        include_abandoned: bool = False,
        limit: int = 25,
    ) -> List[Dict]:
        query = """
            SELECT c.rank, c.suit, c.owner, COUNT(*)
            FROM card_events c
            JOIN parties p ON p.id=c.party_id
            WHERE 1=1
        """
        params = []
        if player:
            query += " AND p.player=?"
            params.append(player)
        if game:
            query += " AND p.game=?"
            params.append(game)
        if result:
            query += " AND p.result=?"
            params.append(result)
        if not include_abandoned:
            query += " AND p.aborted=0"
        query += (
            " GROUP BY c.rank, c.suit, c.owner "
            "ORDER BY COUNT(*) DESC LIMIT ?"
        )
        params.append(limit)
        with self._conn() as con:
            rows = con.execute(query, params).fetchall()
        return [
            {"rank": row[0], "suit": row[1], "owner": row[2], "count": row[3]}
            for row in rows
        ]

    def get_events_for_parties(self, party_ids: list[int]) -> List[Dict]:
        if not party_ids:
            return []
        placeholders = ",".join("?" for _ in party_ids)
        with self._conn() as con:
            rows = con.execute(
                "SELECT party_id, event_type, event_json FROM game_events "
                f"WHERE party_id IN ({placeholders}) ORDER BY party_id, sequence",
                party_ids,
            ).fetchall()
        return [
            {"party_id": row[0], "event_type": row[1], "event_json": row[2]}
            for row in rows
        ]
