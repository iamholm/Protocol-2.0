# -*- coding: utf-8 -*-
"""
Полная проверка интеграции полей delivery_date и delivery_time
"""
from config import ALL_FIELDS, FIELDS_PROTOCOL
from database import init_db, conn, table_columns
import sqlite3

def test_full_integration():
    print("=" * 80)
    print("ПОЛНАЯ ПРОВЕРКА ИНТЕГРАЦИИ ПОЛЕЙ delivery_date И delivery_time")
    print("=" * 80)

    errors = []
    warnings = []

    # 1. Проверка конфигурации
    print("\n[1] Проверка config.py:")
    print("    FIELDS_PROTOCOL:")
    if "delivery_date" in FIELDS_PROTOCOL and "delivery_time" in FIELDS_PROTOCOL:
        idx_d = FIELDS_PROTOCOL.index("delivery_date")
        idx_t = FIELDS_PROTOCOL.index("delivery_time")
        print(f"        [OK] delivery_date найден на позиции {idx_d}")
        print(f"        [OK] delivery_time найден на позиции {idx_t}")

        # Проверка порядка полей
        if idx_d < FIELDS_PROTOCOL.index("detention_date"):
            print(f"        [OK] delivery_date находится ПЕРЕД detention_date")
        else:
            warnings.append("delivery_date должен быть ПЕРЕД detention_date")
    else:
        errors.append("delivery_date или delivery_time отсутствуют в FIELDS_PROTOCOL")

    print("\n    ALL_FIELDS:")
    if "delivery_date" in ALL_FIELDS and "delivery_time" in ALL_FIELDS:
        idx_d = ALL_FIELDS.index("delivery_date")
        idx_t = ALL_FIELDS.index("delivery_time")
        print(f"        [OK] delivery_date найден на позиции {idx_d}")
        print(f"        [OK] delivery_time найден на позиции {idx_t}")
    else:
        errors.append("delivery_date или delivery_time отсутствуют в ALL_FIELDS")

    # 2. Проверка базы данных
    print("\n[2] Проверка базы данных:")
    init_db()

    with conn() as c:
        cols = table_columns(c, "cases")

        if "delivery_date" in cols and "delivery_time" in cols:
            print(f"        [OK] Таблица cases содержит оба поля")
            print(f"        [OK] Всего колонок в таблице: {len(cols)}")
        else:
            errors.append("Таблица cases не содержит delivery_date или delivery_time")

    # 3. Проверка виджетов в main_refactored.py
    print("\n[3] Проверка кода интеграции:")

    with open("main_refactored.py", "r", encoding="utf-8") as f:
        code = f.read()

    # Проверка создания виджетов
    if '"delivery_date"' in code and '"delivery_time"' in code:
        print("        [OK] Виджеты объявлены в коде")
    else:
        warnings.append("Не найдены строковые литералы для delivery виджетов")

    # Проверка автозаполнения
    if 'key_d == "delivery_date"' in code:
        print("        [OK] Автозаполнение для delivery_date реализовано")
    else:
        warnings.append("Автозаполнение для delivery_date может отсутствовать")

    # Проверка _pretty_label
    if '"Дата доставления"' in code and '"Время доставления"' in code:
        print("        [OK] Метки для валидации добавлены")
    else:
        warnings.append("Метки для валидации могут отсутствовать")

    # 4. Проверка порядка полей
    print("\n[4] Проверка логического порядка полей:")
    expected_order = [
        "protocol_number",
        "violation_date", "violation_time",
        "offense_address",
        "delivery_date", "delivery_time",
        "detention_date", "detention_time",
        "protocol_date", "protocol_time",
        "protocol_acquaintance_date", "protocol_acquaintance_time",
        "hearing_date", "hearing_time",
        "penalty_decision_date", "penalty_decision_time",
        "penalty_amount",
    ]

    actual_order = FIELDS_PROTOCOL
    if actual_order == expected_order:
        print("        [OK] Порядок полей соответствует ожидаемому")
    else:
        print("        [!] ВНИМАНИЕ: Порядок полей отличается от ожидаемого")
        print(f"        Ожидалось: {expected_order}")
        print(f"        Фактически: {actual_order}")
        warnings.append("Порядок полей в FIELDS_PROTOCOL отличается от ожидаемого")

    # 5. Проверка автозаполнения (логика интервалов)
    print("\n[5] Проверка логики автозаполнения:")
    autofill_checks = [
        ("delivery_date", "violation_date", "+10 минут от нарушения"),
        ("detention_date", "delivery_date", "+10 минут от доставления"),
        ("protocol_date", "detention_date", "+10 минут от задержания"),
    ]

    for target, source, description in autofill_checks:
        if f'key_d == "{target}"' in code and f'"{source}"' in code:
            print(f"        [OK] {target}: {description}")
        else:
            warnings.append(f"{target} может не иметь автозаполнения от {source}")

    # Итоги
    print("\n" + "=" * 80)
    print("РЕЗУЛЬТАТЫ ПРОВЕРКИ:")
    print("=" * 80)

    if errors:
        print("\n[!] ОШИБКИ:")
        for i, err in enumerate(errors, 1):
            print(f"    {i}. {err}")

    if warnings:
        print("\n[WARN] ПРЕДУПРЕЖДЕНИЯ:")
        for i, warn in enumerate(warnings, 1):
            print(f"    {i}. {warn}")

    if not errors and not warnings:
        print("\n[OK] ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ УСПЕШНО!")
        print("[OK] Поля delivery_date и delivery_time полностью интегрированы в приложение")
    elif not errors:
        print("\n[OK] КРИТИЧЕСКИХ ОШИБОК НЕ ОБНАРУЖЕНО")
        print("[WARN] Есть предупреждения, но функциональность должна работать")
    else:
        print("\n[!] ОБНАРУЖЕНЫ КРИТИЧЕСКИЕ ОШИБКИ!")
        print("[!] Необходимо исправление перед использованием")

    print("=" * 80)

    return len(errors) == 0

if __name__ == "__main__":
    success = test_full_integration()
    exit(0 if success else 1)
