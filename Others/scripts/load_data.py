# -*- coding: utf-8 -*-
"""
Скрипт для загрузки данных в базу:
1. Страны из CSV файла
2. Шаблоны фабул для 18.10-2
"""
import sqlite3
import csv
from datetime import datetime

DB_PATH = "protocol.db"

def load_countries():
    """Загружает страны из CSV файла"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Проверяем есть ли уже данные
    count = c.execute("SELECT COUNT(*) FROM countries").fetchone()[0]
    if count > 0:
        print(f"Таблица countries уже содержит {count} записей. Пропускаем загрузку.")
        conn.close()
        return

    print("Загружаем страны из countries_full_with_prefixes.csv...")

    with open('countries_full_with_prefixes.csv', 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        inserted = 0

        for row in reader:
            name_common = row['name_common_ru'].strip()
            state_form = row['state_form'].strip()
            display_prefix = row['display_prefix'].strip()
            citizenship_display = row['citizenship_display'].strip()
            work_regime = row['work_regime'].strip()
            aliases = row.get('aliases_ru', '').strip()

            # Определяем категорию разрешения на работу
            work_permit_category = work_regime if work_regime else 'ПАТЕНТ'

            # Формируем отображаемое название
            name_display = citizenship_display if citizenship_display else f"{display_prefix} {name_common}"

            # Краткое название (без префикса)
            name_short = name_common

            # Официальное название - пока совпадает с общим
            name_official = name_common

            # ISO код - пока не заполняем (нет в CSV)
            iso_code = None

            now = datetime.now().isoformat()

            c.execute("""
                INSERT INTO countries(
                    name_common, name_official, name_short, name_display,
                    state_form, display_prefix, work_permit_category,
                    iso_code, aliases, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                name_common, name_official, name_short, name_display,
                state_form, display_prefix, work_permit_category,
                iso_code, aliases, now, now
            ))
            inserted += 1

    conn.commit()
    print(f"[OK] Загружено {inserted} стран")
    conn.close()


def load_fabula_templates():
    """Загружает шаблоны фабул для 18.10-2"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Проверяем есть ли уже данные
    count = c.execute("SELECT COUNT(*) FROM fabula_templates WHERE article_key='18.10-2'").fetchone()[0]
    if count > 0:
        print(f"Таблица fabula_templates уже содержит {count} шаблонов для 18.10-2. Пропускаем загрузку.")
        conn.close()
        return

    print("Загружаем шаблоны фабул для 18.10-2...")

    now = datetime.now().isoformat()

    templates = [
        {
            "name": "Патент отсутствует",
            "content": "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, не имея патента на работу"
        },
        {
            "name": "Патент другой регион",
            "content": "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, имея патент на работу, выданный на другой субъект Российской Федерации"
        },
        {
            "name": "Патент другая профессия",
            "content": "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, имея патент на работу по иной профессии (специальности, должности, виду трудовой деятельности)"
        },
        {
            "name": "Патент просрочен/аннулирован",
            "content": "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, имея патент на работу, срок действия которого истек / который был аннулирован"
        },
        {
            "name": "Виза гостевая, разрешения нет",
            "content": "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, находясь на территории Российской Федерации по гостевой визе, не имея разрешения на работу"
        },
        {
            "name": "Виза рабочая, разрешения нет",
            "content": "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, находясь на территории Российской Федерации по рабочей визе, не имея разрешения на работу"
        },
        {
            "name": "Разрешение другой регион/профессия/работодатель",
            "content": "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, имея разрешение на работу, выданное на другого работодателя / иной субъект РФ / иную профессию"
        },
        {
            "name": "Документ не предъявил",
            "content": "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, при этом в ходе проверки документ, подтверждающий право на осуществление трудовой деятельности, не предъявил"
        }
    ]

    inserted = 0
    for tmpl in templates:
        c.execute("""
            INSERT INTO fabula_templates(name, article_key, content, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
        """, (tmpl["name"], "18.10-2", tmpl["content"], now, now))
        inserted += 1

    conn.commit()
    print(f"[OK] Загружено {inserted} шаблонов фабул для 18.10-2")
    conn.close()


if __name__ == "__main__":
    print("=" * 60)
    print("Загрузка данных в базу protocol.db")
    print("=" * 60)

    # Сначала инициализируем базу (создаём таблицы)
    from database import init_db
    print("\nИнициализация базы данных...")
    init_db()
    print("[OK] Таблицы созданы")

    # Загружаем страны
    print()
    load_countries()

    # Загружаем шаблоны фабул
    print()
    load_fabula_templates()

    print("\n" + "=" * 60)
    print("Загрузка завершена!")
    print("=" * 60)
