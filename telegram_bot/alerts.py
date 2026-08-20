#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Modul' dlya roboty z Alerts.in.ua API.
"""

import requests
from datetime import datetime, timedelta, timezone
try:
    from zoneinfo import ZoneInfo
    KYIV_TZ = ZoneInfo("Europe/Kyiv")
except ImportError:
    KYIV_TZ = timezone(timedelta(hours=3))

from config import Config

# --- Kesh dlya istorii (limit 2 zapiti/hvilyn na API) ---
_history_cache = {}  # uid -> (timestamp, alerts_list)
_HISTORY_TTL = 300   # 5 khvilyn


def to_kyiv(dt):
    """Konvertuye datetime v kyyivs'kiy chas."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(KYIV_TZ)


def api_get(path):
    """Otrymannya danikh z API."""
    try:
        r = requests.get(
            Config.ALERTS_API_BASE + path,
            headers={"Authorization": "Bearer " + Config.ALERTS_API_TOKEN},
            timeout=15
        )
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}


def get_active_alerts():
    """Otrymannya aktivnikh trivog."""
    data = api_get("/alerts/active.json")
    return data.get("alerts", []) if isinstance(data, dict) else []


def get_region_active(region_uid):
    """Otrymannya aktivnikh trivog po regionu."""
    alerts = get_active_alerts()
    uid_str = str(region_uid)
    return [
        a for a in alerts
        if a.get("location_uid") == uid_str
        or a.get("location_oblast_uid") == uid_str
    ]


def get_history(region_uid):
    """Otrymannya istorii za ostanni 30 dniv po regionu (z keshem)."""
    import time
    now = time.time()
    uid = int(region_uid)
    
    # Pereviryayemo kesh
    if uid in _history_cache:
        cached_time, cached_data = _history_cache[uid]
        if now - cached_time < _HISTORY_TTL:
            return cached_data
    
    # Zavantazhuєmo z API
    data = api_get("/regions/" + str(region_uid) + "/alerts/month_ago.json")
    alerts_list = data.get("alerts", []) if isinstance(data, dict) else []
    
    # Zberigayemo v kesh
    if "error" not in data:
        _history_cache[uid] = (now, alerts_list)
    
    return alerts_list


def split_alert_by_day(started_kv, finished_kv, day):
    """Rizaye trivogu, yakshcho vona peredaje cherez pinnich.
    Povernuye (start, end, dur) dlya vказаного dnya abo None."""
    day_start = datetime.combine(day, datetime.min.time()).replace(tzinfo=KYIV_TZ)
    day_end = datetime.combine(day + timedelta(days=1), datetime.min.time()).replace(tzinfo=KYIV_TZ)

    # Trivoga ne peretinae den'
    if finished_kv <= day_start or started_kv >= day_end:
        return None

    # Obrizayemo po den'
    actual_start = max(started_kv, day_start)
    actual_end = min(finished_kv, day_end)
    dur = (actual_end - actual_start).total_seconds()

    return (actual_start, actual_end, dur)


def analyze_day(alerts, day, city_filter=None):
    """Analiz trivog za den' z rozrizannyam cherez pinnich."""
    now_kv = datetime.now(KYIV_TZ)
    count = 0
    total_dur = 0.0
    items = []

    for a in alerts:
        try:
            started = datetime.fromisoformat(a["started_at"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue

        started_kv = to_kyiv(started)

        loc = a.get("location_title", "?")
        if city_filter and city_filter not in loc:
            continue

        finished = None
        if a.get("finished_at"):
            try:
                finished = datetime.fromisoformat(a["finished_at"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                pass
        finished_kv = to_kyiv(finished) if finished else now_kv

        # Rizhayemo po dnyu
        result = split_alert_by_day(started_kv, finished_kv, day)
        if result is None:
            continue

        t1, t2, dur = result
        count += 1
        total_dur += dur
        items.append({
            "loc": loc,
            "t1": t1,
            "t2": t2,
            "dur": dur,
        })

    items.sort(key=lambda x: x["t1"])
    return count, total_dur, items


def merge_intervals(intervals):
    """Zlyttya peretinnikh intervaliv."""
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


def analyze_region_day(alerts, day):
    """Analiz trivog po oblasti za den' z rozrizannyam cherez pinnich."""
    now_kv = datetime.now(KYIV_TZ)
    intervals = []
    count = 0

    for a in alerts:
        try:
            started = datetime.fromisoformat(a["started_at"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue

        started_kv = to_kyiv(started)

        finished = None
        if a.get("finished_at"):
            try:
                finished = datetime.fromisoformat(a["finished_at"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                pass
        finished_kv = to_kyiv(finished) if finished else now_kv

        # Rizhayemo po dnyu
        result = split_alert_by_day(started_kv, finished_kv, day)
        if result is None:
            continue

        t1, t2, dur = result
        intervals.append((t1, t2))
        count += 1

    unique_dur, merged = merge_intervals(intervals)
    return count, unique_dur, merged


def dur_str(s):
    """Formatuvannya trivalosti."""
    s = int(s)
    h, r = divmod(s, 3600)
    m, sec = divmod(r, 60)
    if h > 0:
        return f"{h}год {m}хв"
    if m > 0:
        return f"{m}хв {sec}с"
    return f"{sec}с"
