"""
Парсер публичных постов из Telegram-каналов через Telethon.
Собирает посты за последние 14 дней: дата, канал, текст.
"""
import asyncio
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.types import MessageService

load_dotenv()

# Задержка между запросами к API (секунды)
DELAY_BETWEEN_CHANNELS = 1.0
DELAY_BETWEEN_BATCHES = 0.5
BATCH_SIZE = 100


def load_channels(path: str | Path) -> list[str]:
    """Загружает список каналов из файла (по одному username на строку)."""
    path = Path(path)
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    channels = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # Поддержка t.me/username
        if "t.me/" in line:
            line = line.split("t.me/")[-1].split("?")[0].strip()
        if line.startswith("@"):
            line = line[1:]
        if line:
            channels.append(line)
    return channels


def get_client():
    """Создаёт клиент Telethon из переменных окружения."""
    api_id = os.getenv("API_ID")
    api_hash = os.getenv("API_HASH")
    session_name = os.getenv("SESSION_NAME", "telegram_session")
    if not api_id or not api_hash:
        raise ValueError(
            "Задайте API_ID и API_HASH в .env (получить на https://my.telegram.org/apps)"
        )
    return TelegramClient(session_name, int(api_id), api_hash)


def extract_text(message) -> str:
    """Извлекает текст из сообщения (включая подпись к медиа)."""
    text = message.text or ""
    if message.raw_text:
        return message.raw_text.strip()
    return (text or "").strip()


async def fetch_posts(
    channels: list[str],
    days: int = 14,
    config_dir: str | Path | None = None,
) -> list[dict]:
    """
    Собирает посты из перечисленных каналов за последние days дней.
    Возвращает список словарей: date (ISO), channel, text.
    """
    config_dir = Path(config_dir or Path(__file__).resolve().parent.parent / "config")
    if not channels:
        channels = load_channels(config_dir / "channels.txt")
    if not channels:
        raise ValueError("Список каналов пуст. Добавьте каналы в config/channels.txt")

    client = get_client()
    await client.start()
    offset_date = datetime.now(timezone.utc) - timedelta(days=days)
    all_posts = []

    try:
        for channel_ident in channels:
            try:
                async for message in client.iter_messages(
                    channel_ident,
                    offset_date=offset_date,
                    reverse=False,
                    limit=None,
                ):
                    if isinstance(message, MessageService):
                        continue
                    text = extract_text(message)
                    if not text:
                        continue
                    # Дата в UTC, сохраняем в ISO
                    msg_date = message.date
                    if msg_date.tzinfo:
                        msg_date = msg_date.replace(tzinfo=None)
                    all_posts.append({
                        "date": msg_date.strftime("%Y-%m-%d %H:%M:%S"),
                        "channel": channel_ident,
                        "text": text,
                    })
                    # Небольшая пауза при большом потоке
                    if len(all_posts) % BATCH_SIZE == 0 and len(all_posts) > 0:
                        await asyncio.sleep(DELAY_BETWEEN_BATCHES)
            except Exception as e:
                # Логируем и продолжаем со следующим каналом
                print(f"Ошибка канала {channel_ident}: {e}")
            await asyncio.sleep(DELAY_BETWEEN_CHANNELS)
    except asyncio.CancelledError:
        print("\nПрервано (Ctrl+C). Сохраню уже собранные посты.")
    finally:
        await client.disconnect()

    return all_posts


def run_parser(
    channels: list[str] | None = None,
    days: int = 14,
    config_dir: str | Path | None = None,
) -> list[dict]:
    """Синхронная обёртка для fetch_posts."""
    return asyncio.run(fetch_posts(channels=channels or [], days=days, config_dir=config_dir))


if __name__ == "__main__":
    posts = run_parser(days=14)
    for p in posts[:5]:
        print(p["date"], p["channel"], p["text"][:80] + "..." if len(p["text"]) > 80 else p["text"])
    print(f"Всего постов: {len(posts)}")
