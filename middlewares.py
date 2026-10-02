from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from database import (
    add_user,
    get_required_channel,
    is_admin,
    is_sub_required,
)
from keyboards.user import subscribe_keyboard
from utils import is_subscribed, PENDING_START

SUBSCRIBE_TEXT = (
    "🔐 <b>Botdan foydalanish uchun kanalga obuna bo‘ling.</b>\n\n"
    "1️⃣ Kanalga kiring\n"
    "2️⃣ Obuna bo‘ling\n"
    "3️⃣ «✅ Obunani tekshirish» tugmasini bosing"
)

class AccessMiddleware(BaseMiddleware):
    """
    Har bir foydalanuvchi harakatidan oldin ishlaydi:
    1) foydalanuvchini bazaga yozadi,
    2) majburiy obuna YOQILGAN bo'lsa va a'zo bo'lmasa to'xtatadi.
    Majburiy obuna admin paneldan (📢 Majburiy obuna) yoqiladi/o'chiriladi.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")

        if user is None or user.is_bot:
            return await handler(event, data)

        message = event if isinstance(event, Message) else getattr(event, "message", None)
        private = message is not None and message.chat.type == "private"

        if private:
            add_user(user.id, user.username, user.full_name)

        # Adminlar va OWNER hech qachon bloklanmaydi
        if is_admin(user.id):
            return await handler(event, data)

        if is_sub_required():
            channel = get_required_channel()

            if channel:
                # "Obunani tekshirish" tugmasini o'zining handleri hal qiladi
                if isinstance(event, CallbackQuery) and event.data == "check_subscription":
                    return await handler(event, data)

                if not await is_subscribed(data["bot"], channel, user.id):
                    # /start <parametr> bo'lsa, obunadan keyin ochish uchun eslab qolamiz
                    if isinstance(event, Message) and event.text:
                        parts = event.text.split(maxsplit=1)
                        if parts[0].split("@")[0] == "/start" and len(parts) > 1:
                            PENDING_START[user.id] = parts[1].strip()
                    await self._deny(event, SUBSCRIBE_TEXT, subscribe_keyboard(channel))
                    return None

        return await handler(event, data)

    @staticmethod
    async def _deny(event: TelegramObject, text: str, markup=None) -> None:
        if isinstance(event, CallbackQuery):
            await event.answer("⛔ Avval shartlarni bajaring.", show_alert=True)
            if event.message is not None:
                await event.message.answer(text, reply_markup=markup)
        elif isinstance(event, Message):
            await event.answer(text, reply_markup=markup)
