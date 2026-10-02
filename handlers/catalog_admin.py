from html import escape

from aiogram import Router, F
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from database import (
    is_admin,
    has_permission,
    add_log,
    add_series,
    get_all_series,
    get_series,
    delete_series,
    add_season,
    get_seasons,
    get_season,
    delete_season,
    add_episode,
    delete_episode,
    get_episodes,
)
from keyboards.catalog import (
    admin_series_list_keyboard,
    admin_series_keyboard,
    admin_season_keyboard,
    admin_upload_keyboard,
    admin_confirm_keyboard,
)
from utils import safe_edit

router = Router()

ADD = "can_add_movie"
DELETE = "can_delete_movie"


class NewSeries(StatesGroup):
    title = State()
    category = State()
    description = State()


class UploadEpisodes(StatesGroup):
    files = State()


class DeleteEpisode(StatesGroup):
    number = State()


# =========================================================
# YORDAMCHI FUNKSIYALAR
# =========================================================

def _list_text() -> str:
    return (
        "📚 <b>Animelar boshqaruvi</b>\n\n"
        "Animeni tanlang yoki yangisini qo‘shing:"
    )


def _series_text(series, seasons) -> str:
    total = sum(s["ep_count"] for s in seasons)

    return (
        f"🌀 <b>{escape(series['title'])}</b>\n\n"
        f"📺 Seasonlar: {len(seasons)}\n"
        f"🎞 Qismlar: {total}"
    )


def _season_text(series, season, episodes) -> str:
    if episodes:
        numbers = ", ".join(str(e["number"]) for e in episodes)
    else:
        numbers = "hozircha yo‘q"

    return (
        f"🌀 <b>{escape(series['title'])}</b>\n"
        f"📺 Season {season['number']}\n\n"
        f"🎞 Qismlar ({len(episodes)}): {numbers}"
    )


async def _allowed(callback: CallbackQuery, permission: str = "") -> bool:
    """Admin ekanini (va kerak bo'lsa ruxsatini) tekshiradi."""
    user_id = callback.from_user.id

    if not await is_admin(user_id):
        await callback.answer("⛔ Siz admin emassiz.", show_alert=True)
        return False

    if permission and not await has_permission(user_id, permission):
        await callback.answer(
            "⛔ Sizda bu amal uchun ruxsat yo‘q.",
            show_alert=True
        )
        return False

    return True


async def _show_series_panel(callback: CallbackQuery, series_id: int):
    series = await get_series(series_id)

    if not series:
        await callback.answer("❌ Anime topilmadi.", show_alert=True)
        return

    seasons = await get_seasons(series_id)

    await safe_edit(
        callback,
        _series_text(series, seasons),
        admin_series_keyboard(series, seasons)
    )


async def _show_season_panel(callback: CallbackQuery, season_id: int):
    season = await get_season(season_id)

    if not season:
        await callback.answer("❌ Season topilmadi.", show_alert=True)
        return

    series = await get_series(season["series_id"])
    episodes = await get_episodes(season_id)

    await safe_edit(
        callback,
        _season_text(series, season, episodes),
        admin_season_keyboard(season)
    )


# =========================================================
# PANELNI OCHISH
# =========================================================

