import os
from dotenv import load_dotenv

OWNER_ID = 6294145053

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = {
    int(x.strip())
    for x in os.getenv("ADMIN_IDS", "").split(",")
    if x.strip().isdigit()
}
REQUIRED_CHANNEL = os.getenv("REQUIRED_CHANNEL", "").strip()
BOT_USERNAME = os.getenv("BOT_USERNAME", "").strip().lstrip("@")

# Start ekranidagi "📺 Anime Kanalga o'tish" tugmasi shu kanalga olib boradi.
# Eski MOVIE_CHANNEL nomi ham ishlaydi. Bo'sh qoldirilsa, majburiy obuna kanali ishlatiladi.
ANIME_CHANNEL = (
    os.getenv("ANIME_CHANNEL", "").strip()
    or os.getenv("MOVIE_CHANNEL", "").strip()
    or REQUIRED_CHANNEL
)

BOT_NAME = "AniBlast"

# Start xabaridagi rasm: Telegram file_id yoki https:// rasm URL manzili.
# Bo'sh qoldirilsa, rasmsiz (faqat matn) yuboriladi.
START_PHOTO = os.getenv("START_PHOTO", "").strip()

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN .env faylida ko'rsatilmagan.")

# --- Database ---
# PRODUCTION (Render): DATABASE_URL = PostgreSQL connection string (persistent).
# Bo'sh qoldirilsa, lokal SQLite (DB_PATH) ishlatiladi - Render'da fayl redeploy'da YO'QOLADI.
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"):]

DB_PATH = os.getenv("DB_PATH", "database.sqlite3")

# Render Web Service uchun health-check porti (Background Worker'da kerak emas).
PORT = int(os.getenv("PORT", "0") or 0)
