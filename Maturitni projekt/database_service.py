import hashlib
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "icy_tower.db")

_DB_INITIALIZED = False


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    return conn


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_db(force: bool = False) -> None:
    """Vytvoří tabulky a výchozí data (běží jen jednou, pokud není force=True)."""
    global _DB_INITIALIZED
    if _DB_INITIALIZED and not force:
        return

    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                email TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS difficulties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                difficulty_id INTEGER NOT NULL,
                points INTEGER NOT NULL CHECK (points >= 0),
                max_floor INTEGER NOT NULL DEFAULT 0 CHECK (max_floor >= 0),
                played_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (difficulty_id) REFERENCES difficulties(id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                description TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS user_achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                achievement_id INTEGER NOT NULL,
                unlocked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (user_id, achievement_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (achievement_id) REFERENCES achievements(id) ON DELETE CASCADE
            );
            """
        )

        for diff_name in ("Easy", "Normal", "Hard"):
            conn.execute(
                "INSERT OR IGNORE INTO difficulties (name) VALUES (?);",
                (diff_name,),
            )

        achievements = [
            ("FIRST_100", "První stovka", "Dosáhni alespoň 100 bodů v jednom kole."),
            ("FLOOR_20", "Dvacet pater", "Vyskákej alespoň do 20. patra věže."),
            ("TOWER_MASTER", "Mistr věže", "Dosáhni alespoň 1000 bodů v jednom kole."),
        ]
        for code, title, desc in achievements:
            conn.execute(
                """
                INSERT OR IGNORE INTO achievements (code, title, description)
                VALUES (?, ?, ?);
                """,
                (code, title, desc),
            )

        conn.commit()

    _DB_INITIALIZED = True


def register_user(username: str, password: str, email: str | None = None) -> int | None:
    init_db()
    clean_name = username.strip()
    if not clean_name or not password:
        return None
    try:
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO users (username, password_hash, email)
                VALUES (?, ?, ?);
                """,
                (clean_name, _hash_password(password), email.strip() if email else None),
            )
            conn.commit()
            return int(cur.lastrowid)
    except sqlite3.IntegrityError:
        return None


def login_user(username: str, password: str) -> dict | None:
    init_db()
    clean_name = username.strip()
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, username, email, created_at
            FROM users
            WHERE username = ? AND password_hash = ?;
            """,
            (clean_name, _hash_password(password)),
        ).fetchone()
        return dict(row) if row else None


def get_or_create_user(username: str, password: str = "1234", email: str | None = None) -> dict | None:
    user = login_user(username, password)
    if user:
        return user
    user_id = register_user(username, password, email)
    if user_id is not None:
        return login_user(username, password)
    return None


def get_difficulty_id(name: str = "Normal") -> int | None:
    init_db()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM difficulties WHERE name = ?;",
            (name,),
        ).fetchone()
        return int(row["id"]) if row else None


def record_score(
    user_id: int,
    points: int,
    max_floor: int = 0,
    difficulty: str = "Normal",
) -> bool:
    init_db()
    diff_id = get_difficulty_id(difficulty)
    if diff_id is None:
        return False
    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO scores (user_id, difficulty_id, points, max_floor)
                VALUES (?, ?, ?, ?);
                """,
                (user_id, diff_id, max(0, int(points)), max(0, int(max_floor))),
            )
            conn.commit()
        return True
    except sqlite3.Error as exc:
        print(f"Chyba při ukládání skóre: {exc}")
        return False


def unlock_achievement_by_code(user_id: int, code: str) -> str | None:
    """Pokud achievement ještě není odemčený, uloží ho a vrátí jeho název."""
    init_db()
    with get_connection() as conn:
        ach = conn.execute(
            "SELECT id, title FROM achievements WHERE code = ?;",
            (code,),
        ).fetchone()
        if not ach:
            return None

        ach_id = int(ach["id"])
        already = conn.execute(
            """
            SELECT 1 FROM user_achievements
            WHERE user_id = ? AND achievement_id = ?;
            """,
            (user_id, ach_id),
        ).fetchone()
        if already:
            return None

        conn.execute(
            """
            INSERT INTO user_achievements (user_id, achievement_id)
            VALUES (?, ?);
            """,
            (user_id, ach_id),
        )
        conn.commit()
        return str(ach["title"])


def evaluate_achievements(user_id: int, points: int, max_floor: int) -> list[str]:
    """Vyhodnotí achievementy po dohrání kola a vrátí seznam nově získaných."""
    unlocked: list[str] = []
    checks = [
        (points >= 100, "FIRST_100"),
        (max_floor >= 20, "FLOOR_20"),
        (points >= 1000, "TOWER_MASTER"),
    ]
    for condition, code in checks:
        if condition:
            title = unlock_achievement_by_code(user_id, code)
            if title:
                unlocked.append(title)
    return unlocked


def get_leaderboard(limit: int = 5, difficulty: str | None = None) -> list[dict]:
    init_db()
    query = """
        SELECT
            u.username,
            d.name AS difficulty,
            s.points,
            s.max_floor,
            s.played_at
        FROM scores s
        JOIN users u ON u.id = s.user_id
        JOIN difficulties d ON d.id = s.difficulty_id
    """
    params: list = []
    if difficulty:
        query += " WHERE d.name = ?"
        params.append(difficulty)

    query += " ORDER BY s.points DESC, s.max_floor DESC, s.id DESC LIMIT ?;"
    params.append(int(limit))

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def get_user_achievements(user_id: int) -> list[dict]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT a.code, a.title, a.description, ua.unlocked_at
            FROM user_achievements ua
            JOIN achievements a ON a.id = ua.achievement_id
            WHERE ua.user_id = ?
            ORDER BY ua.unlocked_at DESC;
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]