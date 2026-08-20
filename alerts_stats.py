#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Статистика тривог Одещини за поточні добу (00:00-23:59 київського часу).

Використання:
  python alerts_stats.py          — меню
  python alerts_stats.py -v       — одразу подробиці
  python alerts_stats.py --cache  — оновити кеш та показати графіки
"""

import sys
import os
import io
import json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

if sys.platform == "win32":
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
    except Exception:
        pass

from datetime import datetime, timedelta, timezone
try:
    from zoneinfo import ZoneInfo
    KYIV_TZ = ZoneInfo("Europe/Kyiv")
except ImportError:
    KYIV_TZ = timezone(timedelta(hours=3))

import requests

API_BASE = "https://api.alerts.in.ua/v1"
TOKEN_FILE = "API_token.txt"
CACHE_DIR = "cache"
ODESA_REGION_UID = 18
ODESA_CITY_NAME = "Одеський район"

R  = "\033[91m";  G  = "\033[92m";  Y  = "\033[93m"
CY = "\033[96m";  BD = "\033[1m";   DM = "\033[2m";  RS = "\033[0m"


# ==================== КЕШИНГ ====================

def get_cache_path():
    """Шлях до папки кешу."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    cache = os.path.join(script_dir, CACHE_DIR)
    if not os.path.exists(cache):
        os.makedirs(cache)
    return cache


def save_cache(token, now_kv):
    """Зберігає дані за сьогодні та заповнює пропущені дні."""
    cache_path = get_cache_path()
    today = now_kv.date()

    # Перевіряємо які дні відсутні за останні 30 днів
    missing = []
    for i in range(30):
        day = today - timedelta(days=i)
        day_str = day.strftime("%Y-%m-%d")
        file_path = os.path.join(cache_path, day_str + ".json")
        if not os.path.exists(file_path) or os.path.getsize(file_path) < 10:
            missing.append(day_str)

    if not missing:
        return False

    print("  Завантаження даних з API...")
    hist = api_get(token, "/regions/" + str(ODESA_REGION_UID) + "/alerts/month_ago.json")
    alerts = hist.get("alerts", []) if isinstance(hist, dict) else []

    # Групуємо по днях
    by_day = {}
    for a in alerts:
        try:
            started = datetime.fromisoformat(a["started_at"].replace("Z", "+00:00"))
            started_kv = to_kyiv(started)
            day_str = started_kv.strftime("%Y-%m-%d")
            if day_str not in by_day:
                by_day[day_str] = []
            by_day[day_str].append(a)
        except (KeyError, ValueError):
            continue

    # Зберігаємо пропущені дні
    saved = 0
    for day_str in missing:
        day_alerts = by_day.get(day_str, [])
        file_path = os.path.join(cache_path, day_str + ".json")
        data = {
            "date": day_str,
            "saved_at": now_kv.isoformat(),
            "alerts": day_alerts
        }
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        saved += 1

    print(G + "  Відновлено " + str(saved) + " пропущених днів" + RS)
    return True


def load_cache_all():
    """Завантажує всі кешовані дані."""
    cache_path = get_cache_path()
    if not os.path.exists(cache_path):
        return []

    all_alerts = []
    files = sorted([f for f in os.listdir(cache_path) if f.endswith(".json")])

    for fname in files:
        file_path = os.path.join(cache_path, fname)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                all_alerts.extend(data.get("alerts", []))
        except (json.JSONDecodeError, IOError):
            continue

    return all_alerts


