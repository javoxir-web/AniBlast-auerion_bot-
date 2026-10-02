"""
Database layer (async).

Storage arxitekturasi:
    TELEGRAM  -> video/document fayllarning o'zi (asosiy storage)
    DATABASE  -> anime metadata + Telegram `file_id` (+ `file_unique_id`)
    RENDER    -> faqat bot kodi; diskda hech qanday video saqlanmaydi

Ikki backend qo'llab-quvvatlanadi (bir xil API):
    * PostgreSQL (asyncpg)  -> DATABASE_URL berilganda. PRODUCTION UCHUN SHUNI ISHLATING.
    * SQLite (stdlib)       -> DATABASE_URL yo'q bo'lsa, faqat lokal sinov uchun.

DIQQAT: Render'ning (bepul/oddiy) fayl tizimi EPHEMERAL - har redeploy/restartda
SQLite fayli yo'qoladi. Shuning uchun production'da DATABASE_URL (PostgreSQL) majburiy.

SQL `?` placeholder bilan yoziladi; PostgreSQL uchun avtomatik `$1, $2, ...` ga o'giriladi.
"""
import asyncio
import logging
import sqlite3
from typing import Optional

from config import DATABASE_URL, DB_PATH, OWNER_ID, REQUIRED_CHANNEL

logger = logging.getLogger(__name__)

USE_PG = bool(DATABASE_URL)


# =========================================================
# BACKENDS
# =========================================================

def _is_write(sql: str) -> bool:
    return sql.lstrip()[:6].upper() in ("INSERT", "UPDATE", "DELETE")


class _SqliteBackend:
    """stdlib sqlite3, threadda ishlaydi (event loop bloklanmaydi)."""

    is_pg = False

    def __init__(self, path: str):
        self._path = path
        self._conn: Optional[sqlite3.Connection] = None
        self._lock = asyncio.Lock()

    async def connect(self) -> None:
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        logger.warning(
            "SQLite ishlatilmoqda (%s). Render'da bu fayl redeploy'da yo'qoladi - "
            "production uchun DATABASE_URL (PostgreSQL) bering.", self._path
        )

    async def close(self) -> None:
        if self._conn:
            self._conn.close()

    def _run(self, sql: str, args: tuple, mode: str):
        cur = self._conn.execute(sql, args)
        if mode == "all":
            result = cur.fetchall()
        elif mode == "one":
            result = cur.fetchone()
        else:
            result = cur.rowcount
        if _is_write(sql):
            self._conn.commit()
        return result

    async def _call(self, sql: str, args: tuple, mode: str):
        async with self._lock:
            return await asyncio.to_thread(self._run, sql, args, mode)

    async def execute(self, sql: str, *args) -> int:
        return await self._call(sql, args, "count")

    async def fetch(self, sql: str, *args):
        return await self._call(sql, args, "all")

    async def fetchrow(self, sql: str, *args):
        return await self._call(sql, args, "one")

    async def fetchval(self, sql: str, *args):
        row = await self.fetchrow(sql, *args)
        return row[0] if row else None


class _PgBackend:
    """asyncpg connection pool."""

    is_pg = True

    def __init__(self, dsn: str):
        self._dsn = dsn
        self._pool = None

    async def connect(self) -> None:
        import asyncpg  # faqat PostgreSQL rejimida kerak

        self._pool = await asyncpg.create_pool(
            self._dsn, min_size=1, max_size=5, command_timeout=30
        )

    async def close(self) -> None:
        if self._pool:
            await self._pool.close()

    @staticmethod
    def _q(sql: str) -> str:
        out, n = [], 0
        for ch in sql:
            if ch == "?":
                n += 1
                out.append(f"${n}")
            else:
                out.append(ch)
        return "".join(out)

    async def execute(self, sql: str, *args) -> int:
        status = await self._pool.execute(self._q(sql), *args)
        # "DELETE 3" / "UPDATE 1" -> 3 / 1
        try:
            return int(status.rsplit(" ", 1)[-1])
        except (ValueError, AttributeError):
            return 0

    async def fetch(self, sql: str, *args):
        return await self._pool.fetch(self._q(sql), *args)

    async def fetchrow(self, sql: str, *args):
        return await self._pool.fetchrow(self._q(sql), *args)

    async def fetchval(self, sql: str, *args):
        return await self._pool.fetchval(self._q(sql), *args)


