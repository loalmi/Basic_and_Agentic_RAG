# tools.py
import json
import pickle
import re
from pathlib import Path
from typing import Optional

from retriever import Retriever

CORPUS_ROOT = Path("corpus").resolve()
INDEX_DIR = Path("storage/indexes")
MAX_TOOL_OUTPUT_CHARS = 3000  # лимит выдачи каждого инструмента

# --- Инициализация (один раз) ---
_retriever = None
_bm25 = None
_bm25_chunks = None

def _get_retriever():
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever

def _get_bm25():
    global _bm25, _bm25_chunks
    if _bm25 is None:
        with open(INDEX_DIR / "bm25_structural.pkl", "rb") as f:
            _bm25 = pickle.load(f)
        with open(INDEX_DIR / "bm25_structural_meta.pkl", "rb") as f:
            _bm25_chunks = pickle.load(f)
    return _bm25, _bm25_chunks

def _truncate(text: str, limit: int = MAX_TOOL_OUTPUT_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n...[обрезано, всего {len(text)} символов]"

# --- Инструмент 1: векторный поиск ---
def search_docs(query: str, k: int = 5) -> list[dict]:
    """Векторный поиск по FAISS. Возвращает top-k фрагментов."""
    r = _get_retriever()
    return r.search(query, k=k)

# --- Инструмент 2: полнотекстовый поиск (BM25) ---
def search_fulltext(query: str, k: int = 5) -> list[dict]:
    """BM25-поиск по словам. Возвращает top-k фрагментов."""
    bm25, chunks = _get_bm25()
    tokens = re.findall(r"\w+", query.lower())
    if not tokens:
        return []
    scores = bm25.get_scores(tokens)
    top_idx = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
    results = []
    for i in top_idx:
        if scores[i] <= 0:
            continue
        c = chunks[i]
        results.append({
            "chunk_id": c["chunk_id"],
            "text": c["text"],
            "score": float(scores[i]),
            "rel_path": c["rel_path"],
            "line_start": c["line_start"],
            "line_end": c["line_end"],
            "url": c["url"],
        })
    return results

# --- Инструмент 3: grep по корпусу ---
def grep_corpus(pattern: str, subdir: Optional[str] = None, max_matches: int = 20) -> list[dict]:
    """Ищет regex в Markdown-файлах. Возвращает список совпадений с путём и строками."""
    search_root = CORPUS_ROOT
    if subdir:
        candidate = (CORPUS_ROOT / subdir).resolve()
        if not str(candidate).startswith(str(CORPUS_ROOT)):
            return [{"error": f"Путь {subdir} выходит за пределы корпуса"}]
        search_root = candidate
    if not search_root.exists():
        return [{"error": f"Каталог не существует: {search_root}"}]

    try:
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        return [{"error": f"Неверный regex: {e}"}]

    matches = []
    for md_file in sorted(search_root.rglob("*.md")):
        try:
            lines = md_file.read_text(encoding="utf-8").splitlines()
        except Exception:
            continue
        for lineno, line in enumerate(lines, start=1):
            if regex.search(line):
                matches.append({
                    "rel_path": str(md_file.relative_to(CORPUS_ROOT)).replace("\\", "/"),
                    "line": lineno,
                    "text": line.strip(),
                })
                if len(matches) >= max_matches:
                    break
        if len(matches) >= max_matches:
            break
    return matches

# --- Инструмент 4: навигация ---
def list_dir(rel_path: str = "") -> list[str]:
    """Показывает содержимое каталога в корпусе."""
    target = (CORPUS_ROOT / rel_path).resolve()
    if not str(target).startswith(str(CORPUS_ROOT)):
        return [f"ОШИБКА: путь выходит за пределы корпуса: {rel_path}"]
    if not target.exists():
        return [f"ОШИБКА: каталог не существует: {rel_path}"]
    if not target.is_dir():
        return [f"ОШИБКА: это не каталог: {rel_path}"]
    items = []
    for p in sorted(target.iterdir()):
        suffix = "/" if p.is_dir() else ""
        items.append(p.name + suffix)
    return items

def read_file(rel_path: str, line_from: int = 1, line_to: Optional[int] = None) -> str:
    """Читает файл или диапазон строк из корпуса."""
    target = (CORPUS_ROOT / rel_path).resolve()
    if not str(target).startswith(str(CORPUS_ROOT)):
        return f"ОШИБКА: путь выходит за пределы корпуса: {rel_path}"
    if not target.exists() or not target.is_file():
        return f"ОШИБКА: файл не найден: {rel_path}"
    lines = target.read_text(encoding="utf-8").splitlines()
    if line_to is None:
        line_to = len(lines)
    line_from = max(1, line_from)
    line_to = min(len(lines), line_to)
    chunk = "\n".join(f"{i}: {lines[i-1]}" for i in range(line_from, line_to + 1))
    return _truncate(chunk)