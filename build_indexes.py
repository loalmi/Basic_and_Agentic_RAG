import json
import pickle
from pathlib import Path
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

# 1. Загрузка фрагментов
def load_chunks(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

# 2. Построение FAISS индекса
def build_faiss_index(chunks, model, output_path):
    texts = [c["text"] for c in chunks]
    
    print(f"Кодирование {len(texts)} фрагментов...")
    # E5 модели требуют префикс "passage: " для документов
    texts_with_prefix = [f"passage: {t}" for t in texts]
    
    embeddings = model.encode(texts_with_prefix, show_progress_bar=True, normalize_embeddings=True)
    
    # Создаем индекс (Inner Product = косинусное сходство для нормализованных векторов)
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings.astype(np.float32))
    
    # Сохраняем индекс и метаданные
    faiss.write_index(index, str(output_path) + ".faiss")
    with open(str(output_path) + "_meta.pkl", "wb") as f:
        pickle.dump(chunks, f)
        
    print(f"Индекс сохранен: {output_path}.faiss ({index.ntotal} векторов)")

def main():
    model_name = "intfloat/multilingual-e5-base"
    print(f"Загрузка модели {model_name}...")
    model = SentenceTransformer(model_name)
    
    Path("storage/indexes").mkdir(parents=True, exist_ok=True)
    
    # Строим индексы для обоих вариантов
    for variant in ["fixed", "structural"]:
        chunks_path = f"storage/chunks_{variant}.json"
        if not Path(chunks_path).exists():
            print(f"Пропуск: {chunks_path} не найден")
            continue
            
        chunks = load_chunks(chunks_path)
        print(f"\n--- Вариант: {variant.upper()} ({len(chunks)} фрагментов) ---")
        
        output_base = f"storage/indexes/faiss_{variant}"
        build_faiss_index(chunks, model, output_base)

if __name__ == "__main__":
    main()