"""
Генератор тестовых Excel-файлов.
Запусти один раз: python data/generate_samples.py
"""

import pandas as pd
from pathlib import Path

Path("data/samples").mkdir(parents=True, exist_ok=True)

# --- Эталонный файл ---
ref_sheet1 = pd.DataFrame({
    "Temperature":     [150, 160, 155, 170, 145, 165, 158, 162, 149, 171],
    "Inlet_Pressure":  [2.5, 2.7, 2.6, 2.8, 2.4, 2.9, 2.6, 2.7, 2.5, 2.8],
    "Flow_Speed":      [10,  12,  11,  13,  9,   14,  11,  12,  10,  13 ],
    "Voltage_Level":   [220, 220, 220, 230, 220, 230, 220, 220, 220, 230],
})

ref_sheet2 = pd.DataFrame({
    "Temperature":     [200, 210, 205, 215, 198, 212, 207, 208, 202, 216],
    "Inlet_Pressure":  [3.0, 3.2, 3.1, 3.3, 2.9, 3.4, 3.1, 3.2, 3.0, 3.3],
    "Flow_Speed":      [15,  17,  16,  18,  14,  19,  16,  17,  15,  18 ],
    "Voltage_Level":   [380, 380, 380, 400, 380, 400, 380, 380, 380, 400],
})

with pd.ExcelWriter("data/samples/reference.xlsx") as writer:
    ref_sheet1.to_excel(writer, sheet_name="Режим_А", index=False)
    ref_sheet2.to_excel(writer, sheet_name="Режим_Б", index=False)

# --- Проверяемый файл (с расхождениями) ---
chk_sheet1 = pd.DataFrame({
    "Темп_нагр_C":    [150, 160, 155, 999, 145, 165, 158, 162, 149, 171],  # ошибка в строке 4
    "Давл_вход_бар":  [2.5, 2.7, 2.6, 2.8, 2.4, 2.9, 2.6, 2.7, 2.5, 2.8],
    "Скор_потока":    [10,  12,  11,  13,  9,   14,  11,  12,  10,  13 ],
    "Ур_напряж_В":    [220, 220, 220, 230, 220, 230, 220, 999, 220, 230],  # ошибка в строке 8
})

chk_sheet2 = pd.DataFrame({
    "Темп_нагр_C":    [200, 210, 205, 215, 198, 212, 207, 208, 202, 216],
    "Давл_вход_бар":  [3.0, 3.2, 3.1, 3.3, 2.9, 3.4, 3.1, 3.2, 3.0, 3.3],
    "Скор_потока":    [15,  17,  16,  18,  14,  19,  888, 17,  15,  18 ],  # ошибка в строке 7
    "Ур_напряж_В":    [380, 380, 380, 400, 380, 400, 380, 380, 380, 400],
})

with pd.ExcelWriter("data/samples/checked.xlsx") as writer:
    chk_sheet1.to_excel(writer, sheet_name="Режим_А", index=False)
    chk_sheet2.to_excel(writer, sheet_name="Режим_Б", index=False)

print("✓ Файлы созданы:")
print("  data/samples/reference.xlsx")
print("  data/samples/checked.xlsx")
print("\nЗапусти проверку:")
print("  python main.py --checked data/samples/checked.xlsx --reference data/samples/reference.xlsx")
