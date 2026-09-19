#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Handleri komand bota.
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart, Command

from datetime import datetime, timedelta, timezone
try:
    from zoneinfo import ZoneInfo
    KYIV_TZ = ZoneInfo("Europe/Kyiv")
except ImportError:
    KYIV_TZ = timezone(timedelta(hours=3))

import alerts
import regions
from config import Config

router = Router()


def get_kb_main():
    """Glavne menyu z vyborom oblasti."""
    kb = [
        [InlineKeyboardButton(text="📍 Обрати область", callback_data="pickregion:0")],
        [InlineKeyboardButton(text="🚨 Статус зараз", callback_data="status")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_kb_regions(page=0, per_page=8):
    """Storinka vyboru oblasti."""
    region_list = regions.get_region_list()
    total = len(region_list)
    start = page * per_page
    end = min(start + per_page, total)
    pages = (total + per_page - 1) // per_page

    kb = []

    # Stvoryuyemo ryadky po 2 knopky
    chunk = region_list[start:end]
    for i in range(0, len(chunk), 2):
        row = []
        for j in range(i, min(i + 2, len(chunk))):
            r = chunk[j]
            row.append(InlineKeyboardButton(
                text=r["name"],
                callback_data=f"setregion:{r['key']}"
            ))
        kb.append(row)

    # Navigatsiya
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="◀️", callback_data=f"pickregion:{page - 1}"))
    nav.append(InlineKeyboardButton(text=f"{page + 1}/{pages}", callback_data="noop"))
    if page < pages - 1:
        nav.append(InlineKeyboardButton(text="▶️", callback_data=f"pickregion:{page + 1}"))
    kb.append(nav)

    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_kb_period(region_key):
    """Vybir periodu dlya regionu."""
    kb = [
        [InlineKeyboardButton(text="📊 Сьогодні", callback_data=f"stat:{region_key}:today")],
        [InlineKeyboardButton(text="📈 Тиждень", callback_data=f"stat:{region_key}:week")],
        [InlineKeyboardButton(text="📉 Місяць", callback_data=f"stat:{region_key}:month")],
        [InlineKeyboardButton(text="📍 Змінити область", callback_data="pickregion:0")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_kb_viewmode(region_key, period):
    """Vybir: oblast' abo misto."""
    info = regions.get_region(region_key)
    kb = [
        [InlineKeyboardButton(text=f"📍 {info['name']}", callback_data=f"view:{region_key}:{period}:oblast")],
        [InlineKeyboardButton(text=f"🏙 {info['center']}", callback_data=f"view:{region_key}:{period}:city")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data=f"back:{region_key}")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


# ==================== KOMANDY ====================

@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "🚨 <b>Бот тривог України</b>\n\n"
        "Оберіть область для перегляду статистики:",
        reply_markup=get_kb_main(),
        parse_mode="HTML"
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "🚨 <b>Допомога</b>\n\n"
        "<b>/start</b> — Головне меню\n"
        "<b>/status</b> — Статус тривоги зараз\n"
        "<b>/regions</b> — Список областей\n\n"
        "API: alerts.in.ua",
        parse_mode="HTML"
    )


@router.message(Command("regions"))
async def cmd_regions(message: Message):
    await message.answer(
        "📍 Оберіть область:",
        reply_markup=get_kb_regions(0),
        parse_mode="HTML"
    )


@router.message(Command("status"))
async def cmd_status(message: Message):
    await message.answer("⏳ Перевіряю статус...")

    odesa_now = alerts.get_region_active(Config.ODESA_REGION_UID)

    if odesa_now:
        lines = ["🚨 <b>ТРИВОГА АКТИВНА!</b>\n"]
        for a in odesa_now:
            loc = a.get("location_title", "?")
            started = a.get("started_at", "?")
            if started != "?":
                try:
                    dt = datetime.fromisoformat(started.replace("Z", "+00:00"))
                    started_str = alerts.to_kyiv(dt).strftime("%H:%M")
                except:
                    started_str = started
            else:
                started_str = started
            lines.append(f"📍 {loc}")
            lines.append(f"🕐 Початок: {started_str}")
        await message.answer("\n".join(lines), parse_mode="HTML")
    else:
        now = datetime.now(KYIV_TZ)
        await message.answer(
            f"✅ <b>Тривог немає</b>\n\n🕐 {now.strftime('%H:%M %d.%m.%Y')}",
            parse_mode="HTML"
        )


# ==================== CALLBACKS ====================

@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery):
    await callback.answer()


@router.callback_query(F.data == "status")
async def cb_status(callback: CallbackQuery):
    await callback.message.edit_text("⏳ Перевіряю статус...")

    odesa_now = alerts.get_region_active(Config.ODESA_REGION_UID)

    if odesa_now:
        lines = ["🚨 <b>ТРИВОГА АКТИВНА!</b>\n"]
        for a in odesa_now:
            loc = a.get("location_title", "?")
            started = a.get("started_at", "?")
            if started != "?":
                try:
                    dt = datetime.fromisoformat(started.replace("Z", "+00:00"))
                    started_str = alerts.to_kyiv(dt).strftime("%H:%M")
                except:
                    started_str = started
            else:
                started_str = started
            lines.append(f"📍 {loc}")
            lines.append(f"🕐 Початок: {started_str}")
        text = "\n".join(lines)
    else:
        now = datetime.now(KYIV_TZ)
        text = f"✅ <b>Тривог немає</b>\n\n🕐 {now.strftime('%H:%M %d.%m.%Y')}"

    kb = [[InlineKeyboardButton(text="◀️ Назад", callback_data="back:main")]]
    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("pickregion:"))
