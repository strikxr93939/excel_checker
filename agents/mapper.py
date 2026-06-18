"""
Агент 2 — Mapper (Llama 8B через Ollama)
Семантически сопоставляет колонки проверяемого файла с эталоном
согласно параметрам из конфига.
Возвращает mapping.json: {"лист": {"колонка_проверяемого": "колонка_эталона"}}
"""

import json
import requests


SYSTEM_PROMPT = """Ты — инструмент сопоставления колонок таблиц.
Твоя задача: найти в двух списках заголовков колонки с одинаковым смыслом.
Названия могут быть разными, но обозначать одно и то же.

Отвечай ТОЛЬКО валидным JSON без пояснений, без markdown-блоков.
Формат ответа:
{
  "mapping": {
    "название из checked": "название из reference",
    ...
  },
  "not_found": ["параметры которые не удалось сопоставить"]
}"""


def build_prompt(param_names: list, checked_headers: list, reference_headers: list) -> str:
    return f"""Параметры для проверки (ищи их смысл в обоих списках):
{json.dumps(param_names, ensure_ascii=False, indent=2)}

Заголовки проверяемого файла:
{json.dumps(checked_headers, ensure_ascii=False, indent=2)}

Заголовки эталонного файла:
{json.dumps(reference_headers, ensure_ascii=False, indent=2)}

Сопоставь заголовки по смыслу. Верни только JSON."""


def call_ollama(prompt: str, config: dict) -> str:
    url = f"{config['ollama']['base_url']}/api/chat"
    payload = {
        "model": config["ollama"]["model"],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "options": {"temperature": 0},  # детерминированный вывод
    }
    response = requests.post(url, json=payload, timeout=60)
    response.raise_for_status()
    return response.json()["message"]["content"]


def parse_llm_response(raw: str) -> dict:
    """Безопасно парсим JSON из ответа LLM."""
    # На случай если модель всё же обернула в ```json ... ```
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("```")[1]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    return json.loads(cleaned.strip())


def run(parsed_data: dict, config: dict) -> dict:
    """
    Для каждого листа строит маппинг колонок через LLM.
    Возвращает:
    {
      "sheet_name": {
        "mapping": {"checked_col": "reference_col"},
        "not_found": [...]
      }
    }
    """
    param_names = [p["name"] for p in config["parameters"]]
    checked_sheets = parsed_data["checked"]
    reference_sheets = parsed_data["reference"]

    result = {}

    for sheet_name, checked_sheet in checked_sheets.items():
        # Ищем соответствующий лист в эталоне (по имени или берём первый)
        ref_sheet = reference_sheets.get(sheet_name) or next(iter(reference_sheets.values()))

        checked_headers = checked_sheet["headers"]
        reference_headers = ref_sheet["headers"]

        print(f"[Mapper] Лист '{sheet_name}': отправляю запрос к LLM...")
        prompt = build_prompt(param_names, checked_headers, reference_headers)

        try:
            raw_response = call_ollama(prompt, config)
            mapping_data = parse_llm_response(raw_response)
            result[sheet_name] = mapping_data
            print(f"[Mapper] Лист '{sheet_name}': сопоставлено {len(mapping_data.get('mapping', {}))} колонок")
            if mapping_data.get("not_found"):
                print(f"[Mapper] Не найдено: {mapping_data['not_found']}")
        except Exception as e:
            print(f"[Mapper] Ошибка для листа '{sheet_name}': {e}")
            result[sheet_name] = {"mapping": {}, "not_found": param_names, "error": str(e)}

    return result
