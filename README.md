# 🌀 AniBlast — Telegram Anime Bot

Aiogram 3.31.0 asosidagi anime bot. Bot: **@auerion_bot**

## 0. Storage arxitekturasi

```text
TELEGRAM    = video fayllarning asosiy storage'i
DATABASE    = anime metadata + Telegram file_id (+ file_unique_id)
RENDER      = faqat bot kodi va database connection
RENDER DISK = video saqlash uchun ISHLATILMAYDI
```

- Admin video yuborganda bot `file_id` ni oladi va bazaga yozadi; fayl yuklab olinmaydi, diskka yozilmaydi.
- Foydalanuvchiga yuborishda bazadagi `file_id` bilan `answer_video/answer_document` chaqiriladi (`utils.send_media`).
- **Production'da `DATABASE_URL` (PostgreSQL) majburiy.** `DATABASE_URL` bo‘sh bo‘lsa SQLite ishlaydi, lekin Render fayl tizimi vaqtinchalik — redeploy'da baza yo‘qoladi.
- `file_id` aynan shu bot tokeniga bog‘liq. Tokenni almashtirsangiz eski `file_id`lar ishlamaydi.
- Eski SQLite'dan ko‘chirish: `DATABASE_URL=... python migrate_sqlite_to_postgres.py database.sqlite3`
- Deploy: `render.yaml` (worker + Postgres). Web Service kerak bo‘lsa `PORT` env beriladi — bot health-check serverini o‘zi ochadi.

## 1. O‘rnatish

Python 3.10+ kerak.

```bash
pip install -r requirements.txt
```

## 2. `.env`

`.env.example` dan nusxa olib `.env` qiling va to‘ldiring (`BOT_TOKEN`, `REQUIRED_CHANNEL`, ...).

## 3. Ishga tushirish

```bash
python bot.py
```

Bot birinchi ishga tushganda Telegramdagi nomini **AniBlast** qilib qo‘yadi.

## 4. Anime qo‘shish

`/admin` → **➕ Anime qo‘shish**: kod → nomi → janr → yil → tavsif → video/document.

Foydalanuvchi anime kodini yuborsa (masalan `1001`) yoki `/anime 1001` yozsa, bot animeni beradi.
Menyu: 🔎 Anime qidirish · 🔥 Top animelar · ℹ️ Yordam.

## 5. Animelar katalogi (Anime → Season → Qism)

Foydalanuvchi: **📚 Animelar** → anime → Season → qism raqami → qism yuboriladi
(ostida ⬅️ oldingi / keyingi ➡️ tugmalari bor).

Admin: `/admin` → **📚 Animelar boshqaruvi**:

1. ➕ Yangi anime (nomi → kategoriya → tavsif; `-` bilan o‘tkazib yuboriladi)
2. Animeni tanlang → ➕ Season qo‘shish (raqam avtomatik: 1, 2, 3...)
3. Seasonni tanlang → ➕ Qism yuklash → videolarni ketma-ket yuboring
   (1-qism, 2-qism... avtomatik raqamlanadi; faylga izoh sifatida raqam yozsangiz, shu raqam beriladi)
4. 🗑 Qismni / Seasonni / Animeni o‘chirish (admin ruxsati kerak)

## 6. Majburiy obunani yoqish/o‘chirish

`/admin` (OWNER) → **📢 Majburiy obuna**:

- 🟢 Yoqish / 🔴 O‘chirish — bir bosishda
- ✏️ Kanalni o‘zgartirish — yangi kanal username’i (`@kanal`)

Yoqilganda bot kanalda **admin** bo‘lishi kerak. Adminlar va OWNER tekshiruvdan o‘tkazib yuboriladi.

## 7. Boshqa admin funksiyalari

📊 Statistika · 📺 Animelar ro‘yxati · 📣 Reklama · 👥 Adminlar/huquqlar · 🤖 Bot ON/OFF · 📋 Loglar

## Papka

```text
bot.py · config.py · database.py · middlewares.py · utils.py
handlers/  start.py anime.py catalog.py catalog_admin.py help.py admin.py
keyboards/ user.py admin.py catalog.py
```
