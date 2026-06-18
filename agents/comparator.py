"""
Агент 3 — Comparator (чистый Python)
Сверяет значения проверяемого файла с эталоном по маппингу от Mapper.
Собирает список расхождений.
"""


def normalize_value(val, case_sensitive: bool = False):
    """Нормализует значение для сравнения."""
    if val is None:
        return None
    # Числа с плавающей точкой
    if isinstance(val, float):
        return round(val, 6)
    s = str(val).strip()
    if not case_sensitive:
        s = s.lower()
    return s


def values_match(val_checked, val_reference, tolerance: float, case_sensitive: bool) -> bool:
    """Проверяет совпадение двух значений с учётом допуска для чисел."""
    # Оба пустые
    if val_checked is None and val_reference is None:
        return True

    # Числовое сравнение с допуском
    try:
        a = float(str(val_checked).strip())
        b = float(str(val_reference).strip())
        if tolerance == 0.0:
            return a == b
        return abs(a - b) / max(abs(b), 1e-9) * 100 <= tolerance
    except (ValueError, TypeError):
        pass

    # Строковое сравнение
    return normalize_value(val_checked, case_sensitive) == normalize_value(val_reference, case_sensitive)


def run(parsed_data: dict, mapping_data: dict, config: dict) -> list:
    """
    Сверяет значения и возвращает список ошибок:
    [
      {
        "sheet": "Лист1",
        "row": 3,
        "parameter": "температура нагрева",
        "checked_col": "Темп_нагр",
        "reference_col": "Temperature",
        "value_checked": "150",
        "value_reference": "160",
      },
      ...
    ]
    """
    tolerance = config.get("numeric_tolerance", 0.0)
    case_sensitive = config.get("case_sensitive", False)
    required_params = {p["name"] for p in config["parameters"] if p.get("required", True)}

    errors = []
    checked_sheets = parsed_data["checked"]
    reference_sheets = parsed_data["reference"]

    for sheet_name, sheet_mapping in mapping_data.items():
        col_mapping = sheet_mapping.get("mapping", {})
        not_found = sheet_mapping.get("not_found", [])

        # Ошибки: обязательные параметры не найдены в маппинге
        for param in not_found:
            if param in required_params:
                errors.append({
                    "sheet": sheet_name,
                    "row": None,
                    "parameter": param,
                    "checked_col": None,
                    "reference_col": None,
                    "value_checked": None,
                    "value_reference": None,
                    "error_type": "column_not_found",
                    "message": f"Параметр '{param}' не найден ни в одном файле",
                })

        if not col_mapping:
            continue

        checked_rows = checked_sheets.get(sheet_name, {}).get("rows", [])
        ref_sheet = reference_sheets.get(sheet_name) or next(iter(reference_sheets.values()))
        ref_rows = ref_sheet.get("rows", [])

        # Сравниваем строки по индексу
        max_rows = max(len(checked_rows), len(ref_rows))

        for i in range(max_rows):
            checked_row = checked_rows[i] if i < len(checked_rows) else {}
            ref_row = ref_rows[i] if i < len(ref_rows) else {}

            for checked_col, ref_col in col_mapping.items():
                val_checked = checked_row.get(checked_col)
                val_reference = ref_row.get(ref_col)

                if not values_match(val_checked, val_reference, tolerance, case_sensitive):
                    errors.append({
                        "sheet": sheet_name,
                        "row": i + 2,  # +2: строка 1 = заголовок, индексация с 1
                        "parameter": next(
                            (p["name"] for p in config["parameters"]
                             if p["name"].lower() in checked_col.lower()
                             or p["name"].lower() in ref_col.lower()),
                            checked_col,
                        ),
                        "checked_col": checked_col,
                        "reference_col": ref_col,
                        "value_checked": val_checked,
                        "value_reference": val_reference,
                        "error_type": "value_mismatch",
                        "message": f"Значение не совпадает: '{val_checked}' ≠ '{val_reference}'",
                    })

    return errors
