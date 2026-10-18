import os
from dotenv import load_dotenv

OWNER_ID = 5247846699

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

# Admin "📨 Kanalga post" yuboradigan kanal (@kanal yoki -100... ID).
# Bo'sh qoldirilsa ANIME_CHANNEL ishlatiladi.
POST_CHANNEL = os.getenv("POST_CHANNEL", "").strip() or ANIME_CHANNEL

BOT_NAME = "AniBlast"

# Start xabaridagi rasm: Telegram file_id yoki https:// rasm URL manzili.
# Bo'sh qoldirilsa, rasmsiz (faqat matn) yuboriladi.
START_PHOTO = os.getenv("START_PHOTO", "").strip()

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN .env faylida ko'rsatilmagan.")

DB_PATH = "database.sqlite3"
