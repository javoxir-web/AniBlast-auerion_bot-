from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest

from config import OWNER_ID

from database import (
    add_movie,
    delete_movie,
    get_movie,
    get_stats,
    get_latest_movies,
    get_all_user_ids,

    is_admin,
    has_permission,

    add_admin,
    remove_admin,
    get_admin,
    get_all_admins,

    set_permission,

    is_bot_active,
    set_bot_active,

    add_log,
    get_logs,

    is_sub_required,
    set_sub_required,
    get_required_channel,
    set_required_channel,
)

from keyboards.admin import (
    admin_menu,
    owner_menu,
    admins_keyboard,
    permission_keyboard,
    bot_status_keyboard,
    subscription_keyboard,
)

from keyboards.user import main_menu
from utils import normalize_channel


router = Router()


# =========================================================
# STATES
# =========================================================

class AddMovie(StatesGroup):
    code = State()
    title = State()
    genre = State()
    year = State()
    description = State()
    file = State()


class DeleteMovie(StatesGroup):
    code = State()


class Broadcast(StatesGroup):
    message = State()


class AddAdmin(StatesGroup):
    user_id = State()


class RemoveAdmin(StatesGroup):
    user_id = State()


class SetChannel(StatesGroup):
    channel = State()


# =========================================================
# HELPERS
# =========================================================

def is_owner(user_id: int) -> bool:
    return user_id == OWNER_ID


def panel_keyboard(user_id: int):

    if is_owner(user_id):
        return owner_menu()

    return admin_menu()


async def no_permission(message: Message):
    await message.answer(
        "⛔ Sizda bu amal uchun ruxsat yo‘q."
    )


# =========================================================
# ADMIN COMMAND
# =========================================================

@router.message(Command("admin"))
async def admin_command(
    message: Message,
    state: FSMContext
):

    user_id = message.from_user.id

    if not await is_admin(user_id):
        await message.answer(
            "⛔ Siz admin emassiz."
        )
        return

    await state.clear()

    if is_owner(user_id):

        await message.answer(
            "👑 <b>OWNER PANEL</b>\n\n"
            "To‘liq boshqaruv huquqi sizda.",
            reply_markup=owner_menu()
        )

    else:

        await message.answer(
            "🛠 <b>ADMIN PANEL</b>\n\n"
            "Sizga berilgan huquqlardan foydalanishingiz mumkin.",
            reply_markup=admin_menu()
        )


# =========================================================
# CANCEL
# =========================================================

@router.message(Command("cancel"))
async def cancel_handler(
    message: Message,
    state: FSMContext
):

    if not await is_admin(
        message.from_user.id
    ):
        return

    await state.clear()

    await message.answer(
        "❌ Bekor qilindi.",
        reply_markup=panel_keyboard(
            message.from_user.id
        )
    )


# =========================================================
# ADD MOVIE
# =========================================================

@router.message(F.text == "➕ Anime qo‘shish")
async def add_movie_start(
    message: Message,
    state: FSMContext
):

    user_id = message.from_user.id

    if not await has_permission(user_id, "can_add_movie"):
        await no_permission(message)
        return

    await state.clear()
    await state.set_state(AddMovie.code)

    await message.answer(
        "1/6 🔢 Anime kodini yuboring.\n"
        "Masalan: <code>12345</code>"
    )


@router.message(AddMovie.code)
async def add_code(
    message: Message,
    state: FSMContext
):

    code = (message.text or "").strip()

    if not code or len(code) > 50:
        await message.answer(
            "❌ Kod noto‘g‘ri. Qayta yuboring."
        )
        return

    if await get_movie(code):

        await message.answer(
            "❌ Bu kod allaqachon mavjud.\n"
            "Boshqa kod kiriting."
        )
        return

    await state.update_data(code=code)
    await state.set_state(AddMovie.title)

    await message.answer(
        "2/6 🌀 Anime nomini yuboring."
    )


