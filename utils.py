import logging
import re
from typing import Optional

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, Message

logger = logging.getLogger(__name__)


async def is_subscribed(bot: Bot, channel: str, user_id: int) -> bool:
    """Foydalanuvchi kanal a'zosimi yoki yo'qligini tekshiradi."""
    if not channel:
        return True

    try:
        member = await bot.get_chat_member(chat_id=channel, user_id=user_id)

        if member.status in {"member", "administrator", "creator"}:
            return True

        if member.status == "restricted":
            return bool(getattr(member, "is_member", False))

        return False  # left / kicked

    except Exception as e:
        logger.warning("Obunani tekshirishda xato (%s): %s: %s", channel, type(e).__name__, e)
        return False


def normalize_channel(raw: str) -> Optional[str]:
    """@kanal, kanal yoki t.me/kanal ko'rinishini '@kanal' ga keltiradi."""
    raw = (raw or "").strip()

    m = re.fullmatch(r"(?:https?://)?(?:t\.me|telegram\.me)/([A-Za-z][A-Za-z0-9_]{4,31})/?", raw)
    if m:
        return "@" + m.group(1)

    m = re.fullmatch(r"@?([A-Za-z][A-Za-z0-9_]{4,31})", raw)
    if m:
        return "@" + m.group(1)

    return None


async def safe_edit(callback: CallbackQuery, text: str, markup=None) -> None:
    """
    Xabarni tahrirlaydi. Tahrirlab bo'lmasa (masalan xabar video bo'lsa),
    yangi xabar sifatida yuboradi.
    """
    try:
        await callback.message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest as e:
        if "not modified" in str(e).lower():
            return
        await callback.message.answer(text, reply_markup=markup)


async def send_media(
    message: Message,
    file_id: str,
    file_type: str,
    caption: str = "",
    markup=None,
) -> bool:
    """
    Bazada saqlangan Telegram `file_id` orqali videoni/documentni yuboradi.

    Fayl Render'dan o'qilmaydi va yuklanmaydi - Telegram o'zining serveridan
    jo'natadi. Muvaffaqiyatli bo'lsa True qaytaradi.

    Eslatma: file_id aynan SHU bot tokeniga bog'liq. Token almashtirilsa yoki
    fayl Telegram'dan o'chirilgan bo'lsa, Telegram xato qaytaradi - bu yerda
    ushlanadi va foydalanuvchiga tushunarli xabar beriladi.
    """
    try:
        if file_type == "document":
            await message.answer_document(
                file_id, caption=caption, reply_markup=markup
            )
        else:
            await message.answer_video(
                file_id,
                caption=caption,
                reply_markup=markup,
                supports_streaming=True,
            )
        return True

    except TelegramBadRequest as e:
        logger.error("file_id yuborilmadi (%s): %s", file_type, e)
        await message.answer(
            "⚠️ Bu faylni hozir yuborib bo‘lmadi. "
            "Admin faylni qayta yuklashi kerak.",
            reply_markup=markup,
        )
        return False
