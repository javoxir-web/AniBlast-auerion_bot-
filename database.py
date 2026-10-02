import sqlite3
from typing import Optional

from config import DB_PATH, OWNER_ID, REQUIRED_CHANNEL


_connection = sqlite3.connect(DB_PATH)
_connection.row_factory = sqlite3.Row


# =========================================================
# DATABASE HELPERS
# =========================================================

def _ensure_column(cur, table: str, column: str, coltype: str) -> None:
    cols = [
        row[1]
        for row in cur.execute(f"PRAGMA table_info({table})").fetchall()
    ]

    if column not in cols:
        cur.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {coltype}"
        )


# =========================================================
# INIT DATABASE
# =========================================================

def init_db() -> None:
    cur = _connection.cursor()

    # -----------------------------------------------------
    # USERS
    # -----------------------------------------------------

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT NOT NULL,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # -----------------------------------------------------
    # MOVIES
    # -----------------------------------------------------

    cur.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            genre TEXT,
            year TEXT,
            description TEXT,
            file_id TEXT NOT NULL,
            file_type TEXT NOT NULL DEFAULT 'video',
            section TEXT,
            views INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    _ensure_column(cur, "movies", "section", "TEXT")

    # -----------------------------------------------------
    # MOVIE VIEWS
    # -----------------------------------------------------

    cur.execute("""
        CREATE TABLE IF NOT EXISTS movie_views (
            movie_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (movie_id, user_id)
        )
    """)

    # -----------------------------------------------------
    # KATALOG: ANIME -> SEASON -> QISM
    # -----------------------------------------------------

    cur.execute("""
        CREATE TABLE IF NOT EXISTS series (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL UNIQUE COLLATE NOCASE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS seasons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            series_id INTEGER NOT NULL,
            number INTEGER NOT NULL,
            UNIQUE (series_id, number)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS episodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            season_id INTEGER NOT NULL,
            number INTEGER NOT NULL,
            file_id TEXT NOT NULL,
            file_type TEXT NOT NULL DEFAULT 'video',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (season_id, number)
        )
    """)

    # =====================================================
    # ADMINS
    # =====================================================

    cur.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            added_by INTEGER,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            can_add_movie INTEGER NOT NULL DEFAULT 0,
            can_delete_movie INTEGER NOT NULL DEFAULT 0,
            can_view_stats INTEGER NOT NULL DEFAULT 0,
            can_broadcast INTEGER NOT NULL DEFAULT 0,
            can_ban INTEGER NOT NULL DEFAULT 0
        )
    """)

    # =====================================================
    # SETTINGS
    # =====================================================

    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)

    # Bot default ON
    cur.execute("""
        INSERT OR IGNORE INTO settings (key, value)
        VALUES ('bot_active', '1')
    """)

    # Majburiy obuna: .env da kanal bo'lsa yoqilgan, bo'lmasa o'chirilgan.
    # Keyin admin paneldan o'zgartiriladi.
    cur.execute("""
        INSERT OR IGNORE INTO settings (key, value)
        VALUES ('sub_required', ?)
    """, ("1" if REQUIRED_CHANNEL else "0",))

    # =====================================================
    # LOGS
    # =====================================================

    cur.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            admin_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    _connection.commit()


# =========================================================
# USERS
# =========================================================

def add_user(
    user_id: int,
    username: Optional[str],
    full_name: str
) -> None:

    _connection.execute("""
        INSERT INTO users (user_id, username, full_name)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            username = excluded.username,
            full_name = excluded.full_name,
            last_seen = CURRENT_TIMESTAMP
    """, (
        user_id,
        username,
        full_name
    ))

    _connection.commit()


def get_all_user_ids():
    rows = _connection.execute(
        "SELECT user_id FROM users ORDER BY user_id"
    ).fetchall()

    return [row["user_id"] for row in rows]


# =========================================================
# MOVIES
# =========================================================

def get_movie(code: str):
    return _connection.execute(
        """
        SELECT *
        FROM movies
        WHERE lower(code) = lower(?)
        """,
        (code.strip(),)
    ).fetchone()


def get_movie_by_id(movie_id: int):
    return _connection.execute(
        """
        SELECT *
        FROM movies
        WHERE id = ?
        """,
        (movie_id,)
    ).fetchone()


def search_movies(query: str, limit: int = 10):
    q = f"%{query.strip()}%"

    return _connection.execute("""
        SELECT *
        FROM movies
        WHERE title LIKE ?
           OR code LIKE ?
           OR genre LIKE ?
        ORDER BY id DESC
        LIMIT ?
    """, (
        q,
        q,
        q,
        limit
    )).fetchall()


def add_movie(
    code: str,
    title: str,
    genre: str,
    year: str,
    description: str,
    file_id: str,
    file_type: str,
    section: str = "",
) -> bool:

    try:
        _connection.execute("""
            INSERT INTO movies
            (
                code,
                title,
                genre,
                year,
                description,
                file_id,
                file_type,
                section
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code.strip(),
            title.strip(),
            genre.strip(),
            year.strip(),
            description.strip(),
            file_id,
            file_type,
            (section or "").strip()
        ))

        _connection.commit()

        return True

    except sqlite3.IntegrityError:
        return False