_db = _PgBackend(DATABASE_URL) if USE_PG else _SqliteBackend(DB_PATH)

# Dialekt farqlari
_LIKE = "ILIKE" if USE_PG else "LIKE"  # PG'da LIKE registrga sezgir
_PK = "SERIAL PRIMARY KEY" if USE_PG else "INTEGER PRIMARY KEY AUTOINCREMENT"
_BIGINT = "BIGINT" if USE_PG else "INTEGER"  # Telegram ID'lar int32 dan katta
_TS = "TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP" if USE_PG else "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"


async def _ensure_column(table: str, column: str, coltype: str) -> None:
    if USE_PG:
        await _db.execute(
            f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {coltype}"
        )
        return

    cols = [r[1] for r in await _db.fetch(f"PRAGMA table_info({table})")]
    if column not in cols:
        await _db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {coltype}")


# =========================================================
# INIT / CLOSE
# =========================================================

async def init_db() -> None:
    await _db.connect()

    await _db.execute(f"""
        CREATE TABLE IF NOT EXISTS users (
            user_id {_BIGINT} PRIMARY KEY,
            username TEXT,
            full_name TEXT NOT NULL,
            joined_at {_TS},
            last_seen {_TS}
        )
    """)

    # Eski "bitta fayllik anime" (kod bilan) - mavjud funksiyalar buzilmasligi uchun saqlanadi
    await _db.execute(f"""
        CREATE TABLE IF NOT EXISTS movies (
            id {_PK},
            code TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            genre TEXT,
            year TEXT,
            description TEXT,
            file_id TEXT NOT NULL,
            file_type TEXT NOT NULL DEFAULT 'video',
            section TEXT,
            views INTEGER NOT NULL DEFAULT 0,
            created_at {_TS}
        )
    """)
    await _ensure_column("movies", "section", "TEXT")
    await _ensure_column("movies", "file_unique_id", "TEXT")

    await _db.execute(f"""
        CREATE TABLE IF NOT EXISTS movie_views (
            movie_id INTEGER NOT NULL,
            user_id {_BIGINT} NOT NULL,
            viewed_at {_TS},
            PRIMARY KEY (movie_id, user_id)
        )
    """)

    # ---- Katalog: ANIME (series) -> SEASON -> QISM (episode) ----
    title_col = "title TEXT NOT NULL" if USE_PG else "title TEXT NOT NULL UNIQUE COLLATE NOCASE"
    await _db.execute(f"""
        CREATE TABLE IF NOT EXISTS series (
            id {_PK},
            {title_col},
            description TEXT,
            category TEXT,
            created_at {_TS}
        )
    """)
    await _ensure_column("series", "description", "TEXT")
    await _ensure_column("series", "category", "TEXT")
    if USE_PG:
        await _db.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS series_title_lower_idx "
            "ON series (lower(title))"
        )

    await _db.execute(f"""
        CREATE TABLE IF NOT EXISTS seasons (
            id {_PK},
            series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
            number INTEGER NOT NULL,
            UNIQUE (series_id, number)
        )
    """)

    # Episode: faqat Telegram file_id + metadata. Video fayl hech qayerda saqlanmaydi.
    await _db.execute(f"""
        CREATE TABLE IF NOT EXISTS episodes (
            id {_PK},
            season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
            number INTEGER NOT NULL,
            file_id TEXT NOT NULL,
            file_unique_id TEXT,
            file_type TEXT NOT NULL DEFAULT 'video',
            created_at {_TS},
            UNIQUE (season_id, number)
        )
    """)
    await _ensure_column("episodes", "file_unique_id", "TEXT")

    await _db.execute(f"""
        CREATE TABLE IF NOT EXISTS admins (
            user_id {_BIGINT} PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            added_by {_BIGINT},
            added_at {_TS},
            can_add_movie INTEGER NOT NULL DEFAULT 0,
            can_delete_movie INTEGER NOT NULL DEFAULT 0,
            can_view_stats INTEGER NOT NULL DEFAULT 0,
            can_broadcast INTEGER NOT NULL DEFAULT 0,
            can_ban INTEGER NOT NULL DEFAULT 0
        )
    """)

    await _db.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    await _db.execute(
        "INSERT INTO settings (key, value) VALUES ('bot_active', '1') "
        "ON CONFLICT DO NOTHING"
    )
    await _db.execute(
        "INSERT INTO settings (key, value) VALUES ('sub_required', ?) "
        "ON CONFLICT DO NOTHING",
        "1" if REQUIRED_CHANNEL else "0",
    )

    await _db.execute(f"""
        CREATE TABLE IF NOT EXISTS logs (
            id {_PK},
            admin_id {_BIGINT} NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            created_at {_TS}
        )
    """)


