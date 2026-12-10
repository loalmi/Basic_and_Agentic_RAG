# run_eval_agent.py
import json
import time
from pathlib import Path

from agent_rag import run_agent
from control_questions import CONTROL_QUESTIONS

OUT_PATH = Path("storage/eval_agent.json")

def main():
    results = []
    print(f"Прогон {len(CONTROL_QUESTIONS)} вопросов через агентский RAG...\n")

    for q in CONTROL_QUESTIONS:
        print(f"[{q['id']}] {q['question'][:70]}...")
        t0 = time.time()
        try:
            res = run_agent(q["question"], verbose=False)
        except Exception as e:
            res = {
                "question": q["question"],
                "answer": f"ОШИБКА: {e}",
                "status": "error",
                "source_ids": [],
                "sources": [],
                "validation_ok": False,
                "invalid_ids": [],
                "context_ids": [],
                "log": [],
                "tool_calls_count": 0,
                "llm_calls_count": 0,
                "elapsed_sec": round(time.time() - t0, 2),
                "stopped_reason": "error",
            }
        res["q_id"] = q["id"]
        res["q_type"] = q["type"]
        res["expected_sources"] = q["expected_sources"]
        res["expected_facts"] = q["expected_facts"]
        results.append(res)

        print(f"  status={res['status']}, validation_ok={res['validation_ok']}, "
              f"tool_calls={res['tool_calls_count']}, время={res['elapsed_sec']}s")
        print(f"  stopped_reason={res['stopped_reason']}")
        print(f"  answer: {res['answer'][:100]}...")
        print()

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Результаты сохранены: {OUT_PATH}")

    # --- Сводка ---
    print("\n" + "=" * 60)
    print("СВОДКА")
    print("=" * 60)
    by_status = {}
    for r in results:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
    for st, cnt in by_status.items():
        print(f"  {st}: {cnt}")

    bad_val = [r for r in results if not r["validation_ok"]]
    print(f"  Ошибок валидации source_ids: {len(bad_val)}")

    # Вопросы без ответа
    no_answer = [r for r in results if r["q_type"] == "no_answer"]
    no_answer_ok = [r for r in no_answer if r["status"] in ("insufficient_context", "partial")]
    print(f"  Вопросы без ответа: корректно сообщили о нехватке — {len(no_answer_ok)} из {len(no_answer)}")

    # Время
    times = sorted(r["elapsed_sec"] for r in results if r["status"] != "error")
    if times:
        median = times[len(times) // 2]
        print(f"  Медианное время ответа: {median:.2f} s")

    # Инструменты
    tool_counts = {}
    for r in results:
        for entry in r.get("log", []):
            tool = entry["tool"]
            tool_counts[tool] = tool_counts.get(tool, 0) + 1
    print(f"  Вызовы инструментов: {tool_counts}")

    # Достижение лимита
    max_steps_hit = [r for r in results if r.get("stopped_reason") == "max_steps_reached"]
    print(f"  Достигнут лимит шагов: {len(max_steps_hit)} из {len(results)}")

if __name__ == "__main__":
    main()