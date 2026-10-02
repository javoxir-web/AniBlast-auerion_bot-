# 🌀 AniBlast — Telegram Anime Bot

Aiogram 3.31.0 asosidagi anime bot. Bot: **@auerion_bot**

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

1. ➕ Yangi anime (nomini yozasiz)
2. Animeni tanlang → ➕ Season qo‘shish (raqam avtomatik: 1, 2, 3...)
3. Seasonni tanlang → ➕ Qism yuklash → videolarni ketma-ket yuboring
   (1-qism, 2-qism... avtomatik raqamlanadi; faylga izoh sifatida raqam yozsangiz, shu raqam beriladi)
4. 🗑 Qismni / Seasonni / Animeni o‘chirish (admin ruxsati kerak)

## 6. Majburiy obunani yoqish/o‘chirish

`/admin` (OWNER) → **📢 Majburiy obuna**:

- 🟢 Yoqish / 🔴 O‘chirish — bir bosishda
- ✏️ Kanalni o‘zgartirish — yangi kanal username’i (`@kanal`)

Yoqilganda bot kanalda **admin** bo‘lishi kerak. Adminlar va OWNER tekshiruvdan o‘tkazib yuboriladi.

## 7. Kanal posti va «✨ Tomosha qilish ✨» tugmasi

`/admin` → **📚 Animelar boshqaruvi** → anime (yoki season) → **📨 Kanalga post**:

1. Postni (rasm/video + matn) o‘zingiz yozib botga yuborasiz.
2. Bot uni kanalga aynan shunday joylaydi va ostiga «✨ Tomosha qilish ✨» tugmasini qo‘shadi.
3. Tugma bosilganda foydalanuvchi botga o‘tadi va anime (seasonlar/qismlar) darhol ochiladi.

Havola ko‘rinishi: `https://t.me/BOT?start=ser_5` (anime), `sea_12` (season), `ep_340` (qism).
`.env` da `BOT_USERNAME` va (kerak bo‘lsa) `POST_CHANNEL=@kanal` bo‘lishi kerak; bot kanalda **admin** bo‘lsin.
Majburiy obuna yoqilgan bo‘lsa, havola obunadan keyin ham saqlanib qoladi.

## 8. Boshqa admin funksiyalari

📊 Statistika · 📺 Animelar ro‘yxati · 📣 Reklama · 👥 Adminlar/huquqlar · 🤖 Bot ON/OFF · 📋 Loglar

## Papka

```text
bot.py · config.py · database.py · middlewares.py · utils.py
handlers/  start.py anime.py catalog.py catalog_admin.py help.py admin.py
keyboards/ user.py admin.py catalog.py
```