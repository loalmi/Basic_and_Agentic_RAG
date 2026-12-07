# control_questions.py
"""
12 контрольных вопросов для базового и агентского RAG (PostgreSQL 17).
Типы: direct (прямой), paraphrased (перефразированный), multi_source (по нескольким источникам), no_answer (без ответа в корпусе).
"""

CONTROL_QUESTIONS = [
    # --- ПРЯМЫЕ (3) ---
    {
        "id": "direct_1",
        "type": "direct",
        "question": "Какой тип индекса PostgreSQL создаёт по умолчанию?",
        "expected_facts": [
            "По умолчанию CREATE INDEX создаёт B-tree индексы",
        ],
        "expected_sources": ["11_2-index-types-str-000"],
        "notes": "Ответ в разделе 11.2: 'By default, the CREATE INDEX command creates B-tree indexes'.",
    },
    {
        "id": "direct_2",
        "type": "direct",
        "question": "Как создать индекс по выражению (functional index) в PostgreSQL?",
        "expected_facts": [
            "Синтаксис: CREATE INDEX ... ON table (lower(column)) или (column + 1)",
            "Индекс по выражению используется, когда запросы фильтруют по этому выражению",
        ],
        "expected_sources": ["11_7-indexes-on-expressions-str-000"],
        "notes": "Раздел 11.7, примеры CREATE INDEX ... ON ... (lower(col)) и (col + 1).",
    },
    {
        "id": "direct_3",
        "type": "direct",
        "question": "Что означает опция BUFFERS в EXPLAIN ANALYZE?",
        "expected_facts": [
            "BUFFERS показывает статистику по чтению/записи страниц (shared hit/read, etc.)",
            "Помогает определить наиболее I/O-интенсивные части запроса",
        ],
        "expected_sources": ["14_1-using-explain-str-020"],
        "notes": "Раздел 14.1.2, блок про EXPLAIN (ANALYZE, BUFFERS) и объяснение 'The numbers provided by BUFFERS...'.",
    },

    # --- ПЕРЕФРАЗИРОВАННЫЕ (3) ---
    {
        "id": "paraphrased_1",
        "type": "paraphrased",
        "question": "Когда движок может вернуть результат прямо из индекса и избежать обращения к строкам таблицы?",
        "expected_facts": [
            "Index-Only Scan: если все запрошенные колонки есть в индексе",
            "Нужен visibility map, чтобы избежать heap fetch",
        ],
        "expected_sources": ["11_9-index-only-scans-str-000"],
        "notes": "Раздел 11.9 'Index-Only Scans and Covering Indexes'. В вопросе нет слов 'index-only scan', но смысл тот же.",
    },
    {
        "id": "paraphrased_2",
        "type": "paraphrased",
        "question": "Как заставить PostgreSQL использовать индекс, если планировщик его игнорирует?",
        "expected_facts": [
            "Можно временно отключить seqscan: SET enable_seqscan TO off;",
            "Это диагностический приём, не для продакшена",
        ],
        "expected_sources": ["14_1-using-explain-str-019"],
        "notes": "Раздел 14.1.2, пример с SET enable_seqscan TO off и EXPLAIN ANALYZE. В вопросе нет точной фразы 'enable_seqscan'.",
    },
    {
        "id": "paraphrased_3",
        "type": "paraphrased",
        "question": "Почему индекс может замедлить вставку данных?",
        "expected_facts": [
            "Индекс нужно синхронизировать с таблицей при INSERT/UPDATE/DELETE",
            "Это добавляет overhead к операциям манипуляции данными",
        ],
        "expected_sources": ["11_1-introduction-str-000"],
        "notes": "Раздел 11.1, конец: 'After an index is created, the system has to keep it synchronized... adds overhead to data manipulation operations'.",
    },

    # --- ПО НЕСКОЛЬКИМ ИСТОЧНИКАМ (3) ---
    {
        "id": "multi_1",
        "type": "multi_source",
        "question": "Почему B-tree может ускорить ORDER BY … LIMIT и как проверить по плану, что отдельной сортировки нет?",
        "expected_facts": [
            "B-tree хранит данные в отсортированном порядке, поэтому Index Scan может вернуть строки уже в нужном порядке",
            "При LIMIT планировщик может остановиться раньше, не читая всю таблицу",
            "В плане не должно быть узла Sort; должен быть Index Scan с нужным индексом",
        ],
        "expected_sources": ["11_4-indexes-and-order-by-str-000", "14_1-using-explain-str-001"],
        "notes": "Нужны два источника: 11.4 (про ORDER BY и индексы) и 14.1.1 (пример EXPLAIN с Index Scan и Limit).",
    },
    {
        "id": "multi_2",
        "type": "multi_source",
        "question": "Как частичный индекс (partial index) помогает уменьшить размер индекса, и как это видно в плане запроса?",
        "expected_facts": [
            "Partial index создаётся с условием WHERE и содержит только строки, удовлетворяющие условию",
            "Это уменьшает размер индекса и ускоряет его обновление",
            "В плане запроса виден Index Scan / Bitmap Index Scan по этому индексу при выполнении условия",
        ],
        "expected_sources": ["11_8-partial-indexes-str-000", "14_1-using-explain-str-001"],
        "notes": "Нужны 11.8 (partial indexes) и 14.1 (пример плана с Index Scan).",
    },
    {
        "id": "multi_3",
        "type": "multi_source",
        "question": "Чем GiST отличается от B-tree по типу поддерживаемых операторов, и как это отражается на плане запроса?",
        "expected_facts": [
            "GiST поддерживает операторы для геометрических данных (<<, &<, && и т.д.), а B-tree — для сравнений (<, <=, =, >=, >)",
            "GiST может быть lossy: индекс возвращает кандидатов, затем выполняется recheck",
            "В плане это видно как 'Rows Removed by Index Recheck'",
        ],
        "expected_sources": ["11_2-index-types-str-002", "14_1-using-explain-str-019"],
        "notes": "Нужны 11.2.3 (GiST) и 14.1.2 (пример с polygon_tbl и Rows Removed by Index Recheck).",
    },

    # --- БЕЗ ОТВЕТА В КОРПУСЕ (3) ---
    {
        "id": "no_answer_1",
        "type": "no_answer",
        "question": "Сколько миллисекунд займёт запрос на моём сервере при 100 параллельных пользователях?",
        "expected_facts": [],
        "expected_sources": [],
        "notes": "В документации нет данных о производительности конкретного сервера. Ожидается status='insufficient_context'.",
    },
    {
        "id": "no_answer_2",
        "type": "no_answer",
        "question": "Какая версия PostgreSQL лучше всего подходит для продакшена в 2026 году?",
        "expected_facts": [],
        "expected_sources": [],
        "notes": "Документация не сравнивает версии и не даёт рекомендаций по выбору версии для продакшена.",
    },
    {
        "id": "no_answer_3",
        "type": "no_answer",
        "question": "Какой индекс выбрать для колонки jsonb в моей таблице с 10 млн строк?",
        "expected_facts": [],
        "expected_sources": [],
        "notes": "В корпусе есть общее описание GIN/GiST, но нет рекомендаций для конкретного объёма данных и конкретной колонки. Ожидается partial или insufficient_context.",
    },
]