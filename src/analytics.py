"""
Аналитика: топ-5 упоминаемых гео и вертикалей за последние 7 дней.
Использует словари из config/geo_keywords.json и config/verticals.json.
"""
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone


def load_keywords(name: str, config_dir: str | Path | None = None) -> list[str]:
    """Загружает список ключевых слов из config/<name>.json."""
    if config_dir is None:
        config_dir = Path(__file__).resolve().parent.parent / "config"
    path = Path(config_dir) / name
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return [str(x).strip() for x in data if x]
    return []


def _is_word_bounded(sub: str, text: str, start: int) -> bool:
    """Проверяет, что подстрока в text на позиции start не внутри другого слова (для коротких кодов)."""
    end = start + len(sub)
    before = text[start - 1] if start > 0 else " "
    after = text[end] if end < len(text) else " "
    return not (before.isalpha() or after.isalpha())


def count_mentions(posts: list[dict], keywords: list[str]) -> dict[str, int]:
    """
    Подсчёт постов, в которых встречается ключевое слово (по одному разу на пост на понятие).
    Регистронезависимый поиск. Для 2-буквенных кодов (IN, AR, AT...) требуется граница слова,
    чтобы не считать «in» внутри «India» или «native».
    """
    merged: dict[str, int] = {}
    for post in posts:
        text = (post.get("text") or "").lower()
        seen_norm: set[str] = set()
        for kw in keywords:
            norm = kw.lower().strip()
            if norm in seen_norm:
                continue
            pos = text.find(norm)
            if pos == -1:
                continue
            # Для 2-буквенных латинских кодов — только как отдельное слово/токен
            if len(norm) == 2 and norm.isalpha():
                found_ok = False
                idx = 0
                while True:
                    idx = text.find(norm, idx)
                    if idx == -1:
                        break
                    if _is_word_bounded(norm, text, idx):
                        found_ok = True
                        break
                    idx += 1
                if not found_ok:
                    continue
            seen_norm.add(norm)
            merged[norm] = merged.get(norm, 0) + 1
    return merged


def filter_posts_by_days(posts: list[dict], days: int = 7) -> list[dict]:
    """Оставляет посты за последние days дней по полю date (сравнение по дате без времени)."""
    if not posts:
        return []
    try:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        cutoff_date = (now - timedelta(days=days)).date()
        result = []
        for p in posts:
            date_str = p.get("date", "")
            if not date_str:
                continue
            part = date_str.strip()[:10]
            dt = datetime.strptime(part, "%Y-%m-%d")
            if dt.date() >= cutoff_date:
                result.append(p)
        return result
    except Exception:
        return posts


def top_n(counts: dict[str, int], n: int = 5, min_count: int = 1) -> list[tuple[str, int]]:
    """Возвращает топ-n записей по убыванию счётчика (только с числом упоминаний >= min_count)."""
    non_zero = [(k, v) for k, v in counts.items() if v >= min_count]
    sorted_items = sorted(non_zero, key=lambda x: (-x[1], x[0]))
    return sorted_items[:n]


def run_analytics(
    posts: list[dict] | None = None,
    days: int = 7,
    top: int = 5,
    config_dir: str | Path | None = None,
    csv_path: str | Path | None = None,
) -> tuple[list[tuple[str, int]], list[tuple[str, int]]]:
    """
    Загружает посты (из списка или из последнего CSV), фильтрует за days дней,
    считает упоминания гео и вертикалей, возвращает (top_geo, top_verticals).
    """
    if config_dir is None:
        config_dir = Path(__file__).resolve().parent.parent / "config"
    if posts is None:
        from . import storage
        posts = storage.load_posts_from_csv(filepath=csv_path, base_dir=Path(config_dir).parent)
    posts_week = filter_posts_by_days(posts, days=days)
    if not posts_week and posts:
        posts_week = filter_posts_by_days(posts, days=14)
        days = 14
    geo_keywords = load_keywords("geo_keywords.json", config_dir)
    vertical_keywords = load_keywords("verticals.json", config_dir)
    geo_counts = count_mentions(posts_week, geo_keywords)
    vert_counts = count_mentions(posts_week, vertical_keywords)
    return top_n(geo_counts, n=top), top_n(vert_counts, n=top)


def _display_geo(name: str) -> str:
    """Коды стран (2 латинские буквы) — в верхнем регистре."""
    return name.upper() if len(name) == 2 and name.isalpha() else name


def _display_vertical(name: str) -> str:
    """Известные аббревиатуры — в верхнем регистре."""
    if name.upper() in ("CPA", "UGC", "ADS", "ECOM"):
        return name.upper()
    return name


def print_report(
    top_geo: list[tuple[str, int]],
    top_verticals: list[tuple[str, int]],
    period_days: int = 7,
) -> None:
    """Выводит в консоль топ-5 гео и топ-5 вертикалей (только с ненулевыми упоминаниями)."""
    print(f"\n--- Топ-5 гео за последние {period_days} дн. ---")
    if top_geo:
        for i, (name, count) in enumerate(top_geo, 1):
            print(f"  {i}. {_display_geo(name)}: {count}")
    else:
        print("  Нет упоминаний за период.")
    print(f"\n--- Топ-5 вертикалей за последние {period_days} дн. ---")
    if top_verticals:
        for i, (name, count) in enumerate(top_verticals, 1):
            print(f"  {i}. {_display_vertical(name)}: {count}")
    else:
        print("  Нет упоминаний за период.")
    print()


if __name__ == "__main__":
    top_geo, top_vert = run_analytics(days=7, top=5)
    print_report(top_geo, top_vert, period_days=7)