@router.message(F.text == "📚 Animelar boshqaruvi")
async def catalog_panel(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return

    await state.clear()

    await message.answer(
        _list_text(),
        reply_markup=admin_series_list_keyboard(await get_all_series())
    )


@router.callback_query(F.data == "ca_list")
async def catalog_list(callback: CallbackQuery, state: FSMContext):
    if not await _allowed(callback):
        return

    await state.clear()
    await callback.answer()

    await safe_edit(
        callback,
        _list_text(),
        admin_series_list_keyboard(await get_all_series())
    )


# =========================================================
# YANGI ANIME
# =========================================================

@router.callback_query(F.data == "ca_new")
async def new_series_start(callback: CallbackQuery, state: FSMContext):
    if not await _allowed(callback, ADD):
        return

    await state.set_state(NewSeries.title)
    await callback.answer()

    await callback.message.answer(
        "🌀 Yangi anime nomini yuboring.\n"
        "Masalan: <code>Jujutsu Kaisen</code>\n\n"
        "Bekor qilish: /cancel"
    )


@router.message(NewSeries.title, F.text, ~F.text.startswith("/"))
async def new_series_title(message: Message, state: FSMContext):
    if not await has_permission(message.from_user.id, ADD):
        await state.clear()
        return

    title = (message.text or "").strip()

    if not title or len(title) > 100:
        await message.answer(
            "❌ Nom bo‘sh bo‘lmasligi va 100 belgidan oshmasligi kerak."
        )
        return

    await state.update_data(title=title)
    await state.set_state(NewSeries.category)

    await message.answer(
        "🎭 Kategoriya/janrni yuboring (masalan: <code>Action, Fantasy</code>).\n"
        "O‘tkazib yuborish: <code>-</code>"
    )


@router.message(NewSeries.category, F.text, ~F.text.startswith("/"))
async def new_series_category(message: Message, state: FSMContext):
    category = (message.text or "").strip()

    if len(category) > 100:
        await message.answer("❌ Kategoriya 100 belgidan oshmasligi kerak.")
        return

    await state.update_data(category="" if category == "-" else category)
    await state.set_state(NewSeries.description)

    await message.answer(
        "📝 Anime tavsifini yuboring.\nO‘tkazib yuborish: <code>-</code>"
    )


@router.message(NewSeries.description, F.text, ~F.text.startswith("/"))
async def new_series_finish(message: Message, state: FSMContext):
    if not await has_permission(message.from_user.id, ADD):
        await state.clear()
        return

    description = (message.text or "").strip()

    if len(description) > 800:
        await message.answer("❌ Tavsif 800 belgidan oshmasligi kerak.")
        return

    data = await state.get_data()
    title = data.get("title", "")
    category = data.get("category", "")

    series_id = await add_series(
        title,
        description="" if description == "-" else description,
        category=category,
    )

    await state.clear()

    if series_id is None:
        await message.answer(
            "❌ Bunday nomli anime allaqachon bor. "
            "Qaytadan «➕ Yangi anime» ni bosing."
        )
        return

    await add_log(
        message.from_user.id,
        "ADD_SERIES",
        f"Anime qo‘shildi: {title}"
    )

    series = await get_series(series_id)

    await message.answer(
        "✅ Anime qo‘shildi!\n\n"
        + _series_text(series, []),
        reply_markup=admin_series_keyboard(series, [])
    )


# =========================================================
# ANIME PANELI / SEASON QO'SHISH
# =========================================================

@router.callback_query(F.data.startswith("ca_s:"))
async def series_panel(callback: CallbackQuery, state: FSMContext):
    if not await _allowed(callback):
        return

    await state.clear()
    await callback.answer()

    await _show_series_panel(callback, int(callback.data.split(":")[1]))


@router.callback_query(F.data.startswith("ca_addse:"))
async def add_season_handler(callback: CallbackQuery):
    if not await _allowed(callback, ADD):
        return

    series_id = int(callback.data.split(":")[1])
    series = await get_series(series_id)

    if not series:
        await callback.answer("❌ Anime topilmadi.", show_alert=True)
        return

    _, number = await add_season(series_id)

    await add_log(
        callback.from_user.id,
        "ADD_SEASON",
        f"{series['title']}: Season {number}"
    )

    await callback.answer(f"✅ Season {number} qo‘shildi.")
    await _show_series_panel(callback, series_id)


# =========================================================
# SEASON PANELI
# =========================================================

@router.callback_query(F.data.startswith("ca_se:"))
async def season_panel(callback: CallbackQuery, state: FSMContext):
    if not await _allowed(callback):
        return

    await state.clear()
    await callback.answer()

    await _show_season_panel(callback, int(callback.data.split(":")[1]))


# =========================================================
# QISM YUKLASH
# =========================================================

@router.callback_query(F.data.startswith("ca_up:"))
async def upload_start(callback: CallbackQuery, state: FSMContext):
    if not await _allowed(callback, ADD):
        return

    season_id = int(callback.data.split(":")[1])
    season = await get_season(season_id)

    if not season:
        await callback.answer("❌ Season topilmadi.", show_alert=True)
        return

    series = await get_series(season["series_id"])

    await state.set_state(UploadEpisodes.files)
    await state.update_data(season_id=season_id)
    await callback.answer()

    await callback.message.answer(
        f"🎞 <b>{escape(series['title'])}</b> — Season {season['number']}\n\n"
        "Qismlarni video yoki document ko‘rinishida <b>ketma-ket</b> "
        "yuboring. Har biri keyingi raqam bilan saqlanadi "
        "(1-qism, 2-qism, ...).\n\n"
        "💡 Muayyan raqam berish uchun faylga izoh (caption) sifatida "
        "faqat raqam yozing, masalan <code>5</code>. Shu raqamli qism "
        "bor bo‘lsa, fayli almashtiriladi.\n\n"
        "Tugagach «✅ Tugatish» ni bosing. Bekor qilish: /cancel",
        reply_markup=admin_upload_keyboard(season_id)
    )


async def _save_episode(
    message: Message,
    state: FSMContext,
    file_id: str,
    file_type: str,
    file_unique_id: str = "",
):
    if not await has_permission(message.from_user.id, ADD):
        await state.clear()
        await message.answer("⛔ Sizda bu amal uchun ruxsat yo‘q.")
        return

    data = await state.get_data()
    season_id = data.get("season_id")

    season = await get_season(season_id) if season_id else None

    if not season:
        await state.clear()
        await message.answer("❌ Season topilmadi. Qaytadan boshlang.")
        return

    caption = (message.caption or "").strip()
    number = int(caption) if caption.isdigit() and 0 < int(caption) < 100000 else None

    number, replaced = await add_episode(
        season_id, file_id, file_type, number, file_unique_id=file_unique_id
    )

    series = await get_series(season["series_id"])

    await add_log(
        message.from_user.id,
        "ADD_EPISODE",
        f"{series['title']}: Season {season['number']}, {number}-qism"
    )

    await message.answer(
        f"{'♻️ Almashtirildi' if replaced else '✅ Saqlandi'}: "
        f"Season {season['number']} · <b>{number}-qism</b>",
        reply_markup=admin_upload_keyboard(season_id)
    )


@router.message(UploadEpisodes.files, F.video)
async def upload_video(message: Message, state: FSMContext):
    await _save_episode(
        message, state, message.video.file_id, "video",
        message.video.file_unique_id,
    )


@router.message(UploadEpisodes.files, F.document)
async def upload_document(message: Message, state: FSMContext):
    await _save_episode(
        message, state, message.document.file_id, "document",
        message.document.file_unique_id,
    )


@router.message(UploadEpisodes.files, F.text, ~F.text.startswith("/"))
async def upload_wrong(message: Message):
    # Menyu tugmalari bu handlerdan oldin ishlaydi; bu yerga faqat oddiy matn keladi
    await message.answer(
        "❌ Video yoki document yuboring.\n"
        "Tugatish uchun «✅ Tugatish» tugmasini bosing."
    )


@router.callback_query(F.data.startswith("ca_done:"))
async def upload_done(callback: CallbackQuery, state: FSMContext):
    if not await _allowed(callback):
        return

    await state.clear()
    await callback.answer("✅ Tayyor.")

    season_id = int(callback.data.split(":")[1])
    season = await get_season(season_id)

    if not season:
        return

    series = await get_series(season["series_id"])
    episodes = await get_episodes(season_id)

    await callback.message.answer(
        _season_text(series, season, episodes),
        reply_markup=admin_season_keyboard(season)
    )


# =========================================================
# QISMNI O'CHIRISH
# =========================================================

@router.callback_query(F.data.startswith("ca_delep:"))
async def delete_episode_start(callback: CallbackQuery, state: FSMContext):
    if not await _allowed(callback, DELETE):
        return

    season_id = int(callback.data.split(":")[1])

    if not await get_season(season_id):
        await callback.answer("❌ Season topilmadi.", show_alert=True)
        return

    await state.set_state(DeleteEpisode.number)
    await state.update_data(season_id=season_id)
    await callback.answer()

    await callback.message.answer(
        "🗑 O‘chiriladigan qism raqamini yuboring.\n"
        "Masalan: <code>5</code>\n\n"
        "Bekor qilish: /cancel"
    )


@router.message(DeleteEpisode.number, F.text, ~F.text.startswith("/"))
async def delete_episode_finish(message: Message, state: FSMContext):
    if not await has_permission(message.from_user.id, DELETE):
        await state.clear()
        return

    text = (message.text or "").strip()

    if not text.isdigit():
        await message.answer("❌ Faqat raqam yuboring.")
        return

    data = await state.get_data()
    season_id = data.get("season_id")
    season = await get_season(season_id) if season_id else None

    await state.clear()

    if not season:
        await message.answer("❌ Season topilmadi.")
        return

    number = int(text)
    series = await get_series(season["series_id"])

    if await delete_episode(season_id, number):
        await add_log(
            message.from_user.id,
            "DELETE_EPISODE",
            f"{series['title']}: Season {season['number']}, {number}-qism"
        )
        result = f"✅ {number}-qism o‘chirildi."
    else:
        result = f"❌ {number}-qism topilmadi."

    await message.answer(
        result + "\n\n" + _season_text(series, season, await get_episodes(season_id)),
        reply_markup=admin_season_keyboard(season)
    )


# =========================================================
# SEASON / ANIME O'CHIRISH (tasdiqlash bilan)
# =========================================================

@router.callback_query(F.data.startswith("ca_delse:"))
async def delete_season_ask(callback: CallbackQuery):
    if not await _allowed(callback, DELETE):
        return

    season_id = int(callback.data.split(":")[1])
    season = await get_season(season_id)

    if not season:
        await callback.answer("❌ Season topilmadi.", show_alert=True)
        return

    await callback.answer()
    await safe_edit(
        callback,
        f"⚠️ Season {season['number']} va undagi <b>barcha qismlar</b> "
        "o‘chiriladi. Davom etamizmi?",
        admin_confirm_keyboard(f"ca_delse_yes:{season_id}", f"ca_se:{season_id}")
    )


@router.callback_query(F.data.startswith("ca_delse_yes:"))
async def delete_season_yes(callback: CallbackQuery):
    if not await _allowed(callback, DELETE):
        return

    season_id = int(callback.data.split(":")[1])
    season = await get_season(season_id)

    if not season:
        await callback.answer("❌ Season topilmadi.", show_alert=True)
        return

    series_id = season["series_id"]
    series = await get_series(series_id)

    await delete_season(season_id)

    await add_log(
        callback.from_user.id,
        "DELETE_SEASON",
        f"{series['title']}: Season {season['number']}"
    )

    await callback.answer("✅ Season o‘chirildi.")
    await _show_series_panel(callback, series_id)


@router.callback_query(F.data.startswith("ca_dels:"))
async def delete_series_ask(callback: CallbackQuery):
    if not await _allowed(callback, DELETE):
        return

    series_id = int(callback.data.split(":")[1])
    series = await get_series(series_id)

    if not series:
        await callback.answer("❌ Anime topilmadi.", show_alert=True)
        return

    await callback.answer()
    await safe_edit(
        callback,
        f"⚠️ <b>{escape(series['title'])}</b> va uning <b>barcha seasonlari "
        "hamda qismlari</b> o‘chiriladi. Davom etamizmi?",
        admin_confirm_keyboard(f"ca_dels_yes:{series_id}", f"ca_s:{series_id}")
    )


@router.callback_query(F.data.startswith("ca_dels_yes:"))
async def delete_series_yes(callback: CallbackQuery):
    if not await _allowed(callback, DELETE):
        return

    series_id = int(callback.data.split(":")[1])
    series = await get_series(series_id)

    if not series:
        await callback.answer("❌ Anime topilmadi.", show_alert=True)
        return

    await delete_series(series_id)

    await add_log(
        callback.from_user.id,
        "DELETE_SERIES",
        f"Anime o‘chirildi: {series['title']}"
    )

    await callback.answer("✅ Anime o‘chirildi.")
    await safe_edit(
        callback,
        _list_text(),
        admin_series_list_keyboard(await get_all_series())
    )