def update_cache(token, now_kv):
    """Оновлює кеш: завантажує дані за останній місяць та заповнює прогалини."""
    cache_path = get_cache_path()
    today = now_kv.date()

    # Спочатку зберігаємо сьогодні
    save_cache(token, now_kv)

    print("")
    print(Y + "  --- Оновлення кешу ---" + RS)
    print("")

    print("  Завантаження даних з API (30 днів)...")
    hist = api_get(token, "/regions/" + str(ODESA_REGION_UID) + "/alerts/month_ago.json")
    alerts = hist.get("alerts", []) if isinstance(hist, dict) else []

    if not alerts:
        print(R + "  Помилка завантаження даних" + RS)
        return

    # Групуємо по днях
    by_day = {}
    for a in alerts:
        try:
            started = datetime.fromisoformat(a["started_at"].replace("Z", "+00:00"))
            started_kv = to_kyiv(started)
            day_str = started_kv.strftime("%Y-%m-%d")
            if day_str not in by_day:
                by_day[day_str] = []
            by_day[day_str].append(a)
        except (KeyError, ValueError):
            continue

    # Зберігаємо кожен день (навіть порожній)
    saved = 0
    filled = 0
    for i in range(30):
        day = today - timedelta(days=i)
        day_str = day.strftime("%Y-%m-%d")
        file_path = os.path.join(cache_path, day_str + ".json")

        day_alerts = by_day.get(day_str, [])

        # Зберігаємо якщо файлу немає або він порожній
        if not os.path.exists(file_path) or os.path.getsize(file_path) < 10:
            data = {
                "date": day_str,
                "saved_at": now_kv.isoformat(),
                "alerts": day_alerts
            }
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            if day_alerts:
                saved += 1
            else:
                filled += 1

    print(G + "  Збережено " + str(saved) + " нових днів" + RS)
    if filled > 0:
        print(G + "  Заповнено " + str(filled) + " порожніх днів" + RS)

    # Показуємо статистику кешу
    files = [f for f in os.listdir(cache_path) if f.endswith(".json")]
    print("  Всього в кеші: " + str(len(files)) + " днів")

    if files:
        first = sorted(files)[0].replace(".json", "")
        last = sorted(files)[-1].replace(".json", "")
        print("  Період: " + first + " — " + last)
    print("")


def show_cached_data(now_kv):
    """Показує кешовані дані."""
    all_alerts = load_cache_all()
    if not all_alerts:
        print(R + "  Кеш порожній. Спочатку оновіть: python alerts_stats.py --cache" + RS)
        return

    print("")
    print(Y + "  --- Кешовані дані ---" + RS)

    # Групуємо по днях
    by_day = {}
    for a in all_alerts:
        try:
            started = datetime.fromisoformat(a["started_at"].replace("Z", "+00:00"))
            started_kv = to_kyiv(started)
            day = started_kv.date()
            if day not in by_day:
                by_day[day] = []
            by_day[day].append(a)
        except (KeyError, ValueError):
            continue

    days_sorted = sorted(by_day.keys())
    print("  Днів в кеші: " + str(len(days_sorted)))
    if days_sorted:
        print("  Період: " + days_sorted[0].strftime("%d.%m.%Y") + " — " + days_sorted[-1].strftime("%d.%m.%Y"))
    print("")


# ==================== API ====================

def load_token():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), TOKEN_FILE)
    if not os.path.exists(path):
        print(R + "Файл " + TOKEN_FILE + " не знайдено!" + RS); sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip()]
    if not lines or len(lines[-1]) < 20:
        print(R + "Невірний токен!" + RS); sys.exit(1)
    return lines[-1]


def to_kyiv(dt):
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(KYIV_TZ)


def dur_str(s):
    s = int(s)
    h, r = divmod(s, 3600)
    m, sec = divmod(r, 60)
    if h > 0:
        return str(h) + "год " + str(m) + "хв"
    if m > 0:
        return str(m) + "хв " + str(sec) + "с"
    return str(sec) + "с"