async def cb_pickregion(callback: CallbackQuery):
    page = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "📍 Оберіть область:",
        reply_markup=get_kb_regions(page),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("setregion:"))
async def cb_setregion(callback: CallbackQuery):
    region_key = callback.data.split(":")[1]
    info = regions.get_region(region_key)

    if not info:
        await callback.answer("❌ Область не знайдена", show_alert=True)
        return

    await callback.message.edit_text(
        f"📍 <b>{info['name']}</b>\n\n"
        f"Оберіть період для статистики:",
        reply_markup=get_kb_period(region_key),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("stat:"))
async def cb_stat(callback: CallbackQuery):
    parts = callback.data.split(":")
    region_key = parts[1]
    period = parts[2]
    info = regions.get_region(region_key)

    period_names = {"today": "сьогодні", "week": "тиждень", "month": "місяць"}
    await callback.message.edit_text(
        f"📊 <b>{info['name']}</b> — {period_names[period]}\n\n"
        f"Оберіть територію:",
        reply_markup=get_kb_viewmode(region_key, period),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("view:"))
async def cb_view(callback: CallbackQuery):
    parts = callback.data.split(":")
    region_key = parts[1]
    period = parts[2]
    view_mode = parts[3]  # oblast' abo city

    info = regions.get_region(region_key)
    if not info:
        await callback.answer("❌ Область не знайдена", show_alert=True)
        return

    await callback.message.edit_text("⏳ Завантажую дані...")
    today = datetime.now(KYIV_TZ).date()

    if view_mode == "oblast":
        # Tilky 1 zapyt: istoriya oblasti
        alerts_list = alerts.get_history(info["uid"])
        text = await format_oblast(alerts_list, today, period, info)
    else:
        # Misto: Kyiv (uid=31) ta inshi mista lezhat OKREMO vid oblasti,
        # tomu beremo istoriyu po center_uid. Tilky 1 zapyt u 99% vypadkiv.
        city_uid = info.get("center_uid")
        city_filter_cfg = info.get("city_filter")

        city_alerts = alerts.get_history(city_uid) if city_uid else []

        if city_alerts:
            # Dani vzhe tilky po mistu — filtr ne potriben
            text = await format_city(city_alerts, today, period, info, city_filter=None)
        else:
            # Fallback: API ne viddav okremu istoriyu mista —
            # filtruyemo oblasni dani po city_filter (1 dodatkovyi zapyt, ale z keshem)
            if not city_filter_cfg:
                text = f"❌ Дані для {info['center']} недоступні"
            else:
                alerts_list = alerts.get_history(info["uid"])
                text = await format_city(alerts_list, today, period, info, city_filter=city_filter_cfg)

    kb = [
        [InlineKeyboardButton(text="◀️ Назад", callback_data=f"back:{region_key}")],
    ]
    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("back:"))
async def cb_back(callback: CallbackQuery):
    target = callback.data.split(":")[1]

    if target == "main":
        await callback.message.edit_text(
            "🚨 <b>Бот тривог України</b>\n\n"
            "Оберіть область для перегляду статистики:",
            reply_markup=get_kb_main(),
            parse_mode="HTML"
        )
    else:
        info = regions.get_region(target)
        if info:
            await callback.message.edit_text(
                f"📍 <b>{info['name']}</b>\n\n"
                f"Оберіть період для статистики:",
                reply_markup=get_kb_period(target),
                parse_mode="HTML"
            )

    await callback.answer()


# ==================== FORMATUVANNYA ====================