def delete_movie(code: str) -> bool:

    cur = _connection.execute(
        """
        DELETE FROM movies
        WHERE lower(code) = lower(?)
        """,
        (code.strip(),)
    )

    _connection.commit()

    return cur.rowcount > 0


# =========================================================
# MOVIE VIEWS
# =========================================================

def increment_views(
    movie_id: int,
    user_id: int
) -> int:

    try:

        _connection.execute(
            """
            INSERT INTO movie_views
            (movie_id, user_id)
            VALUES (?, ?)
            """,
            (
                movie_id,
                user_id
            )
        )

        _connection.execute(
            """
            UPDATE movies
            SET views = views + 1
            WHERE id = ?
            """,
            (movie_id,)
        )

        _connection.commit()

    except sqlite3.IntegrityError:
        pass

    row = _connection.execute(
        """
        SELECT views
        FROM movies
        WHERE id = ?
        """,
        (movie_id,)
    ).fetchone()

    return row["views"] if row else 0


# =========================================================
# KATALOG: ANIME -> SEASON -> QISM
# =========================================================

def add_series(title: str):
    """Yangi anime qo'shadi. Yaratilgan id qaytadi, nom band bo'lsa None."""
    try:
        cur = _connection.execute(
            "INSERT INTO series (title) VALUES (?)",
            (title.strip(),)
        )
        _connection.commit()
        return cur.lastrowid

    except sqlite3.IntegrityError:
        return None


def get_all_series():
    return _connection.execute(
        "SELECT * FROM series ORDER BY title COLLATE NOCASE"
    ).fetchall()


def get_series(series_id: int):
    return _connection.execute(
        "SELECT * FROM series WHERE id = ?",
        (series_id,)
    ).fetchone()


def search_series(query: str, limit: int = 10):
    return _connection.execute(
        """
        SELECT * FROM series
        WHERE title LIKE ?
        ORDER BY title COLLATE NOCASE
        LIMIT ?
        """,
        (f"%{query.strip()}%", limit)
    ).fetchall()


def delete_series(series_id: int) -> bool:
    _connection.execute(
        """
        DELETE FROM episodes WHERE season_id IN
            (SELECT id FROM seasons WHERE series_id = ?)
        """,
        (series_id,)
    )
    _connection.execute(
        "DELETE FROM seasons WHERE series_id = ?",
        (series_id,)
    )
    cur = _connection.execute(
        "DELETE FROM series WHERE id = ?",
        (series_id,)
    )
    _connection.commit()
    return cur.rowcount > 0


def add_season(series_id: int):
    """Keyingi season raqami bilan season qo'shadi. (id, raqam) qaytaradi."""
    row = _connection.execute(
        "SELECT COALESCE(MAX(number), 0) AS m FROM seasons WHERE series_id = ?",
        (series_id,)
    ).fetchone()

    number = row["m"] + 1

    cur = _connection.execute(
        "INSERT INTO seasons (series_id, number) VALUES (?, ?)",
        (series_id, number)
    )
    _connection.commit()
    return cur.lastrowid, number


def get_seasons(series_id: int):
    """Season + qismlar soni."""
    return _connection.execute(
        """
        SELECT s.*,
               (SELECT COUNT(*) FROM episodes e WHERE e.season_id = s.id) AS ep_count
        FROM seasons s
        WHERE s.series_id = ?
        ORDER BY s.number
        """,
        (series_id,)
    ).fetchall()