@router.message(AddMovie.title)
async def add_title(
    message: Message,
    state: FSMContext
):

    title = (message.text or "").strip()

    if not title:
        await message.answer(
            "❌ Anime nomini kiriting."
        )
        return

    await state.update_data(title=title)
    await state.set_state(AddMovie.genre)

    await message.answer(
        "3/6 🎭 Janrini yuboring.\n"
        "Masalan: Action, Isekai"
    )


@router.message(AddMovie.genre)
async def add_genre(
    message: Message,
    state: FSMContext
):

    await state.update_data(
        genre=(message.text or "").strip()
    )

    await state.set_state(AddMovie.year)

    await message.answer(
        "4/6 📅 Yilini yuboring.\n"
        "Masalan: 2026"
    )


@router.message(AddMovie.year)
async def add_year(
    message: Message,
    state: FSMContext
):

    year = (message.text or "").strip()

    await state.update_data(
        year=year
    )

    await state.set_state(
        AddMovie.description
    )

    await message.answer(
        "5/6 📝 Anime haqida qisqa ma’lumot yuboring.\n"
        "Bo‘sh qoldirish uchun <code>-</code> yuboring."
    )


@router.message(AddMovie.description)
async def add_description(
    message: Message,
    state: FSMContext
):

    description = (
        message.text or ""
    ).strip()

    if description == "-":
        description = ""

    await state.update_data(
        description=description
    )

    await state.set_state(
        AddMovie.file
    )

    await message.answer(
        "6/6 🎞 Endi anime faylini (qismini) yuboring.\n"
        "Video yoki document yuborishingiz mumkin."
    )


# =========================================================
# SAVE VIDEO
# =========================================================

@router.message(AddMovie.file, F.video)
async def add_video(
    message: Message,
    state: FSMContext
):

    data = await state.get_data()

    ok = await add_movie(
        code=data["code"],
        title=data["title"],
        genre=data["genre"],
        year=data["year"],
        description=data["description"],
        file_id=message.video.file_id,
        file_unique_id=message.video.file_unique_id,
        file_type="video"
    )

    await state.clear()

    if ok:

        await add_log(
            message.from_user.id,
            "ADD_MOVIE",
            f"Anime qo‘shildi: {data['code']} - {data['title']}"
        )

        await message.answer(
            "✅ <b>Anime qo‘shildi!</b>\n\n"
            f"🌀 {data['title']}\n"
            f"🔢 Kod: <code>{data['code']}</code>",
            reply_markup=panel_keyboard(
                message.from_user.id
            )
        )

    else:

        await message.answer(
            "❌ Anime qo‘shilmadi.\n"
            "Kod allaqachon mavjud bo‘lishi mumkin.",
            reply_markup=panel_keyboard(
                message.from_user.id
            )
        )


# =========================================================
# SAVE DOCUMENT
# =========================================================

@router.message(AddMovie.file, F.document)
async def add_document(
    message: Message,
    state: FSMContext
):

    data = await state.get_data()

    ok = await add_movie(
        code=data["code"],
        title=data["title"],
        genre=data["genre"],
        year=data["year"],
        description=data["description"],
        file_id=message.document.file_id,
        file_unique_id=message.document.file_unique_id,
        file_type="document"
    )

    await state.clear()

    if ok:

        await add_log(
            message.from_user.id,
            "ADD_MOVIE",
            f"Anime qo‘shildi: {data['code']} - {data['title']}"
        )

        await message.answer(
            "✅ <b>Anime qo‘shildi!</b>\n\n"
            f"🌀 {data['title']}\n"
            f"🔢 Kod: <code>{data['code']}</code>",
            reply_markup=panel_keyboard(
                message.from_user.id
            )
        )

    else:

        await message.answer(
            "❌ Anime qo‘shilmadi.",
            reply_markup=panel_keyboard(
                message.from_user.id
            )
        )


@router.message(AddMovie.file)
async def add_wrong_file(message: Message):

    await message.answer(
        "❌ Video yoki document yuboring."
    )


