# run_eval.py
import json
import time
from pathlib import Path

from basic_rag import ask
from control_questions import CONTROL_QUESTIONS

OUT_PATH = Path("storage/eval_basic.json")

def main():
    results = []
    print(f"Прогон {len(CONTROL_QUESTIONS)} вопросов через базовый RAG...\n")

    for q in CONTROL_QUESTIONS:
        print(f"[{q['id']}] {q['question'][:70]}...")
        t0 = time.time()
        try:
            res = ask(q["question"], verbose=False)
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
                "elapsed_sec": round(time.time() - t0, 2),
            }
        res["q_id"] = q["id"]
        res["q_type"] = q["type"]
        res["expected_sources"] = q["expected_sources"]
        res["expected_facts"] = q["expected_facts"]
        results.append(res)

        # краткий вывод
        print(f"  status={res['status']}, validation_ok={res['validation_ok']}, "
              f"source_ids={res['source_ids']}, время={res['elapsed_sec']}s")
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
    for r in bad_val:
        print(f"    - {r['q_id']}: invalid_ids={r['invalid_ids']}")

    # Для вопросов без ответа: сколько раз система корректно сообщила о нехватке данных
    no_answer = [r for r in results if r["q_type"] == "no_answer"]
    no_answer_ok = [r for r in no_answer if r["status"] in ("insufficient_context", "partial")]
    print(f"  Вопросы без ответа: корректно сообщили о нехватке — {len(no_answer_ok)} из {len(no_answer)}")

    # Медианное время
    times = sorted(r["elapsed_sec"] for r in results if r["status"] != "error")
    if times:
        median = times[len(times) // 2]
        print(f"  Медианное время ответа: {median:.2f} s")

if __name__ == "__main__":
    main()