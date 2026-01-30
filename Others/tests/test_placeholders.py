# test_placeholders.py
# -*- coding: utf-8 -*-
"""
Утилита для проверки плейсхолдеров в шаблонах DOCX
Извлекает все плейсхолдеры и сравнивает с доступными полями
"""
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from config import ARTICLE_CFG, COMMON_FILES, ALL_FIELDS, BASE_DIR, PAYMENT

# Дополнительные поля, которые генерируются программно
COMPUTED_FIELDS = {
    "uin", "offender_initials", "protocol_date_iso",
    "penalty_decision_place_org", "penalty_decision_place_address",
    "penalty_decision_sign_position", "penalty_decision_sign_rank",
    "penalty_decision_sign_surname", "penalty_decision_sign_initials",
    # Склонения ФИО
    "offender_fio_gen", "offender_fio_dat", "offender_fio_acc", "offender_fio_ins", "offender_fio_pre",
    "offender_surname_gen", "offender_surname_dat", "offender_surname_acc", "offender_surname_ins", "offender_surname_pre",
    "offender_name_gen", "offender_name_dat", "offender_name_acc", "offender_name_ins", "offender_name_pre",
    "offender_patronymic_gen", "offender_patronymic_dat", "offender_patronymic_acc", "offender_patronymic_ins", "offender_patronymic_pre",
    # Алиасы для совместимости
    "violation_address",  # алиас для offense_address
}

# Все доступные поля
AVAILABLE_FIELDS = set(ALL_FIELDS) | COMPUTED_FIELDS | set(PAYMENT.keys())


def extract_placeholders_from_docx(docx_path: Path) -> set:
    """
    Извлекает все плейсхолдеры из DOCX файла (формат Jinja2)
    Ищет {{ variable }}, {{ variable|filter }}, {% if variable %}, etc.
    """
    placeholders = set()

    try:
        with zipfile.ZipFile(docx_path, 'r') as docx:
            # Читаем основной документ
            xml_content = docx.read('word/document.xml').decode('utf-8')

            # Также проверяем headers и footers
            for name in docx.namelist():
                if 'header' in name or 'footer' in name:
                    try:
                        xml_content += docx.read(name).decode('utf-8')
                    except:
                        pass

            # Убираем все XML теги, чтобы получить чистый текст
            # В DOCX Jinja-переменные могут быть разбиты между <w:t> тегами
            xml_content = re.sub(r'<[^>]+>', '', xml_content)

            # Ищем все вхождения {{ ... }} и {% ... %}
            # Паттерны Jinja2
            patterns = [
                r'\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)',  # {{ variable
                r'\{%\s*if\s+([a-zA-Z_][a-zA-Z0-9_]*)',  # {% if variable
                r'\{%\s*elif\s+([a-zA-Z_][a-zA-Z0-9_]*)',  # {% elif variable
                r'\{%\s*for\s+\w+\s+in\s+([a-zA-Z_][a-zA-Z0-9_]*)',  # {% for x in variable
            ]

            for pattern in patterns:
                matches = re.findall(pattern, xml_content)
                placeholders.update(matches)

    except Exception as e:
        print(f"Ошибка при чтении {docx_path.name}: {e}")

    return placeholders


def check_templates():
    """Проверяет все шаблоны на наличие плейсхолдеров"""
    print("="*80)
    print("ПРОВЕРКА ПЛЕЙСХОЛДЕРОВ В ШАБЛОНАХ")
    print("="*80)

    all_templates = set()

    # Собираем все шаблоны из конфигурации
    for key, cfg in ARTICLE_CFG.items():
        for file in cfg["files"]:
            all_templates.add(file)

    for file in COMMON_FILES:
        all_templates.add(file)

    total_missing = set()
    total_used = set()

    for template_name in sorted(all_templates):
        template_path = BASE_DIR / template_name

        if not template_path.exists():
            print(f"\n[!] ОТСУТСТВУЕТ: {template_name}")
            continue

        print(f"\n[FILE] {template_name}")
        print("-" * 80)

        placeholders = extract_placeholders_from_docx(template_path)

        if not placeholders:
            print("   [!] Плейсхолдеры не найдены")
            continue

        # Проверяем каждый плейсхолдер
        missing = []
        used = []

        for ph in sorted(placeholders):
            total_used.add(ph)
            if ph not in AVAILABLE_FIELDS:
                missing.append(ph)
                total_missing.add(ph)
            else:
                used.append(ph)

        if used:
            print(f"   [OK] Найдено полей: {len(used)}")
            for u in sorted(used)[:5]:  # Показываем первые 5
                print(f"      - {u}")
            if len(used) > 5:
                print(f"      ... и ещё {len(used) - 5}")

        if missing:
            print(f"   [WARN] ОТСУТСТВУЮТ в config.ALL_FIELDS ({len(missing)}):")
            for m in sorted(missing):
                print(f"      [!] {m}")

    # Итоговая статистика
    print("\n" + "="*80)
    print("ИТОГОВАЯ СТАТИСТИКА")
    print("="*80)
    print(f"Всего проверено шаблонов: {len(all_templates)}")
    print(f"Всего уникальных плейсхолдеров: {len(total_used)}")
    print(f"Доступных полей в приложении: {len(AVAILABLE_FIELDS)}")

    if total_missing:
        print(f"\n[WARN] ПЛЕЙСХОЛДЕРЫ БЕЗ ОПРЕДЕЛЕНИЯ ({len(total_missing)}):")
        for m in sorted(total_missing):
            print(f"   [!] {m}")
    else:
        print("\n[OK] Все плейсхолдеры имеют определения!")

    # Неиспользуемые поля
    unused_fields = AVAILABLE_FIELDS - total_used
    if unused_fields:
        print(f"\n[INFO] Поля, которые НЕ используются в шаблонах ({len(unused_fields)}):")
        for u in sorted(unused_fields)[:20]:
            print(f"   - {u}")
        if len(unused_fields) > 20:
            print(f"   ... и ещё {len(unused_fields) - 20}")


if __name__ == "__main__":
    check_templates()