async def format_oblast(alerts_list, today, period, info):
    region_name = info["name"]

    if period == "today":
        n, dur, merged = alerts.analyze_region_day(alerts_list, today)
        text = f"📍 <b>{region_name} — сьогодні</b>\n\n"
        text += f"Тривог: <b>{n}</b>\n"
        text += f"Тривалість: <b>{alerts.dur_str(dur)}</b>\n"
        if merged:
            text += "\n<b>Неперервні тривоги:</b>\n"
            for i, (s, e) in enumerate(merged, 1):
                d = alerts.dur_str((e - s).total_seconds())
                text += f"  {i}. {s.strftime('%H:%M')} — {e.strftime('%H:%M')}  {d}\n"

    elif period == "week":
        day_names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]
        days_data = []
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            dn = day_names[d.weekday()]
            n, dur, _ = alerts.analyze_region_day(alerts_list, d)
            days_data.append({"day": dn, "date": d, "count": n, "dur": dur})

        max_count = max((x["count"] for x in days_data), default=1)
        max_count = max(max_count, 1)

        lines = [f"📍 <b>{region_name} — тиждень</b>\n"]
        for x in days_data:
            bar_len = int((x["count"] / max_count) * 15)
            bar = "█" * bar_len if bar_len > 0 else "·"
            lines.append(f"  {x['day']} {x['date'].strftime('%d.%m')} │ {bar} {x['count']} | {alerts.dur_str(x['dur'])}")
        text = "\n".join(lines)

    elif period == "month":
        weeks = {}
        for i in range(30):
            d = today - timedelta(days=i)
            week_start = d - timedelta(days=d.weekday())
            week_key = week_start.strftime("%d.%m")
            if week_key not in weeks:
                weeks[week_key] = {"count": 0, "dur": 0.0}
            n, dur, _ = alerts.analyze_region_day(alerts_list, d)
            weeks[week_key]["count"] += n
            weeks[week_key]["dur"] += dur

        sorted_keys = sorted(weeks.keys())[:4]
        max_count = max((weeks[k]["count"] for k in sorted_keys), default=1)
        max_dur = max((weeks[k]["dur"] for k in sorted_keys), default=1)
        max_count = max(max_count, 1)
        max_dur = max(max_dur, 1)

        lines = [f"📍 <b>{region_name} — місяць</b>\n"]
        for week_key in sorted_keys:
            info_w = weeks[week_key]
            bc = int((info_w["count"] / max_count) * 15)
            bd = int((info_w["dur"] / max_dur) * 15)
            b1 = "█" * bc if bc > 0 else "·"
            b2 = "█" * bd if bd > 0 else "·"
            lines.append(f"  {week_key} │ {b1} {info_w['count']} тривог")
            lines.append(f"          │ {b2} {alerts.dur_str(info_w['dur'])}")
        text = "\n".join(lines)

    return text


async def format_city(alerts_list, today, period, info, city_filter=None):
    city_name = info["center"]
    # city_filter=None oznachaye: dani vzhe tilky po mistu, filtruvaty ne treba.
    # Ryadok (napr. "м. Київ") oznachaye: filtruvaty oblasni dani po nazvi.

    if period == "today":
        n, dur, items = alerts.analyze_day(alerts_list, today, city_filter)
        text = f"🏙 <b>{city_name} — сьогодні</b>\n\n"
        text += f"Тривог: <b>{n}</b>\n"
        text += f"Тривалість: <b>{alerts.dur_str(dur)}</b>\n"
        if items:
            text += "\n<b>Кожна тривога:</b>\n"
            for i, it in enumerate(items, 1):
                d = alerts.dur_str(it["dur"]) if it["dur"] > 0 else "триває"
                text += f"  {i}. {it['t1'].strftime('%H:%M')} — {it['t2'].strftime('%H:%M')}  {d}\n"

    elif period == "week":
        day_names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]
        days_data = []
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            dn = day_names[d.weekday()]
            n, dur, _ = alerts.analyze_day(alerts_list, d, city_filter)
            days_data.append({"day": dn, "date": d, "count": n, "dur": dur})

        max_count = max((x["count"] for x in days_data), default=1)
        max_count = max(max_count, 1)

        lines = [f"🏙 <b>{city_name} — тиждень</b>\n"]
        for x in days_data:
            bar_len = int((x["count"] / max_count) * 15)
            bar = "█" * bar_len if bar_len > 0 else "·"
            lines.append(f"  {x['day']} {x['date'].strftime('%d.%m')} │ {bar} {x['count']} | {alerts.dur_str(x['dur'])}")
        text = "\n".join(lines)

    elif period == "month":
        weeks = {}
        for i in range(30):
            d = today - timedelta(days=i)
            week_start = d - timedelta(days=d.weekday())
            week_key = week_start.strftime("%d.%m")
            if week_key not in weeks:
                weeks[week_key] = {"count": 0, "dur": 0.0}
            n, dur, _ = alerts.analyze_day(alerts_list, d, city_filter)
            weeks[week_key]["count"] += n
            weeks[week_key]["dur"] += dur

        sorted_keys = sorted(weeks.keys())[:4]
        max_count = max((weeks[k]["count"] for k in sorted_keys), default=1)
        max_dur = max((weeks[k]["dur"] for k in sorted_keys), default=1)
        max_count = max(max_count, 1)
        max_dur = max(max_dur, 1)

        lines = [f"🏙 <b>{city_name} — місяць</b>\n"]
        for week_key in sorted_keys:
            info_w = weeks[week_key]
            bc = int((info_w["count"] / max_count) * 15)
            bd = int((info_w["dur"] / max_dur) * 15)
            b1 = "█" * bc if bc > 0 else "·"
            b2 = "█" * bd if bd > 0 else "·"
            lines.append(f"  {week_key} │ {b1} {info_w['count']} тривог")
            lines.append(f"          │ {b2} {alerts.dur_str(info_w['dur'])}")
        text = "\n".join(lines)

    return text
