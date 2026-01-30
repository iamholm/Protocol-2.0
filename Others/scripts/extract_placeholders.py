# -*- coding: utf-8 -*-
"""
Скрипт для извлечения всех плейсхолдеров из Word-шаблонов
"""
import json
from pathlib import Path
from utils import discover_placeholders_in_docx

def main():
    # Путь к папке с шаблонами
    templates_dir = Path(__file__).parent / "templates"

    # Найти все .docx файлы
    docx_files = list(templates_dir.glob("*.docx"))

    # Исключить временные файлы (начинающиеся с ~$)
    docx_files = [f for f in docx_files if not f.name.startswith("~$")]

    # Сортировать для предсказуемого порядка
    docx_files.sort(key=lambda x: x.name)

    print(f"Найдено {len(docx_files)} шаблонов для обработки\n")

    # Словарь для хранения плейсхолдеров по шаблонам
    by_template = {}
    all_placeholders = set()

    # Обработать каждый файл
    for docx_file in docx_files:
        print(f"Обработка: {docx_file.name}...")
        placeholders = discover_placeholders_in_docx(docx_file)

        # Сортировать для удобства чтения
        placeholders_list = sorted(placeholders)
        by_template[docx_file.name] = placeholders_list
        all_placeholders.update(placeholders)

        print(f"  Найдено плейсхолдеров: {len(placeholders_list)}")

    # Подготовить результат
    result = {
        "by_template": by_template,
        "all_unique": sorted(all_placeholders)
    }

    # Сохранить в JSON
    output_file = Path(__file__).parent / "template_placeholders.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*60}")
    print(f"Итого обработано шаблонов: {len(by_template)}")
    print(f"Всего уникальных плейсхолдеров: {len(all_placeholders)}")
    print(f"\nРезультат сохранен в: {output_file}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