def get_season(season_id: int):
    return _connection.execute(
        "SELECT * FROM seasons WHERE id = ?",
        (season_id,)
    ).fetchone()


def delete_season(season_id: int) -> bool:
    _connection.execute(
        "DELETE FROM episodes WHERE season_id = ?",
        (season_id,)
    )
    cur = _connection.execute(
        "DELETE FROM seasons WHERE id = ?",
        (season_id,)
    )
    _connection.commit()
    return cur.rowcount > 0


def add_episode(
    season_id: int,
    file_id: str,
    file_type: str,
    number=None
):
    """
    Qism qo'shadi. number berilmasa - keyingi bo'sh raqam beriladi.
    Shu raqamli qism bor bo'lsa, fayli almashtiriladi.
    (raqam, almashtirildimi) qaytaradi.
    """
    replaced = False

    if number is None:
        row = _connection.execute(
            "SELECT COALESCE(MAX(number), 0) AS m FROM episodes WHERE season_id = ?",
            (season_id,)
        ).fetchone()
        number = row["m"] + 1

    exists = _connection.execute(
        "SELECT id FROM episodes WHERE season_id = ? AND number = ?",
        (season_id, number)
    ).fetchone()

    if exists:
        _connection.execute(
            "UPDATE episodes SET file_id = ?, file_type = ? WHERE id = ?",
            (file_id, file_type, exists["id"])
        )
        replaced = True
    else:
        _connection.execute(
            """
            INSERT INTO episodes (season_id, number, file_id, file_type)
            VALUES (?, ?, ?, ?)
            """,
            (season_id, number, file_id, file_type)
        )

    _connection.commit()
    return number, replaced


def get_episodes(season_id: int):
    return _connection.execute(
        "SELECT * FROM episodes WHERE season_id = ? ORDER BY number",
        (season_id,)
    ).fetchall()


def get_episode(episode_id: int):
    return _connection.execute(
        "SELECT * FROM episodes WHERE id = ?",
        (episode_id,)
    ).fetchone()


def get_adjacent_episodes(season_id: int, number: int):
    """(oldingi, keyingi) qismlar; bo'lmasa None."""
    prev_ep = _connection.execute(
        """
        SELECT * FROM episodes
        WHERE season_id = ? AND number < ?
        ORDER BY number DESC LIMIT 1
        """,
        (season_id, number)
    ).fetchone()

    next_ep = _connection.execute(
        """
        SELECT * FROM episodes
        WHERE season_id = ? AND number > ?
        ORDER BY number ASC LIMIT 1
        """,
        (season_id, number)
    ).fetchone()

    return prev_ep, next_ep


def delete_episode(season_id: int, number: int) -> bool:
    cur = _connection.execute(
        "DELETE FROM episodes WHERE season_id = ? AND number = ?",
        (season_id, number)
    )
    _connection.commit()
    return cur.rowcount > 0


# =========================================================
# STATS
# =========================================================

def get_stats() -> dict:

    users = _connection.execute(
        "SELECT COUNT(*) AS c FROM users"
    ).fetchone()["c"]

    movies = _connection.execute(
        "SELECT COUNT(*) AS c FROM movies"
    ).fetchone()["c"]

    views = _connection.execute(
        """
        SELECT COALESCE(SUM(views), 0) AS c
        FROM movies
        """
    ).fetchone()["c"]

    admins = _connection.execute(
        "SELECT COUNT(*) AS c FROM admins"
    ).fetchone()["c"]

    series = _connection.execute(
        "SELECT COUNT(*) AS c FROM series"
    ).fetchone()["c"]

    episodes = _connection.execute(
        "SELECT COUNT(*) AS c FROM episodes"
    ).fetchone()["c"]

    return {
        "series": series,
        "episodes": episodes,
        "users": users,
        "movies": movies,
        "views": views,
        "admins": admins
    }


def get_latest_movies(limit: int = 10):

    return _connection.execute("""
        SELECT *
        FROM movies
        ORDER BY id DESC
        LIMIT ?
    """, (limit,)).fetchall()


def get_top_movies(limit: int = 10):

    return _connection.execute("""
        SELECT *
        FROM movies
        ORDER BY views DESC, id DESC
        LIMIT ?
    """, (limit,)).fetchall()


