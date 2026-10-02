from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder


# =========================================================
# ADMIN PANEL
# =========================================================

def admin_menu():
    builder = ReplyKeyboardBuilder()

    builder.button(text="➕ Anime qo‘shish")
    builder.button(text="❌ Anime o‘chirish")
    builder.button(text="📊 Statistika")
    builder.button(text="📺 Animelar ro‘yxati")
    builder.button(text="📣 Reklama yuborish")
    builder.button(text="📚 Animelar boshqaruvi")
    builder.button(text="⬅️ Asosiy menyu")

    builder.adjust(2, 2, 2, 1)

    return builder.as_markup(
        resize_keyboard=True
    )


# =========================================================
# OWNER PANEL
# =========================================================

def owner_menu():
    builder = ReplyKeyboardBuilder()

    builder.button(text="➕ Anime qo‘shish")
    builder.button(text="❌ Anime o‘chirish")
    builder.button(text="📊 Statistika")
    builder.button(text="📺 Animelar ro‘yxati")
    builder.button(text="📣 Reklama yuborish")
    builder.button(text="📚 Animelar boshqaruvi")

    builder.button(text="👥 Adminlar")
    builder.button(text="➕ Admin qo‘shish")
    builder.button(text="❌ Admin o‘chirish")
    builder.button(text="🔐 Admin huquqlari")

    builder.button(text="🤖 Bot ON/OFF")
    builder.button(text="📢 Majburiy obuna")
    builder.button(text="📋 Loglar")

    builder.button(text="⬅️ Asosiy menyu")

    builder.adjust(
        2,
        2,
        2,
        2,
        2,
        2,
        1,
        1
    )

    return builder.as_markup(
        resize_keyboard=True
    )


# =========================================================
# ADMIN LIST
# =========================================================

def admins_keyboard(admins):

    rows = []

    for admin in admins:

        name = (
            admin["full_name"]
            or admin["username"]
            or str(admin["user_id"])
        )

        rows.append([
            InlineKeyboardButton(
                text=f"👤 {name}",
                callback_data=f"admininfo:{admin['user_id']}"
            )
        ])

    return InlineKeyboardMarkup(
        inline_keyboard=rows
    )


# =========================================================
# PERMISSIONS
# =========================================================

PERMISSION_NAMES = {
    "can_add_movie": "➕ Anime qo‘shish",
    "can_delete_movie": "❌ Anime o‘chirish",
    "can_view_stats": "📊 Statistika",
    "can_broadcast": "📣 Reklama",
    "can_ban": "🚫 Ban",
}


def permission_keyboard(
    user_id: int,
    admin
):

    rows = []

    for permission, label in PERMISSION_NAMES.items():

        enabled = bool(admin[permission])

        icon = "✅" if enabled else "❌"

        rows.append([
            InlineKeyboardButton(
                text=f"{icon} {label}",
                callback_data=(
                    f"permission:{user_id}:{permission}"
                )
            )
        ])

    rows.append([
        InlineKeyboardButton(
            text="⬅️ Orqaga",
            callback_data="adminlist"
        )
    ])

    return InlineKeyboardMarkup(
        inline_keyboard=rows
    )


# =========================================================
# ADMIN ACTIONS
# =========================================================

def admin_actions_keyboard(user_id: int):

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔐 Huquqlar",
                    callback_data=f"admininfo:{user_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Adminni o‘chirish",
                    callback_data=f"removeadmin:{user_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Orqaga",
                    callback_data="adminlist"
                )
            ],
        ]
    )


# =========================================================
# BOT ON / OFF
# =========================================================

def bot_status_keyboard(active: bool):

    status = "🟢 ON" if active else "🔴 OFF"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"Holat: {status}",
                    callback_data="botstatus"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🟢 ON qilish",
                    callback_data="bot_on"
                ),
                InlineKeyboardButton(
                    text="🔴 OFF qilish",
                    callback_data="bot_off"
                )
            ]
        ]
    )


# =========================================================
# MAJBURIY OBUNA (SUBSCRIPTION)
# =========================================================

def subscription_keyboard(active: bool, channel: str = ""):

    status = "🟢 YOQILGAN" if active else "🔴 O‘CHIRILGAN"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"Holat: {status}",
                    callback_data="sub_status"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🟢 Yoqish",
                    callback_data="sub_on"
                ),
                InlineKeyboardButton(
                    text="🔴 O‘chirish",
                    callback_data="sub_off"
                )
            ],
            [
                InlineKeyboardButton(
                    text="✏️ Kanalni o‘zgartirish",
                    callback_data="sub_channel"
                )
            ],
        ]
    )