async def close_db() -> None:
    await _db.close()


# =========================================================
# USERS
# =========================================================

async def add_user(user_id: int, username: Optional[str], full_name: str) -> None:
    await _db.execute(
        """
        INSERT INTO users (user_id, username, full_name)
        VALUES (?, ?, ?)
        ON CONFLICT (user_id) DO UPDATE SET
            username = excluded.username,
            full_name = excluded.full_name,
            last_seen = CURRENT_TIMESTAMP
        """,
        user_id, username, full_name,
    )


async def get_all_user_ids():
    rows = await _db.fetch("SELECT user_id FROM users ORDER BY user_id")
    return [row["user_id"] for row in rows]


# =========================================================
# MOVIES (kod bilan bitta fayllik anime)
# =========================================================

async def get_movie(code: str):
    return await _db.fetchrow(
        "SELECT * FROM movies WHERE lower(code) = lower(?)", code.strip()
    )


async def get_movie_by_id(movie_id: int):
    return await _db.fetchrow("SELECT * FROM movies WHERE id = ?", movie_id)


async def search_movies(query: str, limit: int = 10):
    q = f"%{query.strip()}%"
    return await _db.fetch(
        f"""
        SELECT * FROM movies
        WHERE title {_LIKE} ? OR code {_LIKE} ? OR genre {_LIKE} ?
        ORDER BY id DESC
        LIMIT ?
        """,
        q, q, q, limit,
    )


async def add_movie(
    code: str,
    title: str,
    genre: str,
    year: str,
    description: str,
    file_id: str,
    file_type: str,
    section: str = "",
    file_unique_id: Optional[str] = None,
) -> bool:
    """Qo'shildi -> True; kod band bo'lsa (registrga qaramay) -> False."""
    if await get_movie(code):
        return False

    new_id = await _db.fetchval(
        """
        INSERT INTO movies
            (code, title, genre, year, description, file_id, file_unique_id,
             file_type, section)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT DO NOTHING
        RETURNING id
        """,
        code.strip(), title.strip(), genre.strip(), year.strip(),
        description.strip(), file_id, file_unique_id, file_type,
        (section or "").strip(),
    )
    return new_id is not None


async def delete_movie(code: str) -> bool:
    n = await _db.execute(
        "DELETE FROM movies WHERE lower(code) = lower(?)", code.strip()
    )
    return n > 0


# =========================================================
# MOVIE VIEWS
# =========================================================

async def increment_views(movie_id: int, user_id: int) -> int:
    """Har bir foydalanuvchi uchun faqat 1 marta sanaladi."""
    inserted = await _db.fetchval(
        """
        INSERT INTO movie_views (movie_id, user_id) VALUES (?, ?)
        ON CONFLICT DO NOTHING
        RETURNING movie_id
        """,
        movie_id, user_id,
    )
    if inserted is not None:
        await _db.execute(
            "UPDATE movies SET views = views + 1 WHERE id = ?", movie_id
        )

    views = await _db.fetchval("SELECT views FROM movies WHERE id = ?", movie_id)
    return views or 0


# =========================================================
# KATALOG: ANIME -> SEASON -> QISM
# =========================================================

async def add_series(title: str, description: str = "", category: str = ""):
    """Yangi anime. Yaratilgan id qaytadi, nom band bo'lsa None."""
    return await _db.fetchval(
        """
        INSERT INTO series (title, description, category)
        VALUES (?, ?, ?)
        ON CONFLICT DO NOTHING
        RETURNING id
        """,
        title.strip(), (description or "").strip(), (category or "").strip(),
    )


async def update_series_info(series_id: int, description: str, category: str) -> bool:
    n = await _db.execute(
        "UPDATE series SET description = ?, category = ? WHERE id = ?",
        (description or "").strip(), (category or "").strip(), series_id,
    )
    return n > 0


async def get_all_series():
    return await _db.fetch("SELECT * FROM series ORDER BY lower(title)")


async def get_series(series_id: int):
    return await _db.fetchrow("SELECT * FROM series WHERE id = ?", series_id)


