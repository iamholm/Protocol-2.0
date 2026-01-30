# -*- coding: utf-8 -*-
"""
Показываем параграфы, где описывается фабула нарушения
"""
from docx import Document
from pathlib import Path

templates_dir = Path("templates")

# Параграфы, найденные в предыдущем анализе
templates_info = [
    ("РАПОРТ О ВЫЯВЛЕНИИ 18.10.docx", [5]),
    ("ПРОТОКОЛ АП 18.10-2.docx", [23]),
    ("ПОСТАНОВЛЕНИЕ 18.10 САМОВЫЕЗД.docx", [23, 31]),
    ("ПОСТАНОВЛЕНИЕ 18.10 ВЫДВОРЕНИЕ.docx", [23, 31]),
]

for template_name, para_indices in templates_info:
    template_path = templates_dir / template_name
    if not template_path.exists():
        print(f"Не найден: {template_name}")
        continue

    print("=" * 80)
    print(f"{template_name}")
    print("=" * 80)

    doc = Document(str(template_path))

    for para_idx in para_indices:
        if para_idx < len(doc.paragraphs):
            para = doc.paragraphs[para_idx]
            print(f"\n[Параграф {para_idx}]")
            print(para.text)
            print()
