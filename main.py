"""
Excel Checker — точка входа
Запускает пайплайн: Parser → Mapper → Comparator → Reporter

Использование:
  python main.py --checked data/checked.xlsx --reference data/reference.xlsx
  python main.py --checked data/checked.xlsx --reference data/reference.xlsx --config config.yaml
"""

import argparse
import sys
import yaml
from pathlib import Path

# Добавляем корень проекта в path
sys.path.insert(0, str(Path(__file__).parent))

from agents import parser, mapper, comparator, reporter


def load_config(config_path: str) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_pipeline(checked_path: str, reference_path: str, config_path: str = "config.yaml"):
    print("\n" + "=" * 50)
    print("  Excel Checker — старт")
    print("=" * 50)

    # Загружаем конфиг
    config = load_config(config_path)
    print(f"[Main] Параметры для проверки: {[p['name'] for p in config['parameters']]}")

    # Агент 1: Parser
    print("\n[1/4] Парсинг файлов...")
    parsed_data = parser.run(checked_path, reference_path)

    # Агент 2: Mapper (LLM)
    print("\n[2/4] Семантическое сопоставление колонок...")
    mapping_data = mapper.run(parsed_data, config)

    # Агент 3: Comparator
    print("\n[3/4] Сверка значений...")
    errors = comparator.run(parsed_data, mapping_data, config)
    print(f"[Comparator] Найдено расхождений: {len(errors)}")

    # Reporter
    print("\n[4/4] Формирование отчёта...")
    result = reporter.run(errors, checked_path, reference_path, output_dir="reports")

    print("\n" + "=" * 50)
    status = "✓ Всё в порядке" if result["error_count"] == 0 else f"✗ Найдено ошибок: {result['error_count']}"
    print(f"  Итог: {status}")
    print("=" * 50 + "\n")

    return result


if __name__ == "__main__":
    arg_parser = argparse.ArgumentParser(description="Проверка Excel-файлов по эталону")
    arg_parser.add_argument("--checked",   required=True, help="Путь к проверяемому Excel-файлу")
    arg_parser.add_argument("--reference", required=True, help="Путь к эталонному Excel-файлу")
    arg_parser.add_argument("--config",    default="config.yaml", help="Путь к конфигу (default: config.yaml)")
    args = arg_parser.parse_args()

    run_pipeline(args.checked, args.reference, args.config)
