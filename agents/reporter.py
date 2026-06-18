"""
Reporter
Форматирует список ошибок от Comparator в читаемый отчёт.
Сохраняет TXT и опционально Excel-файл с подсветкой.
"""

import json
from datetime import datetime
from pathlib import Path


def format_text_report(errors: list, checked_path: str, reference_path: str) -> str:
    now = datetime.now().strftime("%d.%m.%Y %H:%M")
    lines = [
        "=" * 60,
        "  ОТЧЁТ О РАСХОЖДЕНИЯХ",
        "=" * 60,
        f"  Дата:       {now}",
        f"  Проверяемый: {Path(checked_path).name}",
        f"  Эталон:      {Path(reference_path).name}",
        "=" * 60,
        "",
    ]

    if not errors:
        lines += ["  ✓ Расхождений не найдено.", ""]
        return "\n".join(lines)

    lines += [f"  Найдено расхождений: {len(errors)}", ""]

    # Группируем по листам
    by_sheet = {}
    for err in errors:
        sheet = err["sheet"]
        by_sheet.setdefault(sheet, []).append(err)

    for sheet, sheet_errors in by_sheet.items():
        lines += [f"  Лист: {sheet}  ({len(sheet_errors)} ошибок)", "-" * 60]
        for err in sheet_errors:
            if err["error_type"] == "column_not_found":
                lines.append(f"  [!] {err['message']}")
            else:
                row_info = f"строка {err['row']}" if err["row"] else ""
                lines.append(
                    f"  [{row_info}] {err['parameter']}\n"
                    f"       Было:     {err['value_checked']}\n"
                    f"       Ожидалось: {err['value_reference']}"
                )
        lines.append("")

    return "\n".join(lines)


def save_json(errors: list, output_path: str):
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(errors, f, ensure_ascii=False, indent=2)


def run(errors: list, checked_path: str, reference_path: str, output_dir: str = "reports") -> dict:
    Path(output_dir).mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # TXT отчёт
    txt_path = f"{output_dir}/report_{timestamp}.txt"
    report_text = format_text_report(errors, checked_path, reference_path)
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    # JSON для дальнейшей обработки
    json_path = f"{output_dir}/errors_{timestamp}.json"
    save_json(errors, json_path)

    print(report_text)
    print(f"[Reporter] Отчёт сохранён: {txt_path}")
    print(f"[Reporter] JSON сохранён:  {json_path}")

    return {"txt": txt_path, "json": json_path, "error_count": len(errors)}
