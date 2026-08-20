# Telegram-bot trivog Odeshchini

## Installyatsiya

1. Vstanovit' zalеzhnosti:
```bash
pip install -r requirements.txt
```

2. Stvoriit' fail `.env` (uzhe stvoren):
```
TELEGRAM_BOT_TOKEN=your_bot_token_here
ALERTS_API_TOKEN=your_alerts_api_token_here
```

3. Otrimayte token bota:
- Nadishlit' @BotFather v Telegram
- Natysnit' /newbot
- Zberigiti token

## Zapusk

```bash
python bot.py
```

## Komandy

- /start — Pochatok roboti
- /status — Status trivogi zaraz
- /today — Statystyka za s'ohodni
- /week — Grafik za tizhden'
- /month — Grafik za misyats'
- /history — Istorya trivog
- /help — Dopomoga