async def search_series(query: str, limit: int = 10):
    q = f"%{query.strip()}%"
    return await _db.fetch(
        f"""
        SELECT * FROM series
        WHERE title {_LIKE} ? OR category {_LIKE} ?
        ORDER BY lower(title)
        LIMIT ?
        """,
        q, q, limit,
    )


async def delete_series(series_id: int) -> bool:
    # CASCADE bor, lekin eski SQLite bazalarida FK yo'q - shuning uchun qo'lda ham o'chiramiz
    await _db.execute(
        "DELETE FROM episodes WHERE season_id IN "
        "(SELECT id FROM seasons WHERE series_id = ?)",
        series_id,
    )
    await _db.execute("DELETE FROM seasons WHERE series_id = ?", series_id)
    n = await _db.execute("DELETE FROM series WHERE id = ?", series_id)
    return n > 0


async def add_season(series_id: int):
    """Keyingi raqamli season qo'shadi. (id, raqam) qaytaradi."""
    row = await _db.fetchrow(
        """
        INSERT INTO seasons (series_id, number)
        SELECT CAST(? AS INTEGER), COALESCE(MAX(number), 0) + 1
        FROM seasons WHERE series_id = ?
        RETURNING id, number
        """,
        series_id, series_id,
    )
    return row["id"], row["number"]


async def get_seasons(series_id: int):
    """Season + qismlar soni."""
    return await _db.fetch(
        """
        SELECT s.*,
               (SELECT COUNT(*) FROM episodes e WHERE e.season_id = s.id) AS ep_count
        FROM seasons s
        WHERE s.series_id = ?
        ORDER BY s.number
        """,
        series_id,
    )


async def get_season(season_id: int):
    return await _db.fetchrow("SELECT * FROM seasons WHERE id = ?", season_id)


async def delete_season(season_id: int) -> bool:
    await _db.execute("DELETE FROM episodes WHERE season_id = ?", season_id)
    n = await _db.execute("DELETE FROM seasons WHERE id = ?", season_id)
    return n > 0


async def add_episode(
    season_id: int,
    file_id: str,
    file_type: str,
    number=None,
    file_unique_id: Optional[str] = None,
):
    """
    Qism qo'shadi (faqat file_id saqlanadi). number berilmasa - keyingi bo'sh raqam.
    Shu raqamli qism bor bo'lsa, file_id almashtiriladi.
    (raqam, almashtirildimi) qaytaradi.
    """
    if number is None:
        number = await _db.fetchval(
            "SELECT COALESCE(MAX(number), 0) + 1 FROM episodes WHERE season_id = ?",
            season_id,
        )

    existing = await _db.fetchrow(
        "SELECT id FROM episodes WHERE season_id = ? AND number = ?",
        season_id, number,
    )

    if existing:
        await _db.execute(
            "UPDATE episodes SET file_id = ?, file_unique_id = ?, file_type = ? "
            "WHERE id = ?",
            file_id, file_unique_id, file_type, existing["id"],
        )
        return number, True

    await _db.execute(
        """
        INSERT INTO episodes (season_id, number, file_id, file_unique_id, file_type)
        VALUES (?, ?, ?, ?, ?)
        """,
        season_id, number, file_id, file_unique_id, file_type,
    )
    return number, False


async def get_episodes(season_id: int):
    return await _db.fetch(
        "SELECT * FROM episodes WHERE season_id = ? ORDER BY number", season_id
    )


async def get_episode(episode_id: int):
    return await _db.fetchrow("SELECT * FROM episodes WHERE id = ?", episode_id)


async def get_adjacent_episodes(season_id: int, number: int):
    """(oldingi, keyingi) qismlar; bo'lmasa None."""
    prev_ep = await _db.fetchrow(
        """
        SELECT * FROM episodes
        WHERE season_id = ? AND number < ?
        ORDER BY number DESC LIMIT 1
        """,
        season_id, number,
    )
    next_ep = await _db.fetchrow(
        """
        SELECT * FROM episodes
        WHERE season_id = ? AND number > ?
        ORDER BY number ASC LIMIT 1
        """,
        season_id, number,
    )
    return prev_ep, next_ep


async def delete_episode(season_id: int, number: int) -> bool:
    n = await _db.execute(
        "DELETE FROM episodes WHERE season_id = ? AND number = ?",
        season_id, number,
    )
    return n > 0


# =========================================================
# STATS
# =========================================================

