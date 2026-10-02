from aiogram import Router, F
from aiogram.types import Message

router = Router()


@router.message(F.text == "ℹ️ Yordam")
async def help_handler(message: Message):
    await message.answer(
        "ℹ️ <b>Yordam — AniBlast'dan qanday foydalanish mumkin</b>\n\n"
        "<b>📚 Animelar</b>\n"
        "Animeni tanlang → Seasonni tanlang → qism raqamini bosing, "
        "bot o‘sha qismni yuboradi. Qism ostidagi tugmalar bilan "
        "oldingi/keyingi qismga o‘tishingiz mumkin.\n\n"
        "<b>🔎 Anime qidirish</b>\n"
        "Ushbu tugmani bosing, so‘ng anime nomini, kodini yoki janrini "
        "yozing. Bot mos keladigan barcha animelarni ro‘yxat qilib "
        "beradi. Qidiruv faqat shu tugma bosilgandan keyin ishlaydi.\n\n"
        "<b>🔥 Top animelar</b>\n"
        "Foydalanuvchilar tomonidan eng ko‘p ko‘rilgan animelar ro‘yxati.\n\n"
        "<b>🔢 Anime kodi</b>\n"
        "Anime kodini (masalan <code>1001</code>) to‘g‘ridan-to‘g‘ri "
        "botga yuborsangiz, anime darhol yuboriladi.\n\n"
        "<b>Buyruqlar:</b>\n"
        "• <code>/start</code> — botni ishga tushirish\n"
        "• <code>/menu</code> — asosiy menyuni qayta ochish\n"
        "• <code>/anime kod</code> — kod orqali animeni olish, "
        "masalan <code>/anime 1001</code>\n\n"
        "❓ Savol yoki muammo bo‘lsa, bot administratoriga murojaat qiling."
    )
