import json
import pickle
from pathlib import Path
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

MODEL_NAME = "intfloat/multilingual-e5-base"
K = 5

QUESTIONS = [
    "What index type does CREATE INDEX create by default in PostgreSQL?",
    "Как индекс может ускорить выполнение сортировки?",
    "Покажи пример EXPLAIN ANALYZE и объясни, что означают buffers",
]

def load_index(variant):
    index = faiss.read_index(f"storage/indexes/faiss_{variant}.faiss")
    with open(f"storage/indexes/faiss_{variant}_meta.pkl", "rb") as f:
        meta = pickle.load(f)
    return index, meta

def search(index, meta, model, query, k=K):
    q_emb = model.encode([f"query: {query}"], normalize_embeddings=True).astype(np.float32)
    scores, ids = index.search(q_emb, k)
    results = []
    for score, idx in zip(scores[0], ids[0]):
        if idx == -1:
            continue
        chunk = meta[idx]
        results.append({
            "chunk_id": chunk["chunk_id"],
            "score": float(score),
            "rel_path": chunk["rel_path"],
            "lines": f"{chunk['line_start']}-{chunk['line_end']}",
            "preview": chunk["text"][:150].replace("\n", " "),
        })
    return results

def main():
    model = SentenceTransformer(MODEL_NAME)
    indexes = {v: load_index(v) for v in ["fixed", "structural"]}

    for q in QUESTIONS:
        print("=" * 80)
        print(f"ВОПРОС: {q}")
        for variant, (index, meta) in indexes.items():
            print(f"\n--- {variant.upper()} ---")
            for r in search(index, meta, model, q):
                print(f"  [{r['score']:.3f}] {r['chunk_id']} ({r['rel_path']}:{r['lines']})")
                print(f"    {r['preview']}...")

if __name__ == "__main__":
    main()