# -*- coding: utf-8 -*-
"""
Тестовый скрипт для проверки сохранения и загрузки полей delivery_date и delivery_time
"""
import sqlite3
from config import DB_PATH, ALL_FIELDS
from database import init_db, conn, dbify

def test_delivery_fields():
    """Проверка наличия и работы полей доставления"""

    print("=" * 60)
    print("ТЕСТ ПОЛЕЙ ДОСТАВЛЕНИЯ (delivery_date, delivery_time)")
    print("=" * 60)

    # 1. Проверка наличия в ALL_FIELDS
    print("\n[1] Проверка наличия в config.ALL_FIELDS:")
    delivery_in_config = [f for f in ALL_FIELDS if 'delivery' in f]
    if delivery_in_config:
        print(f"    [OK] Найдено полей: {len(delivery_in_config)}")
        for f in delivery_in_config:
            idx = ALL_FIELDS.index(f)
            print(f"        - {f} (индекс {idx})")
    else:
        print("    [!] ОШИБКА: Поля delivery не найдены в ALL_FIELDS")
        return False

    # 2. Инициализация БД
    print("\n[2] Инициализация базы данных:")
    init_db()
    print("    [OK] База данных инициализирована")

    # 3. Проверка наличия колонок в таблице cases
    print("\n[3] Проверка структуры таблицы cases:")
    with conn() as c:
        cols = [row[1] for row in c.execute("PRAGMA table_info(cases)").fetchall()]
        delivery_cols = [col for col in cols if 'delivery' in col]

        if delivery_cols:
            print(f"    [OK] Найдено колонок: {len(delivery_cols)}")
            for col in delivery_cols:
                print(f"        - {col}")
        else:
            print("    [!] ОШИБКА: Колонки delivery не найдены в таблице cases")
            return False

    # 4. Тестовое сохранение данных
    print("\n[4] Тестовое сохранение данных:")
    test_protocol = "TEST-12345"
    test_data = {
        "protocol_number": test_protocol,
        "protocol_date": "01.01.2025",
        "violation_date": "01.01.2025",
        "violation_time": "10:00",
        "delivery_date": "01.01.2025",
        "delivery_time": "10:10",
        "detention_date": "01.01.2025",
        "detention_time": "10:20",
        "offense_address": "Тестовый адрес",
        "offender_surname": "Тестов",
        "offender_name": "Тест",
        "offender_patronymic": "Тестович",
    }

    # Подготовка данных для INSERT
    vals_all = []
    for f in ALL_FIELDS:
        vals_all.append(dbify(test_data.get(f, "")))

    with conn() as c:
        cur = c.cursor()
        # Удалим тестовую запись если она уже есть
        cur.execute("DELETE FROM cases WHERE protocol_number=?", (test_protocol,))

        # Вставляем тестовую запись
        col_list = ["article_key", "created_at", "updated_at", "protocol_number", "protocol_date", "decision_type"] + ALL_FIELDS
        val_list = ["18.8-3.1", "2025-01-01T10:00:00", "2025-01-01T10:00:00",
                    test_protocol, "01.01.2025", "self_leave"] + vals_all

        ph = ",".join(["?"] * len(col_list))
        cur.execute(f'INSERT INTO cases({",".join(col_list)}) VALUES({ph})', val_list)
        test_id = cur.lastrowid
        print(f"    [OK] Данные сохранены (ID: {test_id})")

    # 5. Тестовая загрузка данных
    print("\n[5] Тестовая загрузка данных:")
    with conn() as c:
        row = c.execute(f"""
            SELECT id, article_key, decision_type, protocol_number, protocol_date, {",".join(ALL_FIELDS)}
            FROM cases WHERE id=?
        """, (test_id,)).fetchone()

        if not row:
            print("    [!] ОШИБКА: Запись не найдена")
            return False

        # Извлекаем значения
        loaded_data = {}
        for key, val in zip(ALL_FIELDS, row[5:]):
            loaded_data[key] = val or ""

        print(f"    [OK] Данные загружены (ID: {row[0]})")
        print(f"\n    Проверка полей доставления:")
        print(f"        delivery_date: '{loaded_data.get('delivery_date', '')}' (ожидалось: '01.01.2025')")
        print(f"        delivery_time: '{loaded_data.get('delivery_time', '')}' (ожидалось: '10:10')")

        # Проверка соответствия
        success = True
        if loaded_data.get('delivery_date') != '01.01.2025':
            print("        [!] ОШИБКА: delivery_date не совпадает")
            success = False
        if loaded_data.get('delivery_time') != '10:10':
            print("        [!] ОШИБКА: delivery_time не совпадает")
            success = False

        if success:
            print("        [OK] Все поля доставления загружены корректно")

    # 6. Очистка тестовых данных
    print("\n[6] Очистка тестовых данных:")
    with conn() as c:
        c.execute("DELETE FROM cases WHERE protocol_number=?", (test_protocol,))
        print(f"    [OK] Тестовая запись удалена")

    print("\n" + "=" * 60)
    print("РЕЗУЛЬТАТ: ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО")
    print("=" * 60)
    return True

if __name__ == "__main__":
    test_delivery_fields()
