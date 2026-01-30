# -*- coding: utf-8 -*-
"""
Анализ шаблонов 18.10: поиск мест для вставки фабулы
"""
from docx import Document
from pathlib import Path

templates_dir = Path("templates")
templates_1810 = [
    "РАПОРТ О ВЫЯВЛЕНИИ 18.10.docx",
    "ПРОТОКОЛ АП 18.10-2.docx",
    "ПОСТАНОВЛЕНИЕ 18.10 САМОВЫЕЗД.docx",
    "ПОСТАНОВЛЕНИЕ 18.10 ВЫДВОРЕНИЕ.docx"
]

for template_name in templates_1810:
    template_path = templates_dir / template_name
    if not template_path.exists():
        print(f"Не найден: {template_name}")
        continue

    print("=" * 80)
    print(f"{template_name}")
    print("=" * 80)

    doc = Document(str(template_path))

    # Ищем параграфы с ключевыми словами
    keywords = ["осуществлял", "трудовую деятельность", "патент", "разрешение", "виза"]

    for i, para in enumerate(doc.paragraphs):
        text = para.text.strip()
        if any(kw in text.lower() for kw in keywords):
            print(f"\nПараграф {i}:")
            print(f"  {text[:200]}...")
            print(f"  Содержит Jinja2: {'{' in text and '}' in text}")

    # Ищем таблицы
    for table_idx, table in enumerate(doc.tables):
        for row_idx, row in enumerate(table.rows):
            for cell_idx, cell in enumerate(row.cells):
                text = cell.text.strip()
                if any(kw in text.lower() for kw in keywords):
                    print(f"\nТаблица {table_idx}, строка {row_idx}, ячейка {cell_idx}:")
                    print(f"  {text[:200]}...")

    print()