# =========================================================
# DELETE MOVIE
# =========================================================

@router.message(F.text == "❌ Anime o‘chirish")
async def delete_movie_start(
    message: Message,
    state: FSMContext
):

    user_id = message.from_user.id

    if not await has_permission(
        user_id,
        "can_delete_movie"
    ):
        await no_permission(message)
        return

    await state.clear()
    await state.set_state(
        DeleteMovie.code
    )

    await message.answer(
        "🗑 O‘chiriladigan anime kodini yuboring."
    )


@router.message(DeleteMovie.code)
async def delete_movie_finish(
    message: Message,
    state: FSMContext
):

    code = (message.text or "").strip()

    ok = await delete_movie(code)

    await state.clear()

    if ok:

        await add_log(
            message.from_user.id,
            "DELETE_MOVIE",
            f"Anime o‘chirildi: {code}"
        )

        text = "✅ Anime o‘chirildi."

    else:

        text = "❌ Bunday kodli anime topilmadi."

    await message.answer(
        text,
        reply_markup=panel_keyboard(
            message.from_user.id
        )
    )


# =========================================================
# STATS
# =========================================================

@router.message(F.text == "📊 Statistika")
async def stats_handler(
    message: Message
):

    user_id = message.from_user.id

    if not await has_permission(
        user_id,
        "can_view_stats"
    ):
        await no_permission(message)
        return

    stats = await get_stats()

    await message.answer(
        "📊 <b>Statistika</b>\n\n"
        f"👤 Foydalanuvchilar: "
        f"<b>{stats['users']}</b>\n"
        f"📚 Animelar (katalog): "
        f"<b>{stats['series']}</b>\n"
        f"🎞 Katalog qismlari: "
        f"<b>{stats['episodes']}</b>\n"
        f"🌀 Kodli animelar: "
        f"<b>{stats['movies']}</b>\n"
        f"👁 Ko‘rishlar: "
        f"<b>{stats['views']}</b>\n"
        f"🛠 Adminlar: "
        f"<b>{stats['admins']}</b>"
    )


# =========================================================
# MOVIE LIST
# =========================================================

@router.message(F.text == "📺 Animelar ro‘yxati")
async def movies_list_handler(
    message: Message
):

    if not await is_admin(
        message.from_user.id
    ):
        return

    movies = await get_latest_movies(20)

    if not movies:

        await message.answer(
            "Hozircha anime yo‘q."
        )
        return

    lines = [
        "📺 <b>Animelar:</b>\n"
    ]

    for movie in movies:

        lines.append(
            f"• <code>{movie['code']}</code> — "
            f"{movie['title']} "
            f"(👁 {movie['views']})"
        )

    await message.answer(
        "\n".join(lines)
    )


# =========================================================
# BROADCAST
# =========================================================

@router.message(F.text == "📣 Reklama yuborish")
async def broadcast_start(
    message: Message,
    state: FSMContext
):

    user_id = message.from_user.id

    if not await has_permission(
        user_id,
        "can_broadcast"
    ):
        await no_permission(message)
        return

    await state.set_state(
        Broadcast.message
    )

    await message.answer(
        "📣 Reklama xabarini yuboring.\n\n"
        "Matn, rasm yoki video yuborishingiz mumkin.\n\n"
        "Bekor qilish: /cancel"
    )


@router.message(Broadcast.message)
async def broadcast_handler(
    message: Message,
    state: FSMContext,
    bot: Bot
):

    user_id = message.from_user.id

    if not await has_permission(
        user_id,
        "can_broadcast"
    ):
        await state.clear()
        await no_permission(message)
        return

    users = await get_all_user_ids()

    sent = 0
    failed = 0

    for target_id in users:

        try:

            await bot.copy_message(
                chat_id=target_id,
                from_chat_id=message.chat.id,
                message_id=message.message_id
            )

            sent += 1

        except Exception:
            failed += 1

    await state.clear()

    await add_log(
        user_id,
        "BROADCAST",
        f"sent={sent}, failed={failed}"
    )

    await message.answer(
        "📣 <b>Reklama tugadi.</b>\n\n"
        f"✅ Yuborildi: {sent}\n"
        f"❌ Xato: {failed}",
        reply_markup=panel_keyboard(
            user_id
        )
    )


