from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from config import ANIME_CHANNEL, START_PHOTO
from database import get_required_channel, is_sub_required
from keyboards.user import main_menu, channel_inline_keyboard
from utils import is_subscribed

router = Router()


async def show_start(message: Message):
    caption = (
        "🌀 <b>AniBlast</b> ⚡\n\n"
        "Xush kelibsiz! Sevimli animelaringizni tez va oson toping.\n\n"
        "🔢 Anime kodini yuboring va darhol tomosha qiling.\n"
        "✨ Yangi animelar muntazam qo‘shiladi."
    )

    # Kanal tugmasi: ANIME_CHANNEL, bo'lmasa majburiy obuna kanali
    channel = ANIME_CHANNEL or await get_required_channel()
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


# Obuna / bot holati tekshiruvi AccessMiddleware (middlewares.py) da bajariladi.
@router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext):
    await state.clear()
    await show_start(message)


@router.callback_query(F.data == "check_subscription")
async def check_subscription(callback: CallbackQuery, bot):
    channel = await get_required_channel()

    subscribed = (
        not await is_sub_required()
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
