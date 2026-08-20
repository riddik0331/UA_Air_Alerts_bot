FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY telegram_bot/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy bot code
COPY telegram_bot/ .

# Set working directory
WORKDIR /app

# Run bot
CMD ["python", "bot.py"]
