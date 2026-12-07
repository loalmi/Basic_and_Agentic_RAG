import json
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter, MarkdownHeaderTextSplitter
import re

# Читает manifest.json.
# Проходится по каждому файлу.
# Сделает Вариант A (Fixed size) и Вариант B (Markdown headers).
# Сохранит результаты в два JSON-файла: chunks_fixed.json и chunks_structural.json

def get_line_numbers(text: str, start_idx: int, end_idx: int) -> tuple[int, int]:
    """Вычисляет номера строк по символьным индексам."""
    line_start = text.count('\n', 0, start_idx) + 1
    line_end = text.count('\n', 0, end_idx) + 1
    return line_start, line_end

def chunk_fixed(text: str, rel_path: str, url: str, file_id_prefix: str):
    """Вариант А: Фиксированный размер"""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        add_start_index=True, # Важно: сохраняет позицию символа
    )
    chunks = splitter.create_documents([text])
    
    result = []
    for i, chunk in enumerate(chunks):
        start_idx = chunk.metadata["start_index"]
        end_idx = start_idx + len(chunk.page_content)
        line_start, line_end = get_line_numbers(text, start_idx, end_idx)
        
        result.append({
            "chunk_id": f"{file_id_prefix}-fix-{i:03d}",
            "text": chunk.page_content,
            "source_type": "documentation",
            "rel_path": rel_path,
            "line_start": line_start,
            "line_end": line_end,
            "url": url
        })
    return result

def chunk_structural(text: str, rel_path: str, url: str, file_id_prefix: str, max_chunk_size: int = 2000):
    """Вариант B: По структуре заголовков с дополнительной нарезкой больших разделов"""
    
    # 1. Находим все заголовки и их позиции
    header_pattern = re.compile(r'^(#{1,3})\s+(.+)$', re.MULTILINE)
    matches = list(header_pattern.finditer(text))
    
    # Сплиттер для больших кусков
    fallback_splitter = RecursiveCharacterTextSplitter(
        chunk_size=max_chunk_size,
        chunk_overlap=200,
        add_start_index=True,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    
    result = []
    current_start = 0
    
    for i, match in enumerate(matches):
        if i == 0 and match.start() > 0:
            current_start = match.start()
            continue

        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        chunk_text = text[current_start:end].strip()
        
        if not chunk_text:
            current_start = end
            continue
        
        # Если фрагмент маленький — просто добавляем
        if len(chunk_text) <= max_chunk_size:
            line_start = text.count('\n', 0, current_start) + 1
            line_end = text.count('\n', 0, end) + 1
            result.append({
                "chunk_id": f"{file_id_prefix}-str-{len(result):03d}",
                "text": chunk_text,
                "source_type": "documentation",
                "rel_path": rel_path,
                "line_start": line_start,
                "line_end": line_end,
                "url": url
            })
        else:
            # Если фрагмент большой — режем дальше
            sub_chunks = fallback_splitter.create_documents([chunk_text])
            for j, sub in enumerate(sub_chunks):
                # Вычисляем строки для подфрагмента
                sub_start = current_start + sub.metadata.get("start_index", 0)
                sub_end = sub_start + len(sub.page_content)
                line_start = text.count('\n', 0, sub_start) + 1
                line_end = text.count('\n', 0, sub_end) + 1
                
                result.append({
                    "chunk_id": f"{file_id_prefix}-str-{len(result):03d}",
                    "text": sub.page_content,
                    "source_type": "documentation",
                    "rel_path": rel_path,
                    "line_start": line_start,
                    "line_end": line_end,
                    "url": url
                })
                
        current_start = end
        
    # Если в файле не было заголовков
    if not result and text.strip():
        result.append({
            "chunk_id": f"{file_id_prefix}-str-000",
            "text": text.strip(),
            "source_type": "documentation",
            "rel_path": rel_path,
            "line_start": 1,
            "line_end": text.count('\n') + 1,
            "url": url
        })
        
    return result

def main():
    manifest = json.loads(Path("corpus/manifest.json").read_text(encoding="utf-8"))
    
    fixed_chunks = []
    structural_chunks = []
    
    for file_info in manifest["files"]:
        rel_path = file_info["rel_path"]
        full_path = Path("corpus") / rel_path
        text = full_path.read_text(encoding="utf-8")
        
        # Префикс для ID (например, 11_2 из 11.2-index-types.md)
        file_id_prefix = rel_path.split("/")[-1].replace(".md", "").replace(".", "_")
        
        # Запускаем оба сплиттера
        fixed_chunks.extend(chunk_fixed(text, rel_path, file_info["url"], file_id_prefix))
        structural_chunks.extend(chunk_structural(text, rel_path, file_info["url"], file_id_prefix))

    # Сохраняем результаты
    Path("storage").mkdir(exist_ok=True)
    
    Path("storage/chunks_fixed.json").write_text(
        json.dumps(fixed_chunks, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    Path("storage/chunks_structural.json").write_text(
        json.dumps(structural_chunks, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    
    print(f"Вариант А (Fixed): {len(fixed_chunks)} фрагментов")
    print(f"Вариант B (Structural): {len(structural_chunks)} фрагментов")

if __name__ == "__main__":
    main()