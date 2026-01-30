# verify_fields.py
# -*- coding: utf-8 -*-
"""
Полная проверка соответствия полей в программе и плейсхолдеров в шаблонах
"""
import re
import zipfile
from pathlib import Path
from config import (
    ARTICLE_CFG, COMMON_FILES, ALL_FIELDS, BASE_DIR, PAYMENT,
    FIELDS_PROTOCOL, FIELDS_OFFENDER, HIDDEN_FIELDS, INFLECT_FIELDS
)

# Дополнительные поля, генерируемые программно в main_refactored.py
PROGRAMMATIC_FIELDS = {
    # В gather_context():
    "uin",  # calc_uin_from_protocol
    "offender_initials",  # compute_initials
    "protocol_date_iso",  # parse_ddmmyyyy_to_iso
    "penalty_decision_place_org",  # из справочника менеджеров
    "penalty_decision_place_address",  # из справочника менеджеров
    "penalty_decision_sign_position",  # resolve_sign_officer
    "penalty_decision_sign_rank",
    "penalty_decision_sign_surname",
    "penalty_decision_sign_initials",

    # Склонения ФИО (формируются в ensure_inflections):
    "offender_fio_gen", "offender_fio_dat", "offender_fio_acc", "offender_fio_ins", "offender_fio_pre",
    "offender_surname_gen", "offender_surname_dat", "offender_surname_acc", "offender_surname_ins", "offender_surname_pre", "offender_surname_nom",
    "offender_name_gen", "offender_name_dat", "offender_name_acc", "offender_name_ins", "offender_name_pre", "offender_name_nom",
    "offender_patronymic_gen", "offender_patronymic_dat", "offender_patronymic_acc", "offender_patronymic_ins", "offender_patronymic_pre", "offender_patronymic_nom",

    # Алиасы для совместимости с шаблонами:
    "violation_address",  # = offense_address
}

# Все доступные поля в программе
ALL_AVAILABLE_FIELDS = set(ALL_FIELDS) | PROGRAMMATIC_FIELDS | set(PAYMENT.keys())


