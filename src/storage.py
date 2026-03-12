"""
Сохранение постов в CSV.
Колонки: date, channel, text.
"""
import csv
from datetime import datetime
from pathlib import Path


def get_data_dir(base_dir: str | Path | None = None) -> Path:
    """Возвращает путь к каталогу data/ (создаёт при необходимости)."""
    if base_dir is None:
        base_dir = Path(__file__).resolve().parent.parent
    data_dir = Path(base_dir) / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def save_posts_to_csv(
    posts: list[dict],
    base_dir: str | Path | None = None,
    filename: str | None = None,
) -> Path:
    """
    Сохраняет посты в CSV. Имя файла: posts_YYYYMMDD.csv или переданное filename.
    """
    data_dir = get_data_dir(base_dir)
    if filename is None:
        filename = f"posts_{datetime.utcnow().strftime('%Y%m%d_%H%M')}.csv"
    if not filename.endswith(".csv"):
        filename += ".csv"
    filepath = data_dir / filename

    with open(filepath, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "channel", "text"])
        writer.writeheader()
        for row in posts:
            writer.writerow({
                "date": row.get("date", ""),
                "channel": row.get("channel", ""),
                "text": (row.get("text") or "").replace("\r\n", "\n"),
            })
    return filepath


def load_posts_from_csv(
    filepath: str | Path | None = None,
    base_dir: str | Path | None = None,
) -> list[dict]:
    """
    Загружает посты из последнего по дате файла posts_*.csv в data/
    или из переданного filepath.
    """
    if filepath is not None:
        path = Path(filepath)
        if not path.is_absolute():
            path = get_data_dir(base_dir) / path
    else:
        data_dir = get_data_dir(base_dir)
        files = sorted(data_dir.glob("posts_*.csv"), reverse=True)
        if not files:
            return []
        path = files[0]
    if not path.exists():
        return []
    posts = []
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            posts.append({
                "date": row.get("date", ""),
                "channel": row.get("channel", ""),
                "text": row.get("text", ""),
            })
    return posts
