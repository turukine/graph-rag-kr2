# Киносправочник на графе знаний

Турукин Егор, ПМ23-4 · Контрольная работа № 2

**[Отчёт и разбор ошибок](REPORT.md) · [Выполненный ноутбук](14_final_qa.ipynb) · [Вопросы с источниками](questions.md) · [Метрики](metrics.csv)**

Обычная Qwen, Vanilla RAG, Graph RAG и Harness RAG проверены на 20 общих тестовых вопросах. На 15 разрешимых вопросах доля полного совпадения составила 0/15, 10/15, 10/15 и 15/15 соответственно. Средние оценки LLM-судьи составили 1,1, 2,3, 2,3 и 3,0 из 4. Здесь результат сильно зависит от ограниченного набора запросов и правил формирования ответа.

![Поиск по двум фильмам в Open WebUI](examples/02.png)

## Быстрая проверка

Рабочая папка — корень распакованного проекта. Для просмотра ноутбука на GitHub скачивать модель не нужно. [Корпус](corpus.jsonl) и [граф](movies.graphml) уже собраны. Полный эксперимент проверен в Windows x64, Python 3.12.4. В PowerShell выполните команды ниже. Секреты не нужны. Скопируйте пример конфигурации только при первом запуске.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
python audit.py
python metrics.py
```

Эти две проверки не вызывают LLM. Для повторного запуска отчёта выберите ядро .venv в Jupyter или VS Code. Для работы API и эксперимента пересоберите локальный индекс из текстов. При первом обращении к Qwen будет скачано около 1,3 ГБ. Можно заранее указать в .env путь METAQA_GGUF к qwen2.5-1.5b-instruct-q5_k_m.gguf. Имя переменной сохранено для совместимости. Локальная генерация настроена в [engine.py](engine.py).

```powershell
python index_movies.py
python server.py
```

## Повторение эксперимента

Запускайте команды после сборки индекса. Они перезаписывают сохранённые результаты. Сначала выполняется dev, затем test. Эталоны использует только оценка. Скрипт engine.py получает из тестового набора тексты вопросов без контекста.

```powershell
python evaluate.py dev
python engine.py
python evaluate.py test
python judge.py
python metrics.py
```

[Результаты LLM](baseline.jsonl) · [Три варианта RAG](results.jsonl) · [Трассы dev](dev.jsonl) · [Диалог](dialog.jsonl) · [Судья](judgments.jsonl) · [Метрики каждого ответа](per_question.csv)

## Сбор корпуса

Для воспроизведения по сохранённому корпусу интернет нужен только для пакетов и весов. При отдельном повторном сборе запустите `python collect.py`, затем `python corpus.py`, `python index_movies.py`, `python gold.py` и `python audit.py`. Сборщик сохраняет HTML в html/ и использует кеш. Тексты отобраны из 42 статей о кино. В [списке источников](sources.json) приведены постоянные ссылки на редакции с историей авторства. Материал участников Википедии сокращён и дополнен карточками, тексты распространяются на условиях [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## Docker для API

Дополнительный вариант для Linux-контейнера. Docker Engine был недоступен при проверке, сборка не тестировалась. Публикуйте порт только на локальном интерфейсе. Образ строит индекс, а при старте загружает модель в отдельный том.

```powershell
docker build -t movie-rag .
docker run --rm -p 127.0.0.1:8765:8765 -v movie-cache:/root/.cache movie-rag
```

## Open WebUI

Оставьте локальный сервер или контейнер запущенным. Во втором окне из корня проекта создайте независимое окружение интерфейса. Настройки ниже рассчитаны на новый локальный экземпляр с одним пользователем.


```powershell
py -3.12 -m venv .ui
.\.ui\Scripts\python.exe -m pip install open-webui==0.14.3
$env:DATA_DIR="$PWD\webui-data"
$env:OPENAI_API_BASE_URL="http://127.0.0.1:8765/v1"
$env:OPENAI_API_KEY="local"
$env:ENABLE_OLLAMA_API="False"
$env:WEBUI_AUTH="False"
$env:OFFLINE_MODE="true"
$env:RAG_EMBEDDING_ENGINE="openai"
$env:ENABLE_TITLE_GENERATION="False"
$env:ENABLE_TAGS_GENERATION="False"
$env:ENABLE_FOLLOW_UP_GENERATION="False"
.\.ui\Scripts\open-webui.exe serve --host 127.0.0.1 --port 8899
```

Откройте http://127.0.0.1:8899 и выберите llm, vanilla-rag, graph-rag или harness-rag. Значение local — техническая строка для локального сервера. Примеры запросов для отдельных чатов

- Кто снял «Snow Dogs»?
- Какой ещё фильм снял режиссёр «Snow Dogs» и в каком году он вышел?
- Кто проверял билеты на первом показе фильма «Beethoven»?

В первом чате можно продолжить вопросом «А в каком году?». Историю учитывает только harness-rag. Журнал api_log.jsonl сохраняется локально. Для остановки каждого сервиса нажмите Ctrl+C в его окне.


