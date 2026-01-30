# -*- coding: utf-8 -*-
"""
Заполнение таблицы fabula_templates начальными шаблонами для 18.10-2
"""
from database import conn
import datetime

def populate_templates():
    # 8 шаблонов для статьи 18.10-2
    templates = [
        (
            "Патент отсутствует",
            "18.10-2",
            "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, не имея патента на работу",
            "патент"
        ),
        (
            "Патент другой регион",
            "18.10-2",
            "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, патент на работу выдан на [укажите регион], фактически осуществлял трудовую деятельность в г. Санкт-Петербурге",
            "патент"
        ),
        (
            "Патент другая профессия",
            "18.10-2",
            "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, патент на работу выдан на профессию [укажите профессию по патенту], фактически работал в иной профессии",
            "патент"
        ),
        (
            "Патент просрочен/аннулирован",
            "18.10-2",
            "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, патент на работу просрочен/аннулирован",
            "патент"
        ),
        (
            "Виза гостевая, разрешения нет",
            "18.10-2",
            "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, въехал по визе гостевого типа, цель въезда не предусматривает осуществление трудовой деятельности, работал не имея разрешения на работу",
            "виза"
        ),
        (
            "Виза рабочая, разрешения нет",
            "18.10-2",
            "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, въехал по рабочей визе, работал не имея разрешения на работу",
            "виза"
        ),
        (
            "Разрешение другой регион/профессия/работодатель",
            "18.10-2",
            "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, разрешение на работу выдано на другой субъект РФ / профессию / работодателя",
            "разрешение"
        ),
        (
            "Документ не предъявил",
            "18.10-2",
            "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, разрешительный документ (патент/разрешение на работу) не предъявил",
            "общее"
        ),
    ]

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with conn() as c:
        # Проверяем, есть ли уже шаблоны
        existing = c.execute("SELECT COUNT(*) FROM fabula_templates WHERE article_key='18.10-2'").fetchone()[0]

        if existing > 0:
            print(f"[INFO] В БД уже есть {existing} шаблонов для 18.10-2")
            response = input("Удалить существующие и создать заново? (y/n): ")
            if response.lower() == 'y':
                c.execute("DELETE FROM fabula_templates WHERE article_key='18.10-2'")
                print("[OK] Старые шаблоны удалены")
            else:
                print("[SKIP] Оставляем существующие шаблоны")
                return

        # Вставляем новые шаблоны
        for name, article_key, content, category in templates:
            c.execute("""
                INSERT INTO fabula_templates(name, article_key, content, category, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, article_key, content, category, now, now))

        print(f"[OK] Добавлено {len(templates)} шаблонов для статьи 18.10-2")

        # Проверка
        inserted = c.execute("SELECT name FROM fabula_templates WHERE article_key='18.10-2' ORDER BY id").fetchall()
        print("\nДобавленные шаблоны:")
        for i, (name,) in enumerate(inserted, 1):
            print(f"  {i}. {name}")

if __name__ == '__main__':
    populate_templates()
