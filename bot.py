import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, BotCommandScopeAllGroupChats

from aiohttp import web

from config import BOT_TOKEN, BOT_NAME, PORT
from database import init_db, close_db
from middlewares import AccessMiddleware
from handlers.start import router as start_router
from handlers.anime import router as anime_router
from handlers.catalog import router as catalog_router
from handlers.catalog_admin import router as catalog_admin_router
from handlers.help import router as help_router
from handlers.admin import router as admin_router


async def set_commands(bot: Bot) -> None:
    commands = [
        BotCommand(command="start", description="Botni ishga tushirish"),
        BotCommand(command="anime", description="Anime kodini ochish"),
        BotCommand(command="menu", description="Asosiy menyu"),
        BotCommand(command="admin", description="Admin panel"),
    ]

    await bot.set_my_commands(commands)

    group_commands = [
        BotCommand(command="start", description="Botni ishga tushirish"),
        BotCommand(command="anime", description="Anime kodini ochish"),
        BotCommand(command="menu", description="Asosiy menyu"),
    ]
    await bot.set_my_commands(
        group_commands,
        scope=BotCommandScopeAllGroupChats(),
    )


async def set_profile(bot: Bot) -> None:
    """Telegramdagi bot nomi va tavsifini AniBlast qilib qo'yadi."""
    try:
        current = await bot.get_my_name()
        if current.name != BOT_NAME:
            await bot.set_my_name(BOT_NAME)

        await bot.set_my_short_description(
            "🌀 AniBlast — sevimli animelaringiz bir joyda!"
        )
        await bot.set_my_description(
            "🌀 AniBlast — anime kodini yuboring va darhol tomosha qiling.\n"
            "✨ Yangi animelar muntazam qo‘shiladi."
        )
    except Exception as e:
        # Telegram so'rovlarni cheklashi mumkin - bu bot ishlashiga to'sqinlik qilmaydi
        logging.warning("Bot profilini yangilab bo'lmadi: %s", e)


async def start_health_server() -> "web.AppRunner | None":
    """
    Render "Web Service" port ochiq bo'lishini talab qiladi (PORT env).
    Faqat PORT berilganda ishga tushadi; Background Worker'da kerak emas.
    """
    if not PORT:
        return None

    async def health(_request):
        return web.Response(text="ok")

    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)

    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", PORT).start()
    return runner


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    await init_db()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # Bot ON/OFF va majburiy obuna tekshiruvi (admin paneldan boshqariladi).
    # Faqat mos handler topilganda ishlaydi (inner middleware).
    dp.message.middleware(AccessMiddleware())
    dp.callback_query.middleware(AccessMiddleware())

    # Routerlar alohida modullarga bo'lingan.
    dp.include_router(start_router)
    dp.include_router(admin_router)
    dp.include_router(catalog_admin_router)
    dp.include_router(help_router)
    dp.include_router(catalog_router)
    dp.include_router(anime_router)

    await set_commands(bot)
    await set_profile(bot)

    health_runner = await start_health_server()

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        if health_runner:
            await health_runner.cleanup()
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
