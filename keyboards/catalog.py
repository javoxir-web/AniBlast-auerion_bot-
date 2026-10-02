from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

SERIES_PER_PAGE = 10
EPISODES_PER_PAGE = 30
EPISODES_PER_ROW = 5


def _btn(text: str, data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=data)


def _pages(total: int, per_page: int) -> int:
    return max(1, (total + per_page - 1) // per_page)


def _nav_row(page: int, pages: int, prefix: str):
    """Sahifalash qatori: ⬅️ 1/3 ➡️ (sahifa bittadan ko'p bo'lsa)."""
    if pages <= 1:
        return None

    row = []
    if page > 0:
        row.append(_btn("⬅️", f"{prefix}:{page - 1}"))
    row.append(_btn(f"{page + 1}/{pages}", "noop"))
    if page < pages - 1:
        row.append(_btn("➡️", f"{prefix}:{page + 1}"))
    return row


# =========================================================
# FOYDALANUVCHI
# =========================================================

def series_keyboard(series, page: int = 0):
    pages = _pages(len(series), SERIES_PER_PAGE)
    page = min(max(page, 0), pages - 1)

    chunk = series[page * SERIES_PER_PAGE:(page + 1) * SERIES_PER_PAGE]

    rows = [[_btn(f"🌀 {s['title']}", f"ser:{s['id']}")] for s in chunk]

    nav = _nav_row(page, pages, "serp")
    if nav:
        rows.append(nav)

    return InlineKeyboardMarkup(inline_keyboard=rows)


def seasons_keyboard(seasons):
    rows = [
        [_btn(f"📺 Season {s['number']}", f"sea:{s['id']}:0")]
        for s in seasons
    ]
    rows.append([_btn("⬅️ Animelar", "serp:0")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def episodes_keyboard(season, episodes, page: int = 0):
    pages = _pages(len(episodes), EPISODES_PER_PAGE)
    page = min(max(page, 0), pages - 1)

    chunk = episodes[page * EPISODES_PER_PAGE:(page + 1) * EPISODES_PER_PAGE]

    rows = []
    row = []
    for ep in chunk:
        row.append(_btn(str(ep["number"]), f"ep:{ep['id']}"))
        if len(row) == EPISODES_PER_ROW:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    nav = _nav_row(page, pages, f"seap:{season['id']}")
    if nav:
        rows.append(nav)

    rows.append([_btn("⬅️ Seasonlar", f"ser:{season['series_id']}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def episode_nav_keyboard(season, prev_ep, next_ep):
    row = []
    if prev_ep:
        row.append(_btn(f"⬅️ {prev_ep['number']}-qism", f"ep:{prev_ep['id']}"))
    row.append(_btn("📋 Qismlar", f"sea:{season['id']}:0"))
    if next_ep:
        row.append(_btn(f"{next_ep['number']}-qism ➡️", f"ep:{next_ep['id']}"))

    return InlineKeyboardMarkup(inline_keyboard=[row])


def watch_keyboard(url: str):
    """Kanal posti ostidagi «Tomosha qilish» tugmasi (botga deep link)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✨ Tomosha qilish ✨", url=url)]
    ])


def search_results_keyboard(series, movies):
    """Qidiruv natijasi: katalogdagi animelar + kodli animelar."""
    rows = [[_btn(f"📚 {s['title']}", f"ser:{s['id']}")] for s in series]
    rows += [
        [_btn(f"🌀 {m['title']} | #{m['code']}", f"anime:{m['id']}")]
        for m in movies
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# =========================================================
# ADMIN
# =========================================================

def admin_series_list_keyboard(series):
    rows = [[_btn(f"🌀 {s['title']}", f"ca_s:{s['id']}")] for s in series]
    rows.append([_btn("➕ Yangi anime", "ca_new")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_series_keyboard(series, seasons):
    rows = [
        [_btn(f"📺 Season {s['number']} ({s['ep_count']} qism)", f"ca_se:{s['id']}")]
        for s in seasons
    ]
    rows.append([_btn("➕ Season qo‘shish", f"ca_addse:{series['id']}")])
    rows.append([_btn("📨 Kanalga post", f"ca_post:ser:{series['id']}")])
    rows.append([_btn("🗑 Animeni o‘chirish", f"ca_dels:{series['id']}")])
    rows.append([_btn("⬅️ Orqaga", "ca_list")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_season_keyboard(season):
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn("➕ Qism yuklash", f"ca_up:{season['id']}")],
        [_btn("📨 Kanalga post", f"ca_post:sea:{season['id']}")],
        [_btn("🗑 Qismni o‘chirish", f"ca_delep:{season['id']}")],
        [_btn("🗑 Seasonni o‘chirish", f"ca_delse:{season['id']}")],
        [_btn("⬅️ Orqaga", f"ca_s:{season['series_id']}")],
    ])


def admin_upload_keyboard(season_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn("✅ Tugatish", f"ca_done:{season_id}")]
    ])


def admin_confirm_keyboard(yes_data: str, back_data: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            _btn("✅ Ha, o‘chirilsin", yes_data),
            _btn("❌ Yo‘q", back_data),
        ]
    ])