# =========================================================
# ADMINS
# =========================================================

PERMISSIONS = [
    "can_add_movie",
    "can_delete_movie",
    "can_view_stats",
    "can_broadcast",
    "can_ban",
]


def add_admin(
    user_id: int,
    username: str = "",
    full_name: str = "",
    added_by: int = 0,
) -> bool:

    if user_id == OWNER_ID:
        return False

    try:

        _connection.execute("""
            INSERT INTO admins
            (
                user_id,
                username,
                full_name,
                added_by
            )
            VALUES (?, ?, ?, ?)
        """, (
            user_id,
            username,
            full_name,
            added_by
        ))

        _connection.commit()

        return True

    except sqlite3.IntegrityError:
        return False


def remove_admin(user_id: int) -> bool:

    if user_id == OWNER_ID:
        return False

    cur = _connection.execute(
        """
        DELETE FROM admins
        WHERE user_id = ?
        """,
        (user_id,)
    )

    _connection.commit()

    return cur.rowcount > 0


def get_admin(user_id: int):

    if user_id == OWNER_ID:
        return None

    return _connection.execute(
        """
        SELECT *
        FROM admins
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()


def get_all_admins():

    return _connection.execute("""
        SELECT *
        FROM admins
        ORDER BY added_at DESC
    """).fetchall()


def is_admin(user_id: int) -> bool:

    if user_id == OWNER_ID:
        return True

    row = _connection.execute(
        """
        SELECT user_id
        FROM admins
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()

    return row is not None


def set_permission(
    user_id: int,
    permission: str,
    value: bool
) -> bool:

    if user_id == OWNER_ID:
        return False

    if permission not in PERMISSIONS:
        return False

    cur = _connection.execute(
        f"""
        UPDATE admins
        SET {permission} = ?
        WHERE user_id = ?
        """,
        (
            1 if value else 0,
            user_id
        )
    )

    _connection.commit()

    return cur.rowcount > 0


def has_permission(
    user_id: int,
    permission: str
) -> bool:

    # OWNER everything can do
    if user_id == OWNER_ID:
        return True

    if permission not in PERMISSIONS:
        return False

    row = _connection.execute(
        f"""
        SELECT {permission}
        FROM admins
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()

    if not row:
        return False

    return bool(row[permission])


# =========================================================
# SETTINGS
# =========================================================

def get_setting(
    key: str,
    default: str = ""
) -> str:

    row = _connection.execute(
        """
        SELECT value
        FROM settings
        WHERE key = ?
        """,
        (key,)
    ).fetchone()

    return row["value"] if row else default


def set_setting(
    key: str,
    value: str
) -> None:

    _connection.execute("""
        INSERT INTO settings (key, value)
        VALUES (?, ?)
        ON CONFLICT(key)
        DO UPDATE SET value = excluded.value
    """, (
        key,
        value
    ))

    _connection.commit()


def is_bot_active() -> bool:
    return get_setting("bot_active", "1") == "1"


def set_bot_active(active: bool) -> None:
    set_setting(
        "bot_active",
        "1" if active else "0"
    )


# =========================================================
# MAJBURIY OBUNA
# =========================================================

def is_sub_required() -> bool:
    return get_setting(
        "sub_required",
        "1" if REQUIRED_CHANNEL else "0"
    ) == "1"


def set_sub_required(active: bool) -> None:
    set_setting(
        "sub_required",
        "1" if active else "0"
    )


def get_required_channel() -> str:
    return (
        get_setting("required_channel", "")
        or REQUIRED_CHANNEL
        or ""
    ).strip()


def set_required_channel(channel: str) -> None:
    set_setting(
        "required_channel",
        channel.strip()
    )


# =========================================================
# LOGS
# =========================================================

def add_log(
    admin_id: int,
    action: str,
    details: str = ""
) -> None:

    _connection.execute("""
        INSERT INTO logs
        (
            admin_id,
            action,
            details
        )
        VALUES (?, ?, ?)
    """, (
        admin_id,
        action,
        details
    ))

    _connection.commit()


def get_logs(limit: int = 20):

    return _connection.execute("""
        SELECT *
        FROM logs
        ORDER BY id DESC
        LIMIT ?
    """, (limit,)).fetchall()