"""
Точка входа: парсинг постов из Telegram-каналов за 14 дней,
сохранение в CSV и вывод топа гео и вертикалей за неделю.
"""
from pathlib import Path

from . import parser, storage, analytics

# Корень проекта (родитель каталога src)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


def main() -> None:
    # 1) Загрузка списка каналов
    channels = parser.load_channels(CONFIG_DIR / "channels.txt")
    if not channels:
        print("Список каналов пуст. Добавьте каналы в config/channels.txt")
        return

    # 2) Парсинг постов за 14 дней
    print("Парсинг постов за последние 14 дней... (для остановки: Ctrl+C)")
    try:
        posts = parser.run_parser(channels=channels, days=14, config_dir=CONFIG_DIR)
    except KeyboardInterrupt:
        print("\nЗавершено по запросу.")
        return
    print(f"Собрано постов: {len(posts)}")

    if not posts:
        print("Постов нет. Проверьте каналы и API_ID/API_HASH в .env")
        return

    # 3) Сохранение в CSV
    csv_path = storage.save_posts_to_csv(posts, base_dir=PROJECT_ROOT)
    print(f"Сохранено: {csv_path}")

    # 4) Аналитика за тот же период, что и парсинг (14 дн.), и вывод топа
    top_geo, top_verticals = analytics.run_analytics(
        posts=posts,
        days=14,
        top=5,
        config_dir=CONFIG_DIR,
    )
    analytics.print_report(top_geo, top_verticals, period_days=14)


if __name__ == "__main__":
    main()