# =========================================================
# BACK HOME
# =========================================================

@router.message(F.text == "⬅️ Asosiy menyu")
async def back_home(
    message: Message,
    state: FSMContext
):

    if not await is_admin(
        message.from_user.id
    ):
        return

    await state.clear()

    await message.answer(
        "🏠 Asosiy menyu",
        reply_markup=main_menu()
    )


# =========================================================
# OWNER: ADMIN LIST
# =========================================================

@router.message(F.text == "👥 Adminlar")
async def admin_list(
    message: Message
):

    if not is_owner(
        message.from_user.id
    ):
        await no_permission(message)
        return

    admins = await get_all_admins()

    if not admins:

        await message.answer(
            "👥 Hozircha oddiy adminlar yo‘q."
        )
        return

    lines = [
        "👥 <b>Adminlar ro‘yxati</b>\n"
    ]

    for admin in admins:

        name = (
            admin["full_name"]
            or admin["username"]
            or "Noma’lum"
        )

        lines.append(
            f"👤 <b>{name}</b>\n"
            f"🆔 <code>{admin['user_id']}</code>"
        )

    await message.answer(
        "\n\n".join(lines),
        reply_markup=admins_keyboard(admins)
    )


# =========================================================
# OWNER: ADD ADMIN
# =========================================================

@router.message(F.text == "➕ Admin qo‘shish")
async def add_admin_start(
    message: Message,
    state: FSMContext
):

    if not is_owner(
        message.from_user.id
    ):
        await no_permission(message)
        return

    await state.clear()
    await state.set_state(
        AddAdmin.user_id
    )

    await message.answer(
        "➕ <b>Admin qo‘shish</b>\n\n"
        "Admin qilmoqchi bo‘lgan foydalanuvchining "
        "Telegram ID raqamini yuboring."
    )


@router.message(AddAdmin.user_id)
async def add_admin_finish(
    message: Message,
    state: FSMContext
):

    if not is_owner(
        message.from_user.id
    ):
        await state.clear()
        return

    text = (message.text or "").strip()

    if not text.isdigit():

        await message.answer(
            "❌ ID faqat raqamlardan iborat bo‘lishi kerak."
        )
        return

    user_id = int(text)

    if user_id == OWNER_ID:

        await message.answer(
            "👑 Bu foydalanuvchi allaqachon OWNER."
        )
        return

    ok = await add_admin(
        user_id=user_id,
        added_by=message.from_user.id
    )

    await state.clear()

    if ok:

        await add_log(
            message.from_user.id,
            "ADD_ADMIN",
            f"Admin qo‘shildi: {user_id}"
        )

        await message.answer(
            f"✅ <b>Admin qo‘shildi!</b>\n\n"
            f"🆔 <code>{user_id}</code>\n\n"
            "🔐 Hozircha unga hech qanday "
            "maxsus permission berilmagan.",
            reply_markup=owner_menu()
        )

    else:

        await message.answer(
            "❌ Bu foydalanuvchi allaqachon admin.",
            reply_markup=owner_menu()
        )


# =========================================================
# OWNER: REMOVE ADMIN
# =========================================================

@router.message(F.text == "❌ Admin o‘chirish")
async def remove_admin_start(
    message: Message,
    state: FSMContext
):

    if not is_owner(
        message.from_user.id
    ):
        await no_permission(message)
        return

    await state.clear()
    await state.set_state(
        RemoveAdmin.user_id
    )

    await message.answer(
        "❌ O‘chiriladigan adminning Telegram ID sini yuboring."
    )


