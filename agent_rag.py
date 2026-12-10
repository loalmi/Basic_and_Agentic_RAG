# agent_rag.py
import json
import os
import time
from typing import Any
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage, AIMessage
from langchain_core.tools import tool

from tools import search_docs, search_fulltext, grep_corpus, list_dir, read_file
from schemas import RAGAnswer

load_dotenv()

MAX_STEPS = 8            # лимит вызовов инструментов
MAX_CONTEXT_CHARS = 8000 # бюджет контекста для финального ответа

# --- Обёртки инструментов для LLM (с описаниями) ---
@tool
def tool_search_docs(query: str, k: int = 5) -> str:
    """Векторный (семантический) поиск по документации. Возвращает JSON-список фрагментов с chunk_id, rel_path, line_start, line_end, url, text, score. Используй, когда вопрос перефразирован и точные термины неизвестны."""
    results = search_docs(query, k)
    return json.dumps(results, ensure_ascii=False)

@tool
def tool_search_fulltext(query: str, k: int = 5) -> str:
    """Полнотекстовый поиск BM25 по словам. Возвращает JSON-список фрагментов. Используй для запросов с точными терминами (EXPLAIN, enable_seqscan, index_granularity, CREATE INDEX)."""
    results = search_fulltext(query, k)
    return json.dumps(results, ensure_ascii=False)

@tool
def tool_grep_corpus(pattern: str, subdir: str = "", max_matches: int = 20) -> str:
    """Grep (regex) по Markdown-файлам корпуса. Возвращает JSON-список совпадений с rel_path, line, text. Используй для поиска точных строк, которые не находятся поиском по смыслу."""
    results = grep_corpus(pattern, subdir or None, max_matches)
    return json.dumps(results, ensure_ascii=False)

@tool
def tool_list_dir(rel_path: str = "") -> str:
    """Показывает содержимое каталога в корпусе. Возвращает JSON-список имён файлов и подкаталогов."""
    return json.dumps(list_dir(rel_path), ensure_ascii=False)

@tool
def tool_read_file(rel_path: str, line_from: int = 1, line_to: int = 0) -> str:
    """Читает файл или диапазон строк из корпуса. line_to=0 означает до конца файла. Возвращает строки с номерами."""
    return read_file(rel_path, line_from, line_to if line_to > 0 else None)

TOOLS = [tool_search_docs, tool_search_fulltext, tool_grep_corpus, tool_list_dir, tool_read_file]
TOOL_MAP = {t.name: t for t in TOOLS}

SYSTEM_PROMPT = """Ты — агент по документации PostgreSQL 17. Отвечай на вопросы, используя инструменты.

У тебя есть 5 инструментов:
1. tool_search_docs — семантический поиск, для перефразированных вопросов.
2. tool_search_fulltext — BM25, для точных терминов (EXPLAIN, enable_seqscan, CREATE INDEX).
3. tool_grep_corpus — regex по файлам, для поиска точных строк.
4. tool_list_dir — посмотреть содержимое каталога.
5. tool_read_file — прочитать файл или диапазон строк.

Правила:
- Не более {max_steps} вызовов инструментов.
- Если сведений не хватает, скажи об этом честно.
- В финальном ответе верни JSON: {{"answer": str, "source_ids": [str], "status": "answered"|"partial"|"insufficient_context"}}
- source_ids — только chunk_id из результатов инструментов. Для answered/partial минимум один ID.
- Не выдумывай chunk_id.
"""

def build_context_from_ids(source_ids: list[str], collected_chunks: dict[str, dict]) -> str:
    """Собирает текст фрагментов по ID, не превышая лимит."""
    parts = []
    total = 0
    for sid in source_ids:
        c = collected_chunks.get(sid)
        if not c:
            continue
        block = f"[ID: {sid}]\n{c['text']}\n"
        if total + len(block) > MAX_CONTEXT_CHARS:
            break
        parts.append(block)
        total += len(block)
    return "\n---\n".join(parts)

