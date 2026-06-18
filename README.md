# Excel Checker

Агентный пайплайн для сверки Excel-файлов с эталоном.
Использует Llama 8B (через Ollama) для семантического сопоставления колонок.

## Архитектура

```
Excel (проверяемый) ──┐
Excel (эталон)     ──┤── [Parser] ──► [Mapper / Llama 8B] ──► [Comparator] ──► [Reporter]
config.yaml        ──┘
```

| Агент        | Технология     | Задача                                              |
|--------------|----------------|-----------------------------------------------------|
| Parser       | pandas         | Читает оба файла, извлекает структуру               |
| Mapper       | Llama 8B/Ollama| Сопоставляет колонки по смыслу согласно конфигу     |
| Comparator   | Python         | Сверяет значения по маппингу, собирает ошибки       |
| Reporter     | Python         | Формирует TXT + JSON отчёт                          |

## Быстрый старт

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Установка и запуск Ollama

```bash
# Установить Ollama: https://ollama.com
ollama pull llama3:8b
ollama serve
```

### 3. Настройка параметров проверки

Отредактируй `config.yaml`:

```yaml
parameters:
  - name: "температура нагрева"
    required: true
  - name: "давление на входе"
    required: true
```

### 4. Генерация тестовых файлов (опционально)

```bash
python data/generate_samples.py
```

### 5. Запуск проверки

```bash
python main.py --checked data/samples/checked.xlsx --reference data/samples/reference.xlsx
```

Отчёты сохраняются в папку `reports/`.

## Структура проекта

```
excel_checker/
├── main.py                  # Точка входа
├── config.yaml              # Параметры проверки и настройки
├── requirements.txt
├── agents/
│   ├── parser.py            # Агент 1: чтение файлов
│   ├── mapper.py            # Агент 2: семантический маппинг (LLM)
│   ├── comparator.py        # Агент 3: сверка значений
│   └── reporter.py          # Форматирование отчёта
├── data/
│   ├── generate_samples.py  # Генератор тестовых файлов
│   └── samples/             # Тестовые Excel-файлы
└── reports/                 # Выходные отчёты
```

## Конфигурация

| Параметр             | Описание                                    | По умолчанию |
|----------------------|---------------------------------------------|--------------|
| `parameters`         | Список параметров для проверки              | —            |
| `numeric_tolerance`  | Допустимое отклонение числ. значений (%)    | 0.0          |
| `case_sensitive`     | Чувствительность к регистру                 | false        |
| `ollama.model`       | Модель для маппинга                         | llama3:8b    |
| `ollama.base_url`    | Адрес Ollama API                            | localhost:11434 |
