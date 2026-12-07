import json
from datetime import datetime
from pathlib import Path

# Базовый URL для формирования ссылок
BASE_URL = "https://www.postgresql.org/docs/17/"

# Соответствие: имя Markdown-файла -> имя HTML-файла (для URL)
MANIFEST_MAP = {
    "11.0-indexes-overview.md": "indexes.html",
    "11.1-introduction.md": "indexes-intro.html",
    "11.2-index-types.md": "indexes-types.html",
    "11.3-multicolumn-indexes.md": "indexes-multicolumn.html",
    "11.4-indexes-and-order-by.md": "indexes-ordering.html",
    "11.5-combining-multiple-indexes.md": "indexes-bitmap-scans.html",
    "11.6-unique-indexes.md": "indexes-unique.html",
    "11.7-indexes-on-expressions.md": "indexes-expressional.html",
    "11.8-partial-indexes.md": "indexes-partial.html",
    "11.9-index-only-scans.md": "indexes-index-only-scans.html",
    "11.10-operator-classes.md": "indexes-opclass.html",
    "11.11-index-collations.md": "indexes-collations.html",
    "11.12-examining-index-usage.md": "indexes-examine.html",
    "14.1-using-explain.md": "using-explain.html",
}

def build_manifest():
    manifest = {
        "source": "PostgreSQL 17 Documentation",
        "download_date": datetime.now().strftime("%Y-%m-%d"),
        "base_url": BASE_URL,
        "files": []
    }

    for md_name, html_name in MANIFEST_MAP.items():
        # Определяем, в какой папке лежит файл
        if md_name.startswith("14."):
            rel_path = f"docs/query-plans/{md_name}"
        else:
            rel_path = f"docs/indexes/{md_name}"

        full_path = Path("corpus") / rel_path
        
        if not full_path.exists():
            print(f"ПРЕДУПРЕЖДЕНИЕ: {full_path} не найден")
            continue

        manifest["files"].append({
            "rel_path": rel_path,
            "url": BASE_URL + html_name,
            "source_type": "documentation",
            "title": md_name.replace(".md", "").replace("-", " ").title()
        })

    out_path = Path("corpus/manifest.json")
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Манифест сохранён: {out_path} ({len(manifest['files'])} файлов)")

if __name__ == "__main__":
    build_manifest()