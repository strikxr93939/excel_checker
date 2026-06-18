"""
Агент 1 — Parser
Читает два Excel-файла, извлекает заголовки и данные всех листов.
Возвращает структурированный словарь для следующих агентов.
"""

import pandas as pd
from pathlib import Path


def parse_excel(filepath: str) -> dict:
    """
    Читает Excel-файл и возвращает структуру:
    {
      "sheet_name": {
        "headers": ["col1", "col2", ...],
        "rows": [{"col1": val, ...}, ...]
      }
    }
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {filepath}")

    result = {}
    xl = pd.ExcelFile(filepath)

    for sheet_name in xl.sheet_names:
        df = xl.parse(sheet_name)

        # Убираем полностью пустые строки и столбцы
        df = df.dropna(how="all").dropna(axis=1, how="all")
        df = df.reset_index(drop=True)

        # Приводим заголовки к строкам
        df.columns = [str(col).strip() for col in df.columns]

        result[sheet_name] = {
            "headers": list(df.columns),
            "rows": df.to_dict(orient="records"),
        }

    return result


def run(checked_path: str, reference_path: str) -> dict:
    """
    Запускает парсинг обоих файлов.
    Возвращает dict с ключами 'checked' и 'reference'.
    """
    print(f"[Parser] Читаю проверяемый файл: {checked_path}")
    checked = parse_excel(checked_path)

    print(f"[Parser] Читаю эталонный файл:    {reference_path}")
    reference = parse_excel(reference_path)

    print(f"[Parser] Листов в проверяемом: {list(checked.keys())}")
    print(f"[Parser] Листов в эталонном:   {list(reference.keys())}")

    return {"checked": checked, "reference": reference}