def api_get(token, path):
    try:
        r = requests.get(API_BASE + path,
                         headers={"Authorization": "Bearer " + token}, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(R + "  Помилка API: " + str(e) + RS)
        return {}


# ==================== АНАЛІЗ ====================

def merge_intervals(intervals):
    if not intervals:
        return 0.0, []
    intervals.sort(key=lambda x: x[0])
    merged = [list(intervals[0])]
    for start, end in intervals[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    total = sum((e - s).total_seconds() for s, e in merged)
    return total, merged


def analyze(alerts, day, loc_filter=None, now_kv=None):
    count = 0
    intervals = []
    items = []
    for a in alerts:
        try:
            started = datetime.fromisoformat(a["started_at"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        started_kv = to_kyiv(started)
        if started_kv.date() != day:
            continue
        loc = a.get("location_title", "?")
        if loc_filter and loc_filter not in loc:
            continue
        finished = None
        if a.get("finished_at"):
            try:
                finished = datetime.fromisoformat(a["finished_at"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                pass
        finished_kv = to_kyiv(finished) if finished else (now_kv or datetime.now(KYIV_TZ))
        intervals.append((started_kv, finished_kv))
        count += 1
        items.append({
            "loc": loc, "atype": a.get("alert_type", "unknown"),
            "t1": started_kv, "t2": finished_kv,
            "dur": (finished_kv - started_kv).total_seconds(),
        })
    unique_dur, merged = merge_intervals(intervals)
    items.sort(key=lambda x: x["t1"])
    return count, unique_dur, items, merged


def group_by_day(alerts, days, now_kv):
    today = now_kv.date()
    result = {}
    for i in range(days):
        d = today - timedelta(days=i)
        result[d] = {"region_count": 0, "region_dur": 0.0,
                      "city_count": 0, "city_dur": 0.0}
    for a in alerts:
        try:
            started = datetime.fromisoformat(a["started_at"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        started_kv = to_kyiv(started)
        d = started_kv.date()
        if d not in result:
            continue
        loc = a.get("location_title", "?")
        finished = None
        if a.get("finished_at"):
            try:
                finished = datetime.fromisoformat(a["finished_at"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                pass
        finished_kv = to_kyiv(finished) if finished else now_kv
        dur = (finished_kv - started_kv).total_seconds()
        result[d]["region_count"] += 1
        result[d]["region_dur"] += dur
        if ODESA_CITY_NAME in loc:
            result[d]["city_count"] += 1
            result[d]["city_dur"] += dur
    return result


def group_by_week(alerts, weeks, now_kv):
    today = now_kv.date()
    result = {}
    for i in range(weeks):
        end = today - timedelta(days=today.weekday()) - timedelta(weeks=i)
        start = end - timedelta(days=6)
        label = start.strftime("%d.%m") + "-" + end.strftime("%d.%m")
        result[label] = {"region_count": 0, "region_dur": 0.0,
                          "city_count": 0, "city_dur": 0.0, "start": start, "end": end}
    for a in alerts:
        try:
            started = datetime.fromisoformat(a["started_at"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        started_kv = to_kyiv(started)
        d = started_kv.date()
        loc = a.get("location_title", "?")
        finished = None
        if a.get("finished_at"):
            try:
                finished = datetime.fromisoformat(a["finished_at"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                pass
        finished_kv = to_kyiv(finished) if finished else now_kv
        dur = (finished_kv - started_kv).total_seconds()
        for label, info in result.items():
            if info["start"] <= d <= info["end"]:
                result[label]["region_count"] += 1
                result[label]["region_dur"] += dur
                if ODESA_CITY_NAME in loc:
                    result[label]["city_count"] += 1
                    result[label]["city_dur"] += dur
                break
    return result


def group_by_month(alerts, months, now_kv):
    today = now_kv.date()
    result = {}
    for i in range(months):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        key = f"{y}-{m:02d}"
        result[key] = {"region_count": 0, "region_dur": 0.0,
                        "city_count": 0, "city_dur": 0.0}
    for a in alerts:
        try:
            started = datetime.fromisoformat(a["started_at"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        started_kv = to_kyiv(started)
        key = f"{started_kv.year}-{started_kv.month:02d}"
        if key not in result:
            continue
        loc = a.get("location_title", "?")
        finished = None
        if a.get("finished_at"):
            try:
                finished = datetime.fromisoformat(a["finished_at"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                pass
        finished_kv = to_kyiv(finished) if finished else now_kv
        dur = (finished_kv - started_kv).total_seconds()
        result[key]["region_count"] += 1
        result[key]["region_dur"] += dur
        if ODESA_CITY_NAME in loc:
            result[key]["city_count"] += 1
            result[key]["city_dur"] += dur
    return result


# ==================== ГРАФІКИ ====================

def bar_chart_vertical(data, labels, title, color=CY, max_width=40):
    print("")
    print(Y + "  " + title + RS)
    print("")
    if not data:
        print("    Немає даних")
        return
    max_val = max(data) if max(data) > 0 else 1
    for i, (val, label) in enumerate(zip(data, labels)):
        bar_len = int((val / max_val) * max_width) if max_val > 0 else 0
        bar = color + "█" * bar_len + RS
        val_str = str(int(val))
        print(f"    {label:>8} │ {bar} {val_str}")
    print("")


def bar_chart_horizontal(data, labels, title, color=CY, max_width=40):
    print("")
    print(Y + "  " + title + RS)
    print("")
    if not data:
        print("    Немає даних")
        return
    max_val = max(data) if max(data) > 0 else 1
    for i, (val, label) in enumerate(zip(data, labels)):
        bar_len = int((val / max_val) * max_width) if max_val > 0 else 0
        bar = color + "█" * bar_len + RS
        minutes = int(val / 60)
        if minutes >= 60:
            h = minutes // 60
            m = minutes % 60
            val_str = f"{h}год {m}хв"
        else:
            val_str = f"{minutes}хв"
        print(f"    {label:>8} │ {bar} {val_str}")
    print("")


def show_week_chart(alerts, now_kv):
    data = group_by_day(alerts, 7, now_kv)
    days_sorted = sorted(data.keys())
    labels = []
    region_counts = []
    region_durs = []
    city_counts = []
    city_durs = []
    day_names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]
    for d in days_sorted:
        dn = day_names[d.weekday()]
        label = dn + " " + d.strftime("%d.%m")
        labels.append(label)
        region_counts.append(data[d]["region_count"])
        region_durs.append(data[d]["region_dur"])
        city_counts.append(data[d]["city_count"])
        city_durs.append(data[d]["city_dur"])
    bar_chart_vertical(region_counts, labels, "Тривоги по області (тиждень)", CY)
    bar_chart_horizontal(region_durs, labels, "Тривалість по області (тиждень)", CY)
    bar_chart_vertical(city_counts, labels, "Тривоги по м. Одеса (тиждень)", G)
    bar_chart_horizontal(city_durs, labels, "Тривалість по м. Одеса (тиждень)", G)


def show_month_chart(alerts, now_kv):
    data = group_by_day(alerts, 30, now_kv)
    days_sorted = sorted(data.keys())
    labels = []
    region_counts = []
    region_durs = []
    city_counts = []
    city_durs = []
    for d in days_sorted:
        labels.append(d.strftime("%d.%m"))
        region_counts.append(data[d]["region_count"])
        region_durs.append(data[d]["region_dur"])
        city_counts.append(data[d]["city_count"])
        city_durs.append(data[d]["city_dur"])
    bar_chart_vertical(region_counts, labels, "Тривоги по області (30 днів)", CY)
    bar_chart_horizontal(region_durs, labels, "Тривалість по області (30 днів)", CY)
    bar_chart_vertical(city_counts, labels, "Тривоги по м. Одеса (30 днів)", G)
    bar_chart_horizontal(city_durs, labels, "Тривалість по м. Одеса (30 днів)", G)


def show_month_summary(alerts, now_kv):
    data = group_by_month(alerts, 12, now_kv)
    months_sorted = sorted(data.keys(), reverse=True)
    print("")
    print(Y + "  --- Зведення по місяцях ---" + RS)
    print("")
    print(f"    {'Місяць':>8} │ {'Тривог':>7} │ {'Тривалість':>12} │ {'м. Одеса':>8} │ {'Тривалість':>12}")
    print("    " + "─" * 55)
    month_names = {
        "01": "Січ", "02": "Лют", "03": "Бер", "04": "Кві",
        "05": "Тра", "06": "Чер", "07": "Лип", "08": "Сер",
        "09": "Вер", "10": "Жов", "11": "Лис", "12": "Гру"
    }
    for key in months_sorted:
        info = data[key]
        y, m = key.split("-")
        month_label = month_names.get(m, m) + " " + y
        region_dur = dur_str(info["region_dur"])
        city_dur = dur_str(info["city_dur"])
        print(f"    {month_label:>8} │ {info['region_count']:>7} │ {region_dur:>12} │ {info['city_count']:>8} │ {city_dur:>12}")
    print("")


def show_cached_chart(now_kv):
    """Графіки з кешу."""
    all_alerts = load_cache_all()
    if not all_alerts:
        print(R + "  Кеш порожній. Оновіть: python alerts_stats.py --cache" + RS)
        return

    print("")
    print(Y + "  --- Графіки з кешу (" + str(len(set(a["started_at"][:10] for a in all_alerts if "started_at" in a))) + " днів) ---" + RS)

    # Тиждень
    show_week_chart(all_alerts, now_kv)

    # Місяць
    show_month_chart(all_alerts, now_kv)

    # Зведення по місяцях
    show_month_summary(all_alerts, now_kv)


# ==================== ВИВІД ====================

def show_summary(today, odesa_now, region_n, region_d, city_n, city_d):
    print("")
    print(CY + "=" * 50 + RS)
    print(BD + "  ТРИВОГИ ОДЕЩИНИ  —  " + today.strftime("%d.%m.%Y") + RS)
    print(CY + "=" * 50 + RS)
    print("")
    if odesa_now:
        print(R + "  ***  Зараз тривога!  ***" + RS)
        for a in odesa_now:
            print("    " + a.get("location_title", "?"))
    else:
        print(G + "  Зараз тривог немає" + RS)
    print("")
    print("  " + BD + "Одеська область:" + RS + "   " + CY + str(region_n) + RS + " тривог   |   " + CY + dur_str(region_d) + RS)
    print("  " + BD + "м. Одеса:" + RS + "          " + CY + str(city_n) + RS + " тривог   |   " + CY + dur_str(city_d) + RS)
    print("")


def show_region_details(merged):
    print("")
    print(Y + "  --- Область: неперервні тривоги ---" + RS)
    if not merged:
        print("    Тривог не було")
        return
    for i, (s, e) in enumerate(merged, 1):
        d = dur_str((e - s).total_seconds())
        print("    " + str(i) + ".  " + s.strftime("%H:%M") + " — " + e.strftime("%H:%M") + "    " + d)
    print("")


def show_city_details(items):
    print("")
    print(Y + "  --- м. Одеса: кожна тривога ---" + RS)
    if not items:
        print("    Тривог не було")
        return
    for i, it in enumerate(items, 1):
        d = dur_str(it["dur"]) if it["dur"] > 0 else "триває"
        print("    " + str(i) + ".  " + it["t1"].strftime("%H:%M") + " — " + it["t2"].strftime("%H:%M") + "    " + d + "    " + it["loc"])
    print("")


# ==================== МЕНЮ ====================

def menu(token, today, now_kv, all_alerts, odesa_now,
         region_n, region_d, region_items, region_merged,
         city_n, city_d, city_items):

    while True:
        show_summary(today, odesa_now, region_n, region_d, city_n, city_d)

        print(CY + "  Меню:" + RS)
        print("    1 — Подробиці по області (неперервні тривоги)")
        print("    2 — Подробиці по м. Одеса (кожна тривога)")
        print("    3 — Все разом")
        print("    4 — Графік: тиждень")
        print("    5 — Графік: 30 днів")
        print("    6 — Зведення по місяцях")
        print("    7 — Оновити кеш")
        print("    8 — Графіки з кешу")
        print("    0 — Вихід")
        print("")

        try:
            choice = input("  Ваш вибір: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("")
            return

        if choice == "1":
            show_region_details(region_merged)
        elif choice == "2":
            show_city_details(city_items)
        elif choice == "3":
            show_region_details(region_merged)
            show_city_details(city_items)
        elif choice == "4":
            show_week_chart(all_alerts, now_kv)
        elif choice == "5":
            show_month_chart(all_alerts, now_kv)
        elif choice == "6":
            show_month_summary(all_alerts, now_kv)
        elif choice == "7":
            update_cache(token, now_kv)
        elif choice == "8":
            show_cached_chart(now_kv)
        elif choice == "0":
            return
        else:
            print(R + "  Невідомий вибір" + RS)

        print("")
        try:
            input("  Enter для продовження...")
        except (EOFError, KeyboardInterrupt):
            return
        print("\n" * 50)


# ==================== MAIN ====================

def main():
    verbose = "-v" in sys.argv
    cache_mode = "--cache" in sys.argv

    token = load_token()
    now_kv = datetime.now(KYIV_TZ)
    today = now_kv.date()

    # Завжди оновлюємо кеш за сьогодні
    save_cache(token, now_kv)

    active_raw = api_get(token, "/alerts/active.json")
    active = active_raw.get("alerts", []) if isinstance(active_raw, dict) else []
    odesa_now = [
        a for a in active
        if a.get("location_uid") == str(ODESA_REGION_UID)
        or a.get("location_oblast_uid") == str(ODESA_REGION_UID)
    ]

    hist = api_get(token, "/regions/" + str(ODESA_REGION_UID) + "/alerts/month_ago.json")
    all_alerts = hist.get("alerts", []) if isinstance(hist, dict) else []

    region_n, region_d, region_items, region_merged = analyze(all_alerts, today, now_kv=now_kv)
    city_n, city_d, city_items, _ = analyze(all_alerts, today, ODESA_CITY_NAME, now_kv=now_kv)

    if cache_mode:
        update_cache(token, now_kv)
        show_cached_chart(now_kv)
        try:
            input(DM + "  Натисніть Enter для виходу..." + RS)
        except (EOFError, KeyboardInterrupt):
            pass
        return

    if verbose:
        show_summary(today, odesa_now, region_n, region_d, city_n, city_d)
        show_region_details(region_merged)
        show_city_details(city_items)
        print(CY + "=" * 50 + RS)
        try:
            input(DM + "  Натисніть Enter для виходу..." + RS)
        except (EOFError, KeyboardInterrupt):
            pass
        return

    menu(token, today, now_kv, all_alerts, odesa_now,
         region_n, region_d, region_items, region_merged,
         city_n, city_d, city_items)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        pass
