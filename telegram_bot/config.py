#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Konfiguratsiya Telegram-bota.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Zavantazhuєmo .env
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)


class Config:
    # Telegram
    BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")

    # Alerts API
    ALERTS_API_TOKEN = os.getenv("ALERTS_API_TOKEN", "")
    ALERTS_API_BASE = "https://api.alerts.in.ua/v1"

    # Odesa
    ODESA_REGION_UID = 18
    ODESA_CITY_NAME = "Одеський район"

    # Nalashtuvannya
    CHECK_INTERVAL = int(os.getenv("ALERTS_CHECK_INTERVAL", "60"))
    TIMEZONE = os.getenv("TIMEZONE", "Europe/Kyiv")

    # Kesh
    CACHE_DIR = Path(__file__).parent / "cache"

    @classmethod
    def validate(cls):
        """Pereviryayemo obov'yazkovi parametry."""
        errors = []
        if not cls.BOT_TOKEN or cls.BOT_TOKEN == "your_bot_token_here":
            errors.append("TELEGRAM_BOT_TOKEN ne vstanovleno")
        if not cls.ALERTS_API_TOKEN or cls.ALERTS_API_TOKEN == "your_alerts_api_token_here":
            errors.append("ALERTS_API_TOKEN ne vstanovleno")
        return errors
