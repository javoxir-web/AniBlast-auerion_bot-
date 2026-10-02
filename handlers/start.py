from html import escape

from aiogram import Router, F
from aiogram.filters import Command, CommandStart, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from config import ANIME_CHANNEL, START_PHOTO
from database import (
    get_required_channel,
    is_sub_required,
    get_series,
    get_seasons,
    get_season,
    get_episodes,
    get_episode,
    get_adjacent_episodes,
)
from keyboards.user import main_menu, channel_inline_keyboard
from keyboards.catalog import (
    seasons_keyboard,
    episodes_keyboard,
    episode_nav_keyboard,
)
from utils import is_subscribed, PENDING_START

router = Router()


async def show_start(message: Message):
    caption = (
        "🌀 <b>AniBlast</b> ⚡\n\n"
        "Xush kelibsiz! Sevimli animelaringizni tez va oson toping.\n\n"
        "🔢 Anime kodini yuboring va darhol tomosha qiling.\n"
        "✨ Yangi animelar muntazam qo‘shiladi."
    )

    # Kanal tugmasi: ANIME_CHANNEL, bo'lmasa majburiy obuna kanali
    channel = ANIME_CHANNEL or get_required_channel()
    markup = channel_inline_keyboard(channel)

    if START_PHOTO:
        await message.answer_photo(
            START_PHOTO,
            caption=caption,
            reply_markup=markup,
        )
    else:
        await message.answer(
            caption,
            reply_markup=markup,
        )

    await message.answer(
        "👇 Quyidagi menyudan foydalaning:",
        reply_markup=main_menu(),
    )


# =========================================================
# DEEP LINK:  t.me/BOT?start=ser_5 | sea_12 | ep_340
# (kanal postidagi «Tomosha qilish» tugmasi shu havolaga olib keladi)
# =========================================================

async def open_payload(message: Message, payload: str) -> bool:
    """Deep link parametrini ochadi. Muvaffaqiyatli bo'lsa True."""
    kind, _, raw_id = (payload or "").partition("_")

    if not raw_id.isdigit():
        return False

    obj_id = int(raw_id)

    # ---- anime: seasonlar ro'yxati (bitta season bo'lsa — to'g'ridan qismlar)
    if kind == "ser":
        series = get_series(obj_id)
        if not series:
            await message.answer("❌ Anime topilmadi yoki o‘chirilgan.")
            return True

        seasons = get_seasons(obj_id)
        if not seasons:
            await message.answer("Bu animeda hozircha season yo‘q.")
            return True

        if len(seasons) == 1:
            return await open_payload(message, f"sea_{seasons[0]['id']}")

        await message.answer(
            f"🌀 <b>{escape(series['title'])}</b>\n\nSeasonni tanlang:",
            reply_markup=seasons_keyboard(seasons),
        )
        return True

    # ---- season: qism raqamlari
    if kind == "sea":
        season = get_season(obj_id)
        series = get_series(season["series_id"]) if season else None
        if not season or not series:
            await message.answer("❌ Season topilmadi yoki o‘chirilgan.")
            return True

        episodes = get_episodes(obj_id)
        if not episodes:
            await message.answer("Bu seasonda hozircha qism yo‘q.")
            return True

        await message.answer(
            f"🌀 <b>{escape(series['title'])}</b>\n"
            f"📺 Season {season['number']}\n\n"
            "Qism raqamini tanlang:",
            reply_markup=episodes_keyboard(season, episodes, 0),
        )
        return True

    # ---- bitta qism
    if kind == "ep":
        episode = get_episode(obj_id)
        season = get_season(episode["season_id"]) if episode else None
        series = get_series(season["series_id"]) if season else None
        if not episode or not season or not series:
            await message.answer("❌ Qism topilmadi yoki o‘chirilgan.")
            return True

        prev_ep, next_ep = get_adjacent_episodes(season["id"], episode["number"])
        caption = (
            f"🌀 <b>{escape(series['title'])}</b>\n"
            f"📺 Season {season['number']} · {episode['number']}-qism"
        )
        markup = episode_nav_keyboard(season, prev_ep, next_ep)

        if episode["file_type"] == "document":
            await message.answer_document(
                episode["file_id"], caption=caption, reply_markup=markup
            )
        else:
            await message.answer_video(
                episode["file_id"],
                caption=caption,
                reply_markup=markup,
                supports_streaming=True,
            )
        return True

    return False


# Obuna / bot holati tekshiruvi AccessMiddleware (middlewares.py) da bajariladi.
# Deep link handleri oddiy /start dan OLDIN turishi shart.
@router.message(CommandStart(deep_link=True))
async def start_deep_link(message: Message, state: FSMContext, command: CommandObject):
    await state.clear()

    if await open_payload(message, command.args or ""):
        # Reply menyu ham chiqib turishi uchun (yangi foydalanuvchilar uchun qulay)
        await message.answer("👇 Menyu:", reply_markup=main_menu())
        return

    await show_start(message)


@router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext):
    await state.clear()
    await show_start(message)


@router.callback_query(F.data == "check_subscription")
async def check_subscription(callback: CallbackQuery, bot):
    channel = get_required_channel()

    subscribed = (
        not is_sub_required()
        or not channel
        or await is_subscribed(bot, channel, callback.from_user.id)
    )

    if subscribed:
        await callback.answer(
            "✅ Obuna tasdiqlandi!",
            show_alert=True
        )

        try:
            await callback.message.delete()
        except Exception:
            pass

        pending = PENDING_START.pop(callback.from_user.id, None)

        if pending and await open_payload(callback.message, pending):
            await callback.message.answer("👇 Menyu:", reply_markup=main_menu())
        else:
            await show_start(callback.message)

    else:
        await callback.answer(
            "❌ Obuna aniqlanmadi.\n"
            "Avval kanalga obuna bo‘ling.",
            show_alert=True
        )


@router.message(Command("menu"))
async def menu_handler(message: Message, state: FSMContext):
    await state.clear()
    await show_start(message)