@router.message(RemoveAdmin.user_id)
async def remove_admin_finish(
    message: Message,
    state: FSMContext
):

    if not is_owner(
        message.from_user.id
    ):
        await state.clear()
        return

    text = (message.text or "").strip()

    if not text.isdigit():

        await message.answer(
            "❌ ID noto‘g‘ri."
        )
        return

    user_id = int(text)

    if user_id == OWNER_ID:

        await message.answer(
            "⛔ OWNER'ni o‘chirib bo‘lmaydi."
        )
        return

    ok = await remove_admin(user_id)

    await state.clear()

    if ok:

        await add_log(
            message.from_user.id,
            "REMOVE_ADMIN",
            f"Admin o‘chirildi: {user_id}"
        )

        await message.answer(
            "✅ Admin o‘chirildi.",
            reply_markup=owner_menu()
        )

    else:

        await message.answer(
            "❌ Bunday admin topilmadi.",
            reply_markup=owner_menu()
        )


# =========================================================
# ADMIN INFO / PERMISSIONS
# =========================================================

@router.callback_query(
    F.data.startswith("admininfo:")
)
async def admin_info(
    callback: CallbackQuery
):

    if not is_owner(
        callback.from_user.id
    ):
        await callback.answer(
            "⛔ Faqat OWNER.",
            show_alert=True
        )
        return

    user_id = int(
        callback.data.split(":", 1)[1]
    )

    admin = await get_admin(user_id)

    if not admin:

        await callback.answer(
            "Admin topilmadi.",
            show_alert=True
        )
        return

    name = (
        admin["full_name"]
        or admin["username"]
        or "Noma’lum"
    )

    await callback.message.edit_text(
        "🔐 <b>Admin huquqlari</b>\n\n"
        f"👤 {name}\n"
        f"🆔 <code>{user_id}</code>\n\n"
        "Kerakli huquqni bosing:"
    )

    await callback.message.edit_reply_markup(
        reply_markup=permission_keyboard(
            user_id,
            admin
        )
    )

    await callback.answer()


# =========================================================
# PERMISSION TOGGLE
# =========================================================

@router.callback_query(
    F.data.startswith("permission:")
)
async def permission_toggle(
    callback: CallbackQuery
):

    if not is_owner(
        callback.from_user.id
    ):
        await callback.answer(
            "⛔ Faqat OWNER.",
            show_alert=True
        )
        return

    parts = callback.data.split(":")

    user_id = int(parts[1])
    permission = parts[2]

    admin = await get_admin(user_id)

    if not admin:

        await callback.answer(
            "Admin topilmadi.",
            show_alert=True
        )
        return

    current = bool(
        admin[permission]
    )

    new_value = not current

    await set_permission(
        user_id,
        permission,
        new_value
    )

    await add_log(
        callback.from_user.id,
        "PERMISSION",
        f"{user_id}: {permission}={new_value}"
    )

    admin = await get_admin(user_id)

    await callback.message.edit_reply_markup(
        reply_markup=permission_keyboard(
            user_id,
            admin
        )
    )

    await callback.answer(
        "✅ Yoqildi."
        if new_value
        else "❌ O‘chirildi."
    )


# =========================================================
# ADMIN LIST CALLBACK
# =========================================================

@router.callback_query(
    F.data == "adminlist"
)
async def adminlist_callback(
    callback: CallbackQuery
):

    if not is_owner(
        callback.from_user.id
    ):
        await callback.answer(
            "⛔ Faqat OWNER.",
            show_alert=True
        )
        return

    admins = await get_all_admins()

    if not admins:

        await callback.message.edit_text(
            "👥 Hozircha adminlar yo‘q."
        )

        await callback.answer()
        return

    await callback.message.edit_text(
        "👥 <b>Adminlar</b>\n\n"
        "Adminni tanlang:"
    )

    await callback.message.edit_reply_markup(
        reply_markup=admins_keyboard(admins)
    )

    await callback.answer()


# =========================================================
# BOT STATUS
# =========================================================

