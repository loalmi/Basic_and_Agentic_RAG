import re
from pathlib import Path
from bs4 import BeautifulSoup
from markdownify import markdownify as md

RAW_DIR = Path("raw_html/www.postgresql.org/docs/17")
OUT_INDEXES = Path("corpus/docs/indexes")
OUT_PLANS = Path("corpus/docs/query-plans")

# Соответствие: имя HTML-файла -> имя Markdown-файла
FILE_MAP = {
    "indexes.html": "11.0-indexes-overview.md",
    "indexes-intro.html": "11.1-introduction.md",
    "indexes-types.html": "11.2-index-types.md",
    "indexes-multicolumn.html": "11.3-multicolumn-indexes.md",
    "indexes-ordering.html": "11.4-indexes-and-order-by.md",
    "indexes-bitmap-scans.html": "11.5-combining-multiple-indexes.md",
    "indexes-unique.html": "11.6-unique-indexes.md",
    "indexes-expressional.html": "11.7-indexes-on-expressions.md",
    "indexes-partial.html": "11.8-partial-indexes.md",
    "indexes-index-only-scans.html": "11.9-index-only-scans.md",
    "indexes-opclass.html": "11.10-operator-classes.md",
    "indexes-collations.html": "11.11-index-collations.md",
    "indexes-examine.html": "11.12-examining-index-usage.md",
    "using-explain.html": "14.1-using-explain.md",
}

def extract_main(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    main = soup.find(id="docContent") or soup.find("div", class_="container") or soup.body
    if main is None:
        raise ValueError("Не найден основной контейнер")
    # Убираем навигационные блоки внутри контента, если есть
    for tag in main.select("div.navbar, div.footer, nav, script, style"):
        tag.decompose()
    return str(main)

def convert(src: Path, dst: Path):
    html = src.read_text(encoding="utf-8", errors="replace")
    main_html = extract_main(html)
    markdown = md(main_html, heading_style="ATX", code_language="sql")
    # Чистим лишние пустые строки
    markdown = re.sub(r"\n{3,}", "\n\n", markdown).strip() + "\n"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(markdown, encoding="utf-8")
    print(f"{src.name} -> {dst} ({len(markdown)} символов)")

def main():
    for html_name, md_name in FILE_MAP.items():
        src = RAW_DIR / html_name
        if not src.exists():
            print(f"ПРОПУСК: {src} не найден")
            continue
        dst = (OUT_PLANS if md_name.startswith("14.") else OUT_INDEXES) / md_name
        convert(src, dst)

if __name__ == "__main__":
    main()