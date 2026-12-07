import json
import random
from pathlib import Path

CHUNKS_PATH = "storage/chunks_structural.json"
CORPUS_ROOT = Path("corpus")

def load_chunks():
    return json.loads(Path(CHUNKS_PATH).read_text(encoding="utf-8"))

def verify_chunks(chunks, n=3):
    """Берём n случайных фрагментов и сверяем line_start/line_end с реальным файлом."""
    print("=" * 80)
    print(f"ПРОВЕРКА {n} СЛУЧАЙНЫХ ФРАГМЕНТОВ")
    print("=" * 80)
    sample = random.sample(chunks, min(n, len(chunks)))
    for c in sample:
        full_path = CORPUS_ROOT / c["rel_path"]
        lines = full_path.read_text(encoding="utf-8").splitlines()
        actual = "\n".join(lines[c["line_start"] - 1 : c["line_end"]])
        # Сравниваем первые 100 символов — они должны совпадать с началом текста чанка
        text_head = c["text"][:100].strip()
        actual_head = actual[:100].strip()
        match = text_head == actual_head or text_head in actual or actual in c["text"]
        print(f"\n{c['chunk_id']} ({c['rel_path']}:{c['line_start']}-{c['line_end']})")
        print(f"  Совпадение: {'OK' if match else 'РАСХОЖДЕНИЕ'}")
        print(f"  Ожидалось: {text_head[:80]}...")
        print(f"  В файле:   {actual_head[:80]}...")
        print(f"  URL: {c['url']}")

def build_reverse_map(chunks):
    """Строит отображение (rel_path, line) -> список chunk_id."""
    rev = {}
    for c in chunks:
        key = c["rel_path"]
        rev.setdefault(key, []).append(c)
    return rev

def lookup_chunks_by_lines(chunks, rel_path, line_from, line_to):
    """Возвращает все фрагменты, пересекающиеся с диапазоном строк."""
    result = []
    for c in chunks:
        if c["rel_path"] != rel_path:
            continue
        # Пересечение диапазонов [a,b] и [c,d] не пусто, если a <= d и c <= b
        if c["line_start"] <= line_to and line_from <= c["line_end"]:
            result.append(c)
    return result

def demo_lookup(chunks):
    """Демонстрация: ищем фрагменты, покрывающие строку 460 в using-explain.md."""
    print("\n" + "=" * 80)
    print("ДЕМОНСТРАЦИЯ ОБРАТНОГО ОТОБРАЖЕНИЯ")
    print("=" * 80)
    rel_path = "docs/query-plans/14.1-using-explain.md"
    line_from, line_to = 460, 465
    print(f"Grep нашёл текст в {rel_path}, строки {line_from}-{line_to}.")
    print(f"Ищем, каким фрагментам это соответствует:\n")
    found = lookup_chunks_by_lines(chunks, rel_path, line_from, line_to)
    if not found:
        print("  (ничего не найдено — проверьте путь и диапазон)")
    for c in found:
        print(f"  -> {c['chunk_id']}")
        print(f"     строки {c['line_start']}-{c['line_end']}, URL {c['url']}")
        # Показываем, что в этом месте текста
        preview = c["text"][:120].replace("\n", " ")
        print(f"     ...{preview}...")

if __name__ == "__main__":
    chunks = load_chunks()
    verify_chunks(chunks, n=3)
    demo_lookup(chunks)