#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Telegram-bot trivog Odeshchini.
"""

import sys
import io
import os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

# Windows: aiodns/aiogram potriben SelectorEventLoop
if sys.platform == "win32":
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from config import Config
from handlers import router


async def main():
    """Holovna funktsiya bota."""
    # Pereviryayemo konfiguratsiyu
    errors = Config.validate()
    if errors:
        print("❌ Pомилки konfiguratsiyi:")
        for e in errors:
            print(f"  - {e}")
        print("\nStvoriit' fail .env z potribnimi parametrami.")
        return

    # Nalashтування loguvannya
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    logger = logging.getLogger(__name__)

    # Stvoryuyemo bota
    bot = Bot(
        token=Config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    #Pidklyuchayemo router
    dp.include_router(router)

    # Zapuskayemo bota
    logger.info("Bot zapushcheno...")
    print("🤖 Bot zapushcheno!")
    print(f"   Token: ...{Config.BOT_TOKEN[-8:]}")
    print(f"   Interval perevirky: {Config.CHECK_INTERVAL} sek")
    print("   Natysnit' Ctrl+C dlya zupinky")

    try:
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        print("\nBot zупинено.")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
