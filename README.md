# Basic and Agentic RAG - PostgreSQL 17

Лабораторная работа № 2: базовый и агентский RAG по официальной документации PostgreSQL 17.

## Что это

Ассистент отвечает на русскоязычные вопросы по технической документации PostgreSQL 17 и указывает источники. Реализованы два режима:

- **Базовый RAG** — один векторный поиск top-k по исходному вопросу, один вызов LLM.
- **Агентский RAG** — агент сам выбирает способ поиска (векторный, полнотекстовый, grep, навигация по папкам), может менять его по ходу работы и останавливается по лимиту шагов.

## Корпус

14 страниц официальной документации PostgreSQL 17 с префиксом `/docs/17/`:

- 13 страниц главы [Indexes](https://www.postgresql.org/docs/17/indexes.html) (разделы 11.1–11.12).
- 1 страница [14.1. Using EXPLAIN](https://www.postgresql.org/docs/17/using-explain.html).

Полный список URL — в `corpus/manifest.json`. Дата загрузки: 2026-12-07.

## Структура проекта

```text
.
├── convert_to_markdown.py     # HTML → Markdown (вырезает основной контент)
├── build_manifest.py          # манифест с URL и датой загрузки
├── chunk_corpus.py            # нарезка двумя способами (fixed / structural)
├── build_indexes.py           # векторные индексы FAISS
├── build_bm25.py              # полнотекстовый индекс BM25
├── verify_and_lookup.py       # проверка метаданных и обратное отображение (путь+строки → chunk_id)
├── compare_chunking.py        # сравнение двух вариантов нарезки
│
├── retriever.py               # векторный поиск (FAISS + multilingual-e5-base)
├── schemas.py                 # Pydantic-схема RAGAnswer
├── basic_rag.py               # базовый RAG
├── tools.py                   # 5 инструментов для агента
├── agent_rag.py               # цикл агентского RAG
│
├── control_questions.py       # 12 контрольных вопросов
├── run_eval.py                # прогон базового RAG на 12 вопросах
├── run_eval_agent.py          # прогон агентского RAG на 12 вопросах
│
├── corpus/                    # Markdown-файлы и manifest.json
├── storage/                   # индексы и результаты прогонов (в .gitignore)
└── raw_html/                  # исходный HTML (в .gitignore)
```

## Модели и зависимости

- **Энкодер**: ```intfloat/multilingual-e5-base``` (поддерживает русский и английский).

- **LLM**: ```qwen3.8-27b``` через OpenRouter (OpenAI-совместимый API).

- **Векторный поиск**: FAISS (```faiss-cpu```).

- **Полнотекстовый поиск**: BM25 (```rank_bm25```).

- **Конвертация**: ```markdownify```, ```beautifulsoup4```, ```lxml```.

Полный список зависимостей — в requirements.txt.

## Установка

```text
# 1. Виртуальное окружение
conda create -n lab2_env python=3.10 -y
conda activate lab2_env

# 2. PyTorch для CPU (важно — до sentence-transformers)
pip install torch --index-url https://download.pytorch.org/whl/cpu

# 3. Остальные зависимости
pip install -r requirements.txt
```

## Переменные окружения
Создайте ```.env``` в корне проекта:
 ```
 OPENROUTER_API_KEY=sk-or-v1-...
 ```
 Ключ можно получить на https://openrouter.ai/keys. Файл .env не коммитится (в .gitignore).

 ## Запуск
 ## 1. Подготовка корпуса (один раз)
 ```
 # Скачать 14 HTML-страниц (пример для bash/Git Bash)
wget --continue --page-requisites --convert-links --adjust-extension \
  --no-parent --limit-rate=200k \
  -P raw_html/ \
  https://www.postgresql.org/docs/17/indexes.html \
  https://www.postgresql.org/docs/17/indexes-intro.html \
  https://www.postgresql.org/docs/17/indexes-types.html \
  # ... остальные 11 URL см. в README или corpus/manifest.json

# Конвертировать в Markdown
python convert_to_markdown.py

# Создать манифест
python build_manifest.py

# Нарезать двумя способами
python chunk_corpus.py

# Построить векторные индексы (structural — выбранный вариант)
python build_indexes.py structural

# Построить полнотекстовый индекс BM25
python build_bm25.py

# Проверить метаданные и обратное отображение
python verify_and_lookup.py
```

## 2. Базовый RAG
```
# Один тестовый вопрос
python basic_rag.py

# Прогон 12 контрольных вопросов
python run_eval.py
```
Результаты сохраняются в ```storage/eval_basic.json```.

## 3. Агентский RAG
```
# Один тестовый вопрос
python agent_rag.py

# Прогон 12 контрольных вопросов (6–10 минут)
python run_eval_agent.py
```
Результаты сохраняются в ```storage/eval_agent.json```.

## Конфигурация
В ```basic_rag.py``` и ```agent_rag.py```:

- ```K = 8``` — количество фрагментов для векторного поиска в базовом режиме.

- ```MAX_CONTEXT_CHARS = 8000``` — бюджет контекста для финального ответа.

- ```MAX_STEPS = 8``` — лимит вызовов инструментов в агентском режиме (в ```agent_rag.py```).

В ```tools.py```:

- ```MAX_TOOL_OUTPUT_CHARS = 3000``` — лимит выдачи каждого инструмента.

- Все файловые операции ограничены ```CORPUS_ROOT``` (защита от выхода за пределы корпуса).

## Результаты прогонов

| Метрика | Базовый RAG | Агентский RAG |
|---|---|---|
| `answered` | 4 | 6 |
| `partial` | 1 | 2 |
| `insufficient_context` | 7 | 4 |
| Ошибок валидации `source_ids` | 0 | 0 |
| Вопросы без ответа (корректно) | 3/3 | 3/3 |
| Медианное время ответа | 6.18 с | 7.74 с |
| Достигнут лимит шагов | — | 7 из 12 |