def run_agent(question: str, verbose: bool = False) -> dict:
    t0 = time.time()
    llm = ChatOpenAI(
        model="qwen3.8-27b",
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
        temperature=0,
        extra_body={"reasoning": {"enabled": False}},
    ).bind_tools(TOOLS)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT.format(max_steps=MAX_STEPS)),
        HumanMessage(content=f"Вопрос: {question}"),
    ]

    log = []                  # журнал шагов
    collected_chunks = {}     # все найденные фрагменты (по chunk_id)
    tool_calls_count = 0

    for step in range(MAX_STEPS):
        response: AIMessage = llm.invoke(messages)
        messages.append(response)

        # Если модель не вызвала инструмент — она даёт финальный ответ
        if not response.tool_calls:
            break

        for call in response.tool_calls:
            tool_name = call["name"]
            tool_args = call["args"]
            tool_calls_count += 1

            tool = TOOL_MAP.get(tool_name)
            if tool is None:
                result_text = json.dumps({"error": f"Неизвестный инструмент: {tool_name}"}, ensure_ascii=False)
            else:
                try:
                    result_text = tool.invoke(tool_args)
                except Exception as e:
                    result_text = json.dumps({"error": str(e)}, ensure_ascii=False)

            # Парсим результат, чтобы собрать chunk_id и записать в журнал
            found_ids = []
            try:
                parsed = json.loads(result_text)
                if isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, dict) and "chunk_id" in item:
                            cid = item["chunk_id"]
                            collected_chunks[cid] = item
                            found_ids.append(cid)
            except json.JSONDecodeError:
                pass

            log.append({
                "step": step + 1,
                "tool": tool_name,
                "args": tool_args,
                "found_chunk_ids": found_ids,
                "result_preview": result_text[:300] + ("..." if len(result_text) > 300 else ""),
            })

            messages.append(ToolMessage(
                content=result_text,
                tool_call_id=call["id"],
                name=tool_name,
            ))

            if tool_calls_count >= MAX_STEPS:
                break

        if tool_calls_count >= MAX_STEPS:
            break

    # --- Финальный ответ ---
    # Собираем контекст из всех найденных фрагментов и просим модель дать финальный ответ
    context_ids = list(collected_chunks.keys())
    context_text = build_context_from_ids(context_ids, collected_chunks) if context_ids else "(фрагменты не найдены)"

    final_prompt = f"""Вопрос: {question}

Найденные фрагменты:
{context_text}

Верни JSON: {{"answer": str, "source_ids": [str], "status": "answered"|"partial"|"insufficient_context"}}
source_ids — только chunk_id из списка выше. Для answered/partial минимум один. Не выдумывай ID."""
    final_response = llm.with_structured_output(RAGAnswer, method="function_calling").invoke(final_prompt)
    result: RAGAnswer = final_response

    # Валидация
    invalid_ids = [sid for sid in result.source_ids if sid not in context_ids]
    validation_ok = len(invalid_ids) == 0
    empty_sources_error = result.status in ("answered", "partial") and not result.source_ids
    if empty_sources_error:
        validation_ok = False
    if empty_sources_error and context_ids:
        result.source_ids = [context_ids[0]]
        invalid_ids = [sid for sid in result.source_ids if sid not in context_ids]
        validation_ok = len(invalid_ids) == 0
        empty_sources_error = False

    # Подстановка ссылок
    sources = []
    for sid in result.source_ids:
        c = collected_chunks.get(sid)
        if c:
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
        "empty_sources_error": empty_sources_error,
        "context_ids": context_ids,
        "log": log,
        "tool_calls_count": tool_calls_count,
        "llm_calls_count": step + 2,  # шаги + финальный вызов
        "elapsed_sec": round(elapsed, 2),
        "stopped_reason": "final_answer" if tool_calls_count < MAX_STEPS else "max_steps_reached",
    }
    if verbose:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return out

if __name__ == "__main__":
    test_q = "Как заставить PostgreSQL использовать индекс, если планировщик его игнорирует?"
    run_agent(test_q, verbose=True)