def extract_placeholders_from_docx(docx_path: Path) -> set:
    """Извлекает все плейсхолдеры из DOCX"""
    placeholders = set()

    try:
        with zipfile.ZipFile(docx_path, 'r') as docx:
            xml_content = docx.read('word/document.xml').decode('utf-8')

            for name in docx.namelist():
                if 'header' in name or 'footer' in name:
                    try:
                        xml_content += docx.read(name).decode('utf-8')
                    except:
                        pass

            # Убираем XML теги
            xml_content = re.sub(r'<[^>]+>', '', xml_content)

            # Паттерны Jinja2
            patterns = [
                r'\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)',
                r'\{%\s*if\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                r'\{%\s*elif\s+([a-zA-Z_][a-zA-Z0-9_]*)',
                r'\{%\s*for\s+\w+\s+in\s+([a-zA-Z_][a-zA-Z0-9_]*)',
            ]

            for pattern in patterns:
                matches = re.findall(pattern, xml_content)
                placeholders.update(matches)

    except Exception as e:
        print(f"Ошибка при чтении {docx_path.name}: {e}")

    return placeholders


def verify_all():
    """Полная проверка всех полей и плейсхолдеров"""
    print("=" * 100)
    print("ПОЛНАЯ ПРОВЕРКА СООТВЕТСТВИЯ ПОЛЕЙ И ПЛЕЙСХОЛДЕРОВ")
    print("=" * 100)

    # 1. Собираем все плейсхолдеры из шаблонов
    print("\n[1] Сканирование шаблонов...")
    all_templates = set()
    for key, cfg in ARTICLE_CFG.items():
        for file in cfg["files"]:
            all_templates.add(file)
    for file in COMMON_FILES:
        all_templates.add(file)

    all_placeholders_in_templates = set()
    template_details = {}

    for template_name in sorted(all_templates):
        template_path = BASE_DIR / template_name
        if not template_path.exists():
            print(f"   [ПРОПУЩЕНО] {template_name} - файл не найден")
            continue

        placeholders = extract_placeholders_from_docx(template_path)
        all_placeholders_in_templates.update(placeholders)
        template_details[template_name] = placeholders
        print(f"   [OK] {template_name}: {len(placeholders)} плейсхолдеров")

    print(f"\nВсего уникальных плейсхолдеров в шаблонах: {len(all_placeholders_in_templates)}")

    # 2. Проверяем соответствие
    print("\n" + "=" * 100)
    print("[2] ПРОВЕРКА СООТВЕТСТВИЯ")
    print("=" * 100)

    # Плейсхолдеры, которых нет в программе
    missing_in_app = sorted(all_placeholders_in_templates - ALL_AVAILABLE_FIELDS)

    # Поля программы, которые не используются в шаблонах
    unused_in_templates = sorted(ALL_AVAILABLE_FIELDS - all_placeholders_in_templates)

    if missing_in_app:
        print(f"\n[!] ПЛЕЙСХОЛДЕРЫ В ШАБЛОНАХ, НО ОТСУТСТВУЮЩИЕ В ПРОГРАММЕ ({len(missing_in_app)}):")
        for ph in missing_in_app:
            # Найдем в каких шаблонах используется
            templates_using = [t for t, phs in template_details.items() if ph in phs]
            print(f"   {ph}")
            for t in templates_using[:3]:
                print(f"      -> используется в: {t}")
            if len(templates_using) > 3:
                print(f"      -> ... и ещё в {len(templates_using) - 3} шаблонах")
    else:
        print("\n[OK] Все плейсхолдеры из шаблонов имеют соответствующие поля в программе!")

    if unused_in_templates:
        print(f"\n[INFO] ПОЛЯ В ПРОГРАММЕ, НО НЕ ИСПОЛЬЗУЕМЫЕ В ШАБЛОНАХ ({len(unused_in_templates)}):")

        # Группируем по категориям
        unused_protocol = [f for f in unused_in_templates if f in FIELDS_PROTOCOL]
        unused_offender = [f for f in unused_in_templates if f in FIELDS_OFFENDER]
        unused_hidden = [f for f in unused_in_templates if f in HIDDEN_FIELDS]
        unused_programmatic = [f for f in unused_in_templates if f in PROGRAMMATIC_FIELDS]
        unused_payment = [f for f in unused_in_templates if f in PAYMENT]

        if unused_protocol:
            print(f"\n   Поля протокола ({len(unused_protocol)}):")
            for f in unused_protocol:
                print(f"      - {f}")

        if unused_offender:
            print(f"\n   Поля правонарушителя ({len(unused_offender)}):")
            for f in unused_offender:
                print(f"      - {f}")

        if unused_hidden:
            print(f"\n   Скрытые поля ({len(unused_hidden)}):")
            for f in unused_hidden:
                print(f"      - {f}")

        if unused_programmatic:
            print(f"\n   Программные поля ({len(unused_programmatic)}):")
            for f in unused_programmatic:
                print(f"      - {f}")

        if unused_payment:
            print(f"\n   Платёжные поля ({len(unused_payment)}):")
            for f in unused_payment:
                print(f"      - {f}")

    # 3. Итоговая статистика
    print("\n" + "=" * 100)
    print("[3] ИТОГОВАЯ СТАТИСТИКА")
    print("=" * 100)
    print(f"Всего шаблонов проверено: {len(template_details)}")
    print(f"Всего плейсхолдеров в шаблонах: {len(all_placeholders_in_templates)}")
    print(f"Всего полей в программе: {len(ALL_AVAILABLE_FIELDS)}")
    print(f"   - config.ALL_FIELDS: {len(ALL_FIELDS)}")
    print(f"   - Программные поля: {len(PROGRAMMATIC_FIELDS)}")
    print(f"   - Платёжные поля: {len(PAYMENT)}")
    print(f"\nОтсутствуют в программе: {len(missing_in_app)}")
    print(f"Не используются в шаблонах: {len(unused_in_templates)}")

    if missing_in_app:
        print("\n" + "=" * 100)
        print("РЕКОМЕНДАЦИИ ПО ИСПРАВЛЕНИЮ")
        print("=" * 100)
        print("\nДля отсутствующих плейсхолдеров необходимо:")
        print("1. Добавить поля в config.py (FIELDS_PROTOCOL или FIELDS_OFFENDER)")
        print("2. Или добавить в PROGRAMMATIC_FIELDS в verify_fields.py, если поле генерируется программно")
        print("3. Или исправить название плейсхолдера в шаблоне")

    return len(missing_in_app) == 0


if __name__ == "__main__":
    success = verify_all()
    print("\n" + "=" * 100)
    if success:
        print("[УСПЕХ] Все плейсхолдеры имеют соответствующие поля!")
    else:
        print("[ВНИМАНИЕ] Обнаружены несоответствия!")
    print("=" * 100)
