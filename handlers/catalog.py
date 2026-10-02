from html import escape

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from database import (
    get_all_series,
    get_series,
    get_seasons,
    get_season,
    get_episodes,
    get_episode,
    get_adjacent_episodes,
)
from keyboards.catalog import (
    series_keyboard,
    seasons_keyboard,
    episodes_keyboard,
    episode_nav_keyboard,
)
from utils import safe_edit, send_media

router = Router()

def _series_header(series) -> str:
    """Anime nomi + (bo'lsa) kategoriya va tavsif."""
    text = f"🌀 <b>{escape(series['title'])}</b>"
    if series["category"]:
        text += f"\n🎭 {escape(series['category'])}"
    if series["description"]:
        text += f"\n\n{escape(series['description'])}"
    return text


SERIES_TEXT = "📚 <b>Animelar</b>\n\nKerakli animeni tanlang:"


# =========================================================
# 📚 ANIMELAR  (bosh menyu tugmasi)
# =========================================================

@router.message(F.text == "📚 Animelar")
async def animelar_menu(message: Message, state: FSMContext):
    await state.clear()

    series = await get_all_series()

    if not series:
        await message.answer("Hozircha animelar qo‘shilmagan.")
        return

    await message.answer(
        SERIES_TEXT,
        reply_markup=series_keyboard(series)
    )


@router.callback_query(F.data == "noop")
async def noop(callback: CallbackQuery):
    await callback.answer()


# =========================================================
# ANIMELAR RO'YXATI (sahifalash)
# =========================================================

@router.callback_query(F.data.startswith("serp:"))
async def series_page(callback: CallbackQuery):
    try:
        page = int(callback.data.split(":", 1)[1])
    except ValueError:
        await callback.answer()
        return

    series = await get_all_series()

    if not series:
        await callback.answer("Hozircha animelar yo‘q.", show_alert=True)
        return

    await callback.answer()
    await safe_edit(callback, SERIES_TEXT, series_keyboard(series, page))


# =========================================================
# ANIME -> SEASONLAR
# =========================================================

@router.callback_query(F.data.startswith("ser:"))
async def series_seasons(callback: CallbackQuery):
    try:
        series_id = int(callback.data.split(":", 1)[1])
    except ValueError:
        await callback.answer()
        return

    series = await get_series(series_id)

    if not series:
        await callback.answer("❌ Anime topilmadi.", show_alert=True)
        return

    seasons = await get_seasons(series_id)

    if not seasons:
        await callback.answer(
            "Bu animeda hozircha season yo‘q.",
            show_alert=True
        )
        return

    await callback.answer()
    await safe_edit(
        callback,
        _series_header(series) + "\n\nSeasonni tanlang:",
        seasons_keyboard(seasons)
    )


# =========================================================
# SEASON -> QISM RAQAMLARI
# =========================================================

async def _show_episodes(callback: CallbackQuery, season_id: int, page: int):
    season = await get_season(season_id)

    if not season:
        await callback.answer("❌ Season topilmadi.", show_alert=True)
        return

    episodes = await get_episodes(season_id)

    if not episodes:
        await callback.answer(
            "Bu seasonda hozircha qism yo‘q.",
            show_alert=True
        )
        return

    series = await get_series(season["series_id"])

    await callback.answer()
    await safe_edit(
        callback,
        f"🌀 <b>{escape(series['title'])}</b>\n"
        f"📺 Season {season['number']}\n\n"
        "Qism raqamini tanlang:",
        episodes_keyboard(season, episodes, page)
    )


@router.callback_query(F.data.startswith("sea:"))
async def season_episodes(callback: CallbackQuery):
    parts = callback.data.split(":")

    try:
        season_id = int(parts[1])
        page = int(parts[2]) if len(parts) > 2 else 0
    except (ValueError, IndexError):
        await callback.answer()
        return

    await _show_episodes(callback, season_id, page)


@router.callback_query(F.data.startswith("seap:"))
async def season_episodes_page(callback: CallbackQuery):
    # seap:<season_id>:<page>
    parts = callback.data.split(":")

    try:
        season_id = int(parts[1])
        page = int(parts[2])
    except (ValueError, IndexError):
        await callback.answer()
        return

    await _show_episodes(callback, season_id, page)


# =========================================================
# QISMNI YUBORISH
# =========================================================

@router.callback_query(F.data.startswith("ep:"))
async def send_episode(callback: CallbackQuery):
    try:
        episode_id = int(callback.data.split(":", 1)[1])
    except ValueError:
        await callback.answer()
        return

    episode = await get_episode(episode_id)

    if not episode:
        await callback.answer("❌ Qism topilmadi.", show_alert=True)
        return

    season = await get_season(episode["season_id"])
    series = await get_series(season["series_id"]) if season else None

    if not season or not series:
        await callback.answer("❌ Qism topilmadi.", show_alert=True)
        return

    prev_ep, next_ep = await get_adjacent_episodes(season["id"], episode["number"])

    caption = (
        f"🌀 <b>{escape(series['title'])}</b>\n"
        f"📺 Season {season['number']} · {episode['number']}-qism"
    )

    markup = episode_nav_keyboard(season, prev_ep, next_ep)

    await callback.answer()

    await send_media(
        callback.message,
        episode["file_id"],
        episode["file_type"],
        caption=caption,
        markup=markup,
    )
