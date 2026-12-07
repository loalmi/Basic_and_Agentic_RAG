# retriever.py
import json
import pickle
from pathlib import Path
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

MODEL_NAME = "intfloat/multilingual-e5-base"
INDEX_DIR = Path("storage/indexes")

class Retriever:
    def __init__(self, variant: str = "structural"):
        self.model = SentenceTransformer(MODEL_NAME)
        self.index = faiss.read_index(str(INDEX_DIR / f"faiss_{variant}.faiss"))
        with open(INDEX_DIR / f"faiss_{variant}_meta.pkl", "rb") as f:
            self.chunks = pickle.load(f)

    def search(self, query: str, k: int = 5):
        # E5 требует префикс "query: " для вопроса
        q_emb = self.model.encode(
            [f"query: {query}"],
            normalize_embeddings=True,
        ).astype(np.float32)
        scores, ids = self.index.search(q_emb, k)
        results = []
        for score, idx in zip(scores[0], ids[0]):
            if idx == -1:
                continue
            chunk = self.chunks[idx]
            results.append({
                "chunk_id": chunk["chunk_id"],
                "text": chunk["text"],
                "score": float(score),
                "rel_path": chunk["rel_path"],
                "line_start": chunk["line_start"],
                "line_end": chunk["line_end"],
                "url": chunk["url"],
            })
        return results