async def get_stats() -> dict:
    async def count(table: str) -> int:
        return await _db.fetchval(f"SELECT COUNT(*) FROM {table}")

    views = await _db.fetchval("SELECT COALESCE(SUM(views), 0) FROM movies")

    return {
        "series": await count("series"),
        "episodes": await count("episodes"),
        "users": await count("users"),
        "movies": await count("movies"),
        "views": int(views or 0),
        "admins": await count("admins"),
    }


async def get_latest_movies(limit: int = 10):
    return await _db.fetch("SELECT * FROM movies ORDER BY id DESC LIMIT ?", limit)


async def get_top_movies(limit: int = 10):
    return await _db.fetch(
        "SELECT * FROM movies ORDER BY views DESC, id DESC LIMIT ?", limit
    )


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


async def add_admin(
    user_id: int,
    username: str = "",
    full_name: str = "",
    added_by: int = 0,
) -> bool:
    if user_id == OWNER_ID:
        return False

    new_id = await _db.fetchval(
        """
        INSERT INTO admins (user_id, username, full_name, added_by)
        VALUES (?, ?, ?, ?)
        ON CONFLICT DO NOTHING
        RETURNING user_id
        """,
        user_id, username, full_name, added_by,
    )
    return new_id is not None


async def remove_admin(user_id: int) -> bool:
    if user_id == OWNER_ID:
        return False
    n = await _db.execute("DELETE FROM admins WHERE user_id = ?", user_id)
    return n > 0


async def get_admin(user_id: int):
    if user_id == OWNER_ID:
        return None
    return await _db.fetchrow("SELECT * FROM admins WHERE user_id = ?", user_id)


async def get_all_admins():
    return await _db.fetch("SELECT * FROM admins ORDER BY added_at DESC")


async def is_admin(user_id: int) -> bool:
    if user_id == OWNER_ID:
        return True
    row = await _db.fetchrow(
        "SELECT user_id FROM admins WHERE user_id = ?", user_id
    )
    return row is not None


async def set_permission(user_id: int, permission: str, value: bool) -> bool:
    if user_id == OWNER_ID or permission not in PERMISSIONS:
        return False

    # permission nomi PERMISSIONS ro'yxatidan tekshirilgan - SQL injection yo'q
    n = await _db.execute(
        f"UPDATE admins SET {permission} = ? WHERE user_id = ?",
        1 if value else 0, user_id,
    )
    return n > 0


async def has_permission(user_id: int, permission: str) -> bool:
    if user_id == OWNER_ID:
        return True
    if permission not in PERMISSIONS:
        return False

    row = await _db.fetchrow(
        f"SELECT {permission} FROM admins WHERE user_id = ?", user_id
    )
    return bool(row[0]) if row else False


# =========================================================
# SETTINGS
# =========================================================

async def get_setting(key: str, default: str = "") -> str:
    value = await _db.fetchval("SELECT value FROM settings WHERE key = ?", key)
    return value if value is not None else default


async def set_setting(key: str, value: str) -> None:
    await _db.execute(
        """
        INSERT INTO settings (key, value) VALUES (?, ?)
        ON CONFLICT (key) DO UPDATE SET value = excluded.value
        """,
        key, value,
    )


async def is_bot_active() -> bool:
    return await get_setting("bot_active", "1") == "1"


async def set_bot_active(active: bool) -> None:
    await set_setting("bot_active", "1" if active else "0")


# =========================================================
# MAJBURIY OBUNA
# =========================================================

async def is_sub_required() -> bool:
    return await get_setting(
        "sub_required", "1" if REQUIRED_CHANNEL else "0"
    ) == "1"


async def set_sub_required(active: bool) -> None:
    await set_setting("sub_required", "1" if active else "0")


async def get_required_channel() -> str:
    return (
        await get_setting("required_channel", "")
        or REQUIRED_CHANNEL
        or ""
    ).strip()


async def set_required_channel(channel: str) -> None:
    await set_setting("required_channel", channel.strip())


# =========================================================
# LOGS
# =========================================================

async def add_log(admin_id: int, action: str, details: str = "") -> None:
    await _db.execute(
        "INSERT INTO logs (admin_id, action, details) VALUES (?, ?, ?)",
        admin_id, action, details,
    )


async def get_logs(limit: int = 20):
    return await _db.fetch("SELECT * FROM logs ORDER BY id DESC LIMIT ?", limit)
