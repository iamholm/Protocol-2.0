# -*- coding: utf-8 -*-
"""
Обновление шаблонов 18.10: замена хардкоженной фабулы на плейсхолдер
"""
from docx import Document
from pathlib import Path
import re

templates_dir = Path("templates")

# Старый текст, который нужно заменить (регулярка для гибкости)
# Ищем текст от "Установлено" до конца предложения о нарушении ФЗ-115
old_pattern_ru = r"Установлено, что [^\.]+\."

# Новый текст с плейсхолдером
new_text = "{{work_permit_violation_fabula}}"

templates_to_update = [
    "РАПОРТ О ВЫЯВЛЕНИИ 18.10.docx",
    "ПРОТОКОЛ АП 18.10-2.docx",
    "ПОСТАНОВЛЕНИЕ 18.10 САМОВЫЕЗД.docx",
    "ПОСТАНОВЛЕНИЕ 18.10 ВЫДВОРЕНИЕ.docx"
]

def replace_in_paragraph(para, pattern, replacement):
    """Заменяет текст в параграфе, сохраняя форматирование"""
    if not para.text.strip():
        return False

    old_text = para.text
    # Ищем по паттерну
    match = re.search(pattern, old_text)
    if not match:
        return False

    # Нашли совпадение - заменяем
    matched_text = match.group(0)
    new_full_text = old_text.replace(matched_text, replacement)

    # Очищаем runs и создаём один новый
    for run in para.runs:
        run.text = ""

    if para.runs:
        para.runs[0].text = new_full_text
    else:
        para.add_run(new_full_text)

    return True

for template_name in templates_to_update:
    template_path = templates_dir / template_name
    if not template_path.exists():
        print(f"[ERROR] Не найден: {template_name}")
        continue

    print(f"Обрабатываю: {template_name}")

    doc = Document(str(template_path))
    replacements_count = 0

    # Проходим по всем параграфам
    for para in doc.paragraphs:
        if replace_in_paragraph(para, old_pattern_ru, new_text):
            replacements_count += 1
            print(f"  [OK] Заменён параграф")

    # Проходим по таблицам
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    if replace_in_paragraph(para, old_pattern_ru, new_text):
                        replacements_count += 1
                        print(f"  [OK] Заменён параграф в таблице")

    if replacements_count > 0:
        # Сохраняем
        doc.save(str(template_path))
        print(f"  [SAVED] Замен: {replacements_count}\n")
    else:
        print(f"  [WARNING] Совпадений не найдено\n")

print("\n[DONE] Обновление завершено!")
