from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from database import (
    get_movie,
    get_movie_by_id,
    search_movies,
    search_series,
    increment_views,
    get_top_movies,
)
from keyboards.user import anime_actions, anime_results
from keyboards.catalog import search_results_keyboard

router = Router()


class SearchAnime(StatesGroup):
    query = State()


async def send_anime(message: Message, anime, user_id: int):
    views = increment_views(anime["id"], user_id)

    caption = (
        f"🌀 <b>{anime['title']}</b>\n\n"
        f"🔢 Kod: <code>{anime['code']}</code>\n"
        f"🎭 Janr: {anime['genre'] or 'Noma’lum'}\n"
        f"📅 Yil: {anime['year'] or 'Noma’lum'}\n"
        f"👁 Ko‘rishlar: {views}\n\n"
        f"{anime['description'] or ''}"
    ).strip()

    if anime["file_type"] == "document":
        await message.answer_document(
            anime["file_id"],
            caption=caption,
            reply_markup=anime_actions(anime["id"]),
        )
    else:
        await message.answer_video(
            anime["file_id"],
            caption=caption,
            reply_markup=anime_actions(anime["id"]),
            supports_streaming=True,
        )


@router.callback_query(F.data.startswith("anime:"))
async def anime_callback(callback: CallbackQuery):
    try:
        anime_id = int(callback.data.split(":", 1)[1])
    except ValueError:
        await callback.answer("Noto‘g‘ri anime.")
        return

    anime = get_movie_by_id(anime_id)

    if not anime:
        await callback.answer("❌ Anime topilmadi.", show_alert=True)
        return

    await callback.answer()
    await send_anime(callback.message, anime, callback.from_user.id)


@router.message(Command("anime"))
async def anime_command(message: Message):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Masalan: <code>/anime 12345</code>")
        return

    anime = get_movie(parts[1])
    if not anime:
        await message.answer("❌ Bunday kodli anime topilmadi.")
        return

    await send_anime(message, anime, message.from_user.id)


@router.message(F.text == "🔥 Top animelar")
async def top_handler(message: Message, state: FSMContext):
    await state.clear()

    items = get_top_movies()
    if not items:
        await message.answer("Hozircha anime qo‘shilmagan.")
        return

    await message.answer(
        "🔥 <b>Eng ko‘p ko‘rilgan animelar:</b>",
        reply_markup=anime_results(items),
    )


@router.message(F.text == "🔎 Anime qidirish")
async def search_prompt(message: Message, state: FSMContext):
    await state.set_state(SearchAnime.query)
    await message.answer(
        "🔎 <b>Anime qidirish</b>\n\n"
        "Anime nomini, kod raqamini yoki janrini yozib yuboring — "
        "men mos keladigan barcha animelarni ro‘yxat qilib beraman. "
        "Nomni to‘liq yozish shart emas, bir necha harfini yozsangiz "
        "ham qidiruv ishlaydi.\n\n"
        "<b>Masalan:</b>\n"
        "• Nomi bo‘yicha: <code>Naruto</code>\n"
        "• Kodi bo‘yicha: <code>1001</code>\n"
        "• Janri bo‘yicha: <code>Action</code>\n\n"
        "✍️ Endi qidiruv so‘zingizni yuboring:"
    )


async def do_search(message: Message, query: str):
    if not query:
        await message.answer("🔎 Qidiruv so‘zini kiriting.")
        return

    items = search_movies(query)
    series = search_series(query)
    if not items and not series:
        await message.answer(
            "❌ Hech narsa topilmadi. Boshqa nom, kod yoki janr bilan "
            "qayta urinib ko‘ring."
        )
        return

    await message.answer(
        f"🔎 <b>Natijalar:</b> {len(items) + len(series)} ta",
        reply_markup=search_results_keyboard(series, items),
    )


# Anime kodi to'g'ridan-to'g'ri yuborilganda ishlaydi (faqat "qidirish"
# rejimida bo'lmasa - aks holda qidiruv ustuvor bo'ladi).
@router.message(StateFilter(None), F.text.regexp(r"^\s*[A-Za-z0-9_-]+\s*$"))
async def anime_code_handler(message: Message):
    anime = get_movie(message.text)
    if not anime:
        return
    await send_anime(message, anime, message.from_user.id)


# "🔎 Anime qidirish" tugmasi bosilgandan keyingi har qanday matn -
# qidiruv so'rovi sifatida qabul qilinadi.
@router.message(SearchAnime.query, F.text, ~F.text.startswith("/"))
async def search_query_handler(message: Message):
    await do_search(message, message.text.strip())
