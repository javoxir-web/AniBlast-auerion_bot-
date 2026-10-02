"""
Eski database.sqlite3 dagi ma'lumotlarni (file_id'lar bilan) PostgreSQL'ga ko'chiradi.
Video fayllar ko'chirilmaydi - ular Telegram'da qoladi, faqat file_id ko'chadi.

Ishlatish (bir marta):
    DATABASE_URL=postgresql://... python migrate_sqlite_to_postgres.py [database.sqlite3]

Eslatma: file_id lar bot tokeniga bog'liq. Shu BOT_TOKEN bilan ishlashda davom eting.
"""
import asyncio
import os
import sqlite3
import sys

import asyncpg

TABLES = [
    # (jadval, ustunlar)  - tartib FK bo'yicha
    ("users", ["user_id", "username", "full_name", "joined_at", "last_seen"]),
    ("movies", ["id", "code", "title", "genre", "year", "description", "file_id",
                "file_unique_id", "file_type", "section", "views", "created_at"]),
    ("movie_views", ["movie_id", "user_id", "viewed_at"]),
    ("series", ["id", "title", "description", "category", "created_at"]),
    ("seasons", ["id", "series_id", "number"]),
    ("episodes", ["id", "season_id", "number", "file_id", "file_unique_id",
                  "file_type", "created_at"]),
    ("admins", ["user_id", "username", "full_name", "added_by", "added_at",
                "can_add_movie", "can_delete_movie", "can_view_stats",
                "can_broadcast", "can_ban"]),
    ("settings", ["key", "value"]),
    ("logs", ["id", "admin_id", "action", "details", "created_at"]),
]
SERIAL = {"movies", "series", "seasons", "episodes", "logs"}


def _parse_ts(value):
    from datetime import datetime, timezone
    if not value or not isinstance(value, str):
        return value
    try:
        return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


async def main() -> None:
    dsn = os.getenv("DATABASE_URL", "").replace("postgres://", "postgresql://", 1)
    if not dsn:
        sys.exit("DATABASE_URL berilmagan.")

    path = sys.argv[1] if len(sys.argv) > 1 else "database.sqlite3"
    src = sqlite3.connect(path)
    src.row_factory = sqlite3.Row

    # Jadvallar mavjud bo'lishi uchun avval bot'ning init_db() sini ishlatamiz
    os.environ.setdefault("BOT_TOKEN", "migration")
    from database import init_db, close_db
    await init_db()
    await close_db()

    pg = await asyncpg.connect(dsn)
    try:
        for table, wanted in TABLES:
            have = {r[1] for r in src.execute(f"PRAGMA table_info({table})")}
            cols = [c for c in wanted if c in have]
            if not cols:
                continue

            rows = src.execute(f"SELECT {', '.join(cols)} FROM {table}").fetchall()
            ts_cols = [i for i, c in enumerate(cols)
                       if c in ("created_at", "joined_at", "last_seen",
                                "viewed_at", "added_at")]
            ph = ", ".join(f"${i + 1}" for i in range(len(cols)))
            sql = (f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({ph}) "
                   "ON CONFLICT DO NOTHING")

            for row in rows:
                vals = list(row)
                for i in ts_cols:
                    vals[i] = _parse_ts(vals[i])
                await pg.execute(sql, *vals)

            if table in SERIAL and "id" in cols:
                await pg.execute(
                    f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {table}), 1))"
                )
            print(f"{table}: {len(rows)} qator")
    finally:
        await pg.close()
        src.close()


if __name__ == "__main__":
    asyncio.run(main())
