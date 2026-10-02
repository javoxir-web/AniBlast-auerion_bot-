from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder


def _channel_url(channel: str) -> str:
    channel = (channel or "").strip()
    if channel.startswith("http://") or channel.startswith("https://"):
        return channel
    return f"https://t.me/{channel.lstrip('@')}"


def main_menu():
    builder = ReplyKeyboardBuilder()
    builder.button(text="📚 Animelar")
    builder.button(text="🔎 Anime qidirish")
    builder.button(text="🔥 Top animelar")
    builder.button(text="ℹ️ Yordam")
    builder.adjust(1, 2, 1)
    return builder.as_markup(resize_keyboard=True)


def subscribe_keyboard(channel: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📢 Kanalga obuna bo‘lish",
            url=_channel_url(channel)
        )],
        [InlineKeyboardButton(
            text="✅ Obunani tekshirish",
            callback_data="check_subscription"
        )]
    ])


def channel_inline_keyboard(channel: str):
    # Kanal ko'rsatilmagan bo'lsa tugma chiqarilmaydi
    if not (channel or "").strip():
        return None

    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📺 Anime Kanalga o‘tish",
            url=_channel_url(channel)
        )]
    ])


def anime_results(items):
    rows = []
    for item in items:
        rows.append([
            InlineKeyboardButton(
                text=f"🌀 {item['title']} | #{item['code']}",
                callback_data=f"anime:{item['id']}"
            )
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def anime_actions(anime_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="🔄 Animeni qayta yuborish",
            callback_data=f"anime:{anime_id}"
        )]
    ])
