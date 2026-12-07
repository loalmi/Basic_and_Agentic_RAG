import json
import pickle
import re
from pathlib import Path
from rank_bm25 import BM25Okapi

def tokenize(text: str):
    # Простая токенизация: приводим к нижнему регистру и разбиваем по словам
    return re.findall(r'\w+', text.lower())

def main():
    chunks_path = "storage/chunks_structural.json"
    chunks = json.loads(Path(chunks_path).read_text(encoding="utf-8"))
    
    # Готовим корпус для BM25
    tokenized_corpus = [tokenize(c["text"]) for c in chunks]
    
    print(f"Построение BM25 индекса для {len(chunks)} фрагментов...")
    bm25 = BM25Okapi(tokenized_corpus)
    
    # Сохраняем индекс и метаданные
    output_dir = Path("storage/indexes")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    with open(output_dir / "bm25_structural.pkl", "wb") as f:
        pickle.dump(bm25, f)
    with open(output_dir / "bm25_structural_meta.pkl", "wb") as f:
        pickle.dump(chunks, f)
        
    print(f"BM25 индекс сохранен: {output_dir / 'bm25_structural.pkl'}")
    
    # Быстрая проверка: ищем по слову EXPLAIN
    query = "EXPLAIN buffers"
    tokenized_query = tokenize(query)
    top_docs = bm25.get_top_n(tokenized_query, chunks, n=3)
    
    print(f"\nПроверка поиска по запросу '{query}':")
    for i, doc in enumerate(top_docs):
        print(f"  [{i+1}] {doc['chunk_id']} ({doc['rel_path']}:{doc['line_start']}-{doc['line_end']})")

if __name__ == "__main__":
    main()