@router.message(F.text == "🤖 Bot ON/OFF")
async def bot_status(
    message: Message
):

    if not is_owner(
        message.from_user.id
    ):
        await no_permission(message)
        return

    active = await is_bot_active()

    await message.answer(
        "🤖 <b>Bot holati</b>\n\n"
        f"Joriy holat: "
        f"{'🟢 ON' if active else '🔴 OFF'}",
        reply_markup=bot_status_keyboard(active)
    )


@router.callback_query(
    F.data == "bot_on"
)
async def bot_on(
    callback: CallbackQuery
):

    if not is_owner(
        callback.from_user.id
    ):
        await callback.answer(
            "⛔ Faqat OWNER.",
            show_alert=True
        )
        return

    await set_bot_active(True)

    await add_log(
        callback.from_user.id,
        "BOT_STATUS",
        "Bot ON qilindi"
    )

    await callback.message.edit_reply_markup(
        reply_markup=bot_status_keyboard(True)
    )

    await callback.answer(
        "🟢 Bot ON qilindi."
    )


@router.callback_query(
    F.data == "bot_off"
)
async def bot_off(
    callback: CallbackQuery
):

    if not is_owner(
        callback.from_user.id
    ):
        await callback.answer(
            "⛔ Faqat OWNER.",
            show_alert=True
        )
        return

    await set_bot_active(False)

    await add_log(
        callback.from_user.id,
        "BOT_STATUS",
        "Bot OFF qilindi"
    )

    await callback.message.edit_reply_markup(
        reply_markup=bot_status_keyboard(False)
    )

    await callback.answer(
        "🔴 Bot OFF qilindi."
    )


@router.callback_query(
    F.data == "botstatus"
)
async def botstatus(
    callback: CallbackQuery
):

    active = await is_bot_active()

    await callback.answer(
        f"Bot: {'ON 🟢' if active else 'OFF 🔴'}"
    )


# =========================================================
# LOGS
# =========================================================

@router.message(F.text == "📋 Loglar")
async def logs_handler(
    message: Message
):

    if not is_owner(
        message.from_user.id
    ):
        await no_permission(message)
        return

    logs = await get_logs(20)

    if not logs:

        await message.answer(
            "📋 Hozircha loglar yo‘q."
        )
        return

    lines = [
        "📋 <b>Oxirgi 20 ta amal:</b>\n"
    ]

    for log in logs:

        lines.append(
            f"#{log['id']} "
            f"👤 <code>{log['admin_id']}</code>\n"
            f"⚙️ {log['action']}\n"
            f"📝 {log['details'] or '-'}\n"
            f"🕐 {log['created_at']}"
        )

    await message.answer(
        "\n\n".join(lines)
    )


# =========================================================
# OWNER: MAJBURIY OBUNA (ON/OFF + KANAL)
# =========================================================

async def _sub_text() -> str:
    active = await is_sub_required()
    channel = await get_required_channel()

    return (
        "📢 <b>Majburiy obuna</b>\n\n"
        f"Holat: {'🟢 YOQILGAN' if active else '🔴 O‘CHIRILGAN'}\n"
        f"Kanal: {channel or 'ko‘rsatilmagan'}\n\n"
        "Yoqilgan bo‘lsa, foydalanuvchilar kanalga obuna bo‘lmaguncha "
        "botdan foydalana olmaydi. O‘chirilsa, hamma erkin foydalanadi.\n\n"
        "ℹ️ Adminlar obuna tekshiruvidan o‘tkazib yuboriladi."
    )


async def _refresh_sub_panel(callback: CallbackQuery) -> None:
    try:
        await callback.message.edit_text(
            await _sub_text(),
            reply_markup=subscription_keyboard(
                await is_sub_required(),
                await get_required_channel()
            )
        )
    except TelegramBadRequest:
        # "message is not modified" - o'zgarish yo'q
        pass


@router.message(F.text == "📢 Majburiy obuna")
async def sub_menu(
    message: Message,
    state: FSMContext
):

    if not is_owner(message.from_user.id):
        await no_permission(message)
        return

    await state.clear()

    await message.answer(
        await _sub_text(),
        reply_markup=subscription_keyboard(
            await is_sub_required(),
            await get_required_channel()
        )
    )


