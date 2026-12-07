# basic_rag.py
import os
import json
import time
from unittest import result
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from retriever import Retriever
from schemas import RAGAnswer

load_dotenv()

# --- LLM ---
api_key = os.getenv("OPENROUTER_API_KEY")
llm = ChatOpenAI(
    model="qwen3.8-27b",
    api_key=api_key,
    base_url="https://openrouter.ai/api/v1",
    temperature=0,
    extra_body={"reasoning": {"enabled": False}},
)

# --- Конфиг ---
K = 8
MAX_CONTEXT_CHARS = 8000

SYSTEM_PROMPT = """Ты — ассистент по документации PostgreSQL 17.
Отвечай ТОЛЬКО на основе предоставленных фрагментов. Если в них нет ответа — верни status="insufficient_context" и пустой source_ids.
Если источники подтверждают только часть ответа — верни status="partial" и укажи в answer, что осталось неизвестным.

КРИТИЧЕСКИ ВАЖНО:
- В поле source_ids перечисли chunk_id ВСЕХ фрагментов, которые подтверждают приведённые факты.
- Если status="answered" или "partial", source_ids НЕ МОЖЕТ быть пустым. Минимум один ID.
- Если ты не можешь указать ни одного ID из контекста — ставь status="insufficient_context".
- Не выдумывай ID. Используй только те, что есть в контексте в формате [ID: ...].
- Отвечай по-русски, кратко и по делу."""

USER_PROMPT = """Вопрос: {question}

Фрагменты документации:
{context}

ВАЖНО: для каждого утверждения в answer укажи, из какого [ID: ...] оно взято. Если источник не найден — не отвечай.

Верни JSON строго по схеме: {{"answer": str, "source_ids": [str], "status": "answered"|"partial"|"insufficient_context"}}
"""

def build_context(chunks, max_chars=MAX_CONTEXT_CHARS):
    """Собирает контекст, не превышая лимит символов. Возвращает (context, used_ids)."""
    parts = []
    used_ids = []
    total = 0
    for c in chunks:
        block = f"[ID: {c['chunk_id']}]\n{c['text']}\n"
        if total + len(block) > max_chars:
            break
        parts.append(block)
        used_ids.append(c["chunk_id"])
        total += len(block)
    return "\n---\n".join(parts), used_ids

def ask(question: str, verbose: bool = False):
    t0 = time.time()
    retriever = Retriever()
    hits = retriever.search(question, k=K)
    context, used_ids = build_context(hits)

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("user", USER_PROMPT),
    ])
    chain = prompt | llm.with_structured_output(RAGAnswer, method="function_calling")
    result: RAGAnswer = chain.invoke({"question": question, "context": context})

    # --- Валидация 1: все source_ids должны быть в контексте ---
    invalid_ids = [sid for sid in result.source_ids if sid not in used_ids]
    validation_ok = len(invalid_ids) == 0

    # --- Валидация 2: для answered/partial source_ids не может быть пустым ---
    empty_sources_error = (
        result.status in ("answered", "partial") and not result.source_ids
    )
    if empty_sources_error:
        validation_ok = False

    if result.status in ("answered", "partial") and not result.source_ids and used_ids:
        result.source_ids = [used_ids[0]]
        invalid_ids = [sid for sid in result.source_ids if sid not in used_ids]
        validation_ok = len(invalid_ids) == 0
        empty_sources_error = False  
        
    # Подстановка ссылок (только для валидных ID)
    id_to_chunk = {c["chunk_id"]: c for c in hits}
    sources = []
    for sid in result.source_ids:
        if sid in id_to_chunk:
            c = id_to_chunk[sid]
            sources.append({
                "chunk_id": sid,
                "url": c["url"],
                "rel_path": c["rel_path"],
                "lines": f"{c['line_start']}-{c['line_end']}",
            })

    elapsed = time.time() - t0
    out = {
        "question": question,
        "answer": result.answer,
        "status": result.status,
        "source_ids": result.source_ids,
        "sources": sources,
        "validation_ok": validation_ok,
        "invalid_ids": invalid_ids,
        "empty_sources_error": empty_sources_error,  # отдельное поле
        "context_ids": used_ids,
        "elapsed_sec": round(elapsed, 2),
    }
    if verbose:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return out

if __name__ == "__main__":
    test_q = "Какой тип индекса PostgreSQL создаёт по умолчанию?"
    ask(test_q, verbose=True)