@router.callback_query(F.data == "sub_on")
async def sub_on(callback: CallbackQuery):

    if not is_owner(callback.from_user.id):
        await callback.answer("⛔ Faqat OWNER.", show_alert=True)
        return

    if not await get_required_channel():
        await callback.answer(
            "Avval «✏️ Kanalni o‘zgartirish» orqali kanalni kiriting.",
            show_alert=True
        )
        return

    await set_sub_required(True)

    await add_log(
        callback.from_user.id,
        "SUBSCRIPTION",
        "Majburiy obuna YOQILDI"
    )

    await _refresh_sub_panel(callback)
    await callback.answer("🟢 Majburiy obuna yoqildi.")


@router.callback_query(F.data == "sub_off")
async def sub_off(callback: CallbackQuery):

    if not is_owner(callback.from_user.id):
        await callback.answer("⛔ Faqat OWNER.", show_alert=True)
        return

    await set_sub_required(False)

    await add_log(
        callback.from_user.id,
        "SUBSCRIPTION",
        "Majburiy obuna O‘CHIRILDI"
    )

    await _refresh_sub_panel(callback)
    await callback.answer("🔴 Majburiy obuna o‘chirildi.")


@router.callback_query(F.data == "sub_status")
async def sub_status(callback: CallbackQuery):

    await callback.answer(
        "Majburiy obuna: "
        f"{'YOQILGAN 🟢' if await is_sub_required() else 'O‘CHIRILGAN 🔴'}"
    )


@router.callback_query(F.data == "sub_channel")
async def sub_channel_start(
    callback: CallbackQuery,
    state: FSMContext
):

    if not is_owner(callback.from_user.id):
        await callback.answer("⛔ Faqat OWNER.", show_alert=True)
        return

    await state.set_state(SetChannel.channel)

    await callback.message.answer(
        "✏️ Kanal username’ini yuboring.\n"
        "Masalan: <code>@kanal_nomi</code> yoki <code>t.me/kanal_nomi</code>\n\n"
        "⚠️ Bot shu kanalda <b>admin</b> bo‘lishi kerak.\n"
        "Bekor qilish: /cancel"
    )

    await callback.answer()


@router.message(SetChannel.channel)
async def sub_channel_finish(
    message: Message,
    state: FSMContext,
    bot: Bot
):

    if not is_owner(message.from_user.id):
        await state.clear()
        return

    channel = normalize_channel(message.text or "")

    if not channel:
        await message.answer(
            "❌ Noto‘g‘ri format. Ochiq kanal username’ini yuboring.\n"
            "Masalan: <code>@kanal_nomi</code>"
        )
        return

    try:
        await bot.get_chat(channel)
    except Exception:
        await message.answer(
            "❌ Bunday kanal topilmadi. Username’ni tekshirib, qayta yuboring."
        )
        return

    bot_is_admin = False

    try:
        me = await bot.get_me()
        member = await bot.get_chat_member(channel, me.id)
        bot_is_admin = member.status in {"administrator", "creator"}
    except Exception:
        pass

    await set_required_channel(channel)
    await state.clear()

    await add_log(
        message.from_user.id,
        "SUBSCRIPTION",
        f"Kanal o‘zgartirildi: {channel}"
    )

    warning = (
        ""
        if bot_is_admin
        else "\n\n⚠️ <b>Diqqat:</b> bot bu kanalda admin emas. "
             "Botni kanalga admin qilmaguncha obuna tekshiruvi ishlamaydi "
             "va foydalanuvchilar botga kira olmaydi."
    )

    await message.answer(
        f"✅ Kanal saqlandi: {channel}{warning}",
        reply_markup=owner_menu()
    )

    await message.answer(
        await _sub_text(),
        reply_markup=subscription_keyboard(
            await is_sub_required(),
            await get_required_channel()
        )
    )
