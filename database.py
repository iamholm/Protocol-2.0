# database.py
# -*- coding: utf-8 -*-
"""
Модуль для работы с базой данных SQLite
"""
import sqlite3
from config import DB_PATH, ALL_FIELDS


def conn():
    """Создаёт подключение к БД"""
    return sqlite3.connect(DB_PATH)


def table_columns(c, table):
    """Возвращает список колонок таблицы"""
    return [row[1] for row in c.execute(f"PRAGMA table_info({table})").fetchall()]


def ensure_column(c, table, col, coltype="TEXT"):
    """Добавляет колонку в таблицу, если её ещё нет"""
    if col not in set(table_columns(c, table)):
        c.execute(f'ALTER TABLE {table} ADD COLUMN "{col}" {coltype}')


def init_db():
    """Инициализация базы данных: создание таблиц и индексов"""
    with conn() as c:
        # Таблица сотрудников (составителей протоколов)
        c.execute("""
            CREATE TABLE IF NOT EXISTS employees(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                police_department TEXT NOT NULL,
                position TEXT NOT NULL,
                rank TEXT NOT NULL,
                surname TEXT NOT NULL,
                initials TEXT NOT NULL
            )
        """)
        ensure_column(c, "employees", "department", "TEXT")
        ensure_column(c, "employees", "created_at", "TEXT")
        ensure_column(c, "employees", "updated_at", "TEXT")
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS uniq_employees ON employees(surname, initials, position, rank, police_department)")

        # Таблица руководителей (ОП, УМВД, ЦВСИГ)
        c.execute("""
            CREATE TABLE IF NOT EXISTS managers(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,              -- 'op' | 'umvd' | 'cvsig'
                department TEXT,
                position TEXT NOT NULL,
                rank TEXT NOT NULL,
                surname TEXT NOT NULL,
                initials TEXT NOT NULL
            )
        """)
        ensure_column(c, "managers", "department", "TEXT")
        ensure_column(c, "managers", "unit", "TEXT")
        ensure_column(c, "managers", "address", "TEXT")
        ensure_column(c, "managers", "created_at", "TEXT")
        ensure_column(c, "managers", "updated_at", "TEXT")
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS uniq_managers ON managers(role, surname, initials, position, rank, IFNULL(department,''))")

        # Таблица дел (карточек правонарушителей)
        c.execute("CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY AUTOINCREMENT)")
        for col, typ in [("article_key", "TEXT"), ("created_at", "TEXT"), ("updated_at", "TEXT"),
                         ("protocol_number", "TEXT"), ("protocol_date", "TEXT"),
                         ("decision_type", "TEXT")]:
            ensure_column(c, "cases", col, typ)

        # Добавляем все поля из конфигурации
        for col in ALL_FIELDS:
            ensure_column(c, "cases", col, "TEXT")

        # Обновляем ISO-даты из протокола
        c.execute("""
            UPDATE cases
               SET protocol_date_iso = substr(protocol_date,7,4)||'-'||substr(protocol_date,4,2)||'-'||substr(protocol_date,1,2)
             WHERE IFNULL(protocol_date,'') GLOB '__.__.____'
               AND IFNULL(protocol_date_iso,'')=''
        """)

        # Формы Ф/И/О по падежам (храним утверждённые пользователем)
        for suf in ["gen", "dat", "acc", "ins", "pre"]:
            ensure_column(c, "cases", f"offender_surname_{suf}", "TEXT")
            ensure_column(c, "cases", f"offender_name_{suf}", "TEXT")
            ensure_column(c, "cases", f"offender_patronymic_{suf}", "TEXT")

        # Индексы для быстрого поиска
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_cases_protocol ON cases(protocol_number)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_cases_surname ON cases(offender_surname)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_cases_article ON cases(article_key)")

        # Таблица состояния приложения (настройки)
        c.execute("""CREATE TABLE IF NOT EXISTS app_state(
            key TEXT PRIMARY KEY, value TEXT
        )""")

        # Таблица шаблонов объяснений
        c.execute("""
            CREATE TABLE IF NOT EXISTS explanation_templates(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT,
                updated_at TEXT
            )
        """)
        ensure_column(c, "explanation_templates", "article_key", "TEXT")
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_explanation_templates_name ON explanation_templates(name)")

        # Таблица стран (для автокомплита гражданства)
        c.execute("""
            CREATE TABLE IF NOT EXISTS countries(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name_common TEXT NOT NULL,           -- Общее название (Россия)
                name_official TEXT,                  -- Официальное название (Российская Федерация)
                name_short TEXT,                     -- Краткое название (РФ)
                name_display TEXT NOT NULL,          -- Для отображения (р. Россия)
                state_form TEXT,                     -- Форма государства (Республика, Федерация)
                display_prefix TEXT,                 -- Префикс (р., к., и т.д.)
                work_permit_category TEXT,           -- ПАТЕНТ, РАЗРЕШЕНИЕ, БЕЗ_ДОКУМЕНТОВ
                iso_code TEXT,                       -- Код ISO (RUS, USA)
                aliases TEXT,                        -- Альтернативные названия через запятую
                created_at TEXT,
                updated_at TEXT
            )
        """)
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_countries_display ON countries(name_display)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_countries_common ON countries(name_common)")

        # Таблица шаблонов фабул правонарушений
        c.execute("""
            CREATE TABLE IF NOT EXISTS fabula_templates(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,              -- Название шаблона (Патент отсутствует)
                article_key TEXT NOT NULL,       -- Привязка к статье (18.8-3.1, 18.8-5, 18.10-2)
                content TEXT NOT NULL,           -- Текст с плейсхолдерами {{field_name}}
                category TEXT,                   -- Категория для группировки (необязательно)
                created_at TEXT,
                updated_at TEXT
            )
        """)
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_fabula_templates_name_article ON fabula_templates(name, article_key)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_fabula_templates_article ON fabula_templates(article_key)")


def get_state(key, default=None):
    """Получить значение из состояния приложения"""
    with conn() as c:
        row = c.execute("SELECT value FROM app_state WHERE key=?", (key,)).fetchone()
        return row[0] if row else default


def set_state(key, value):
    """Сохранить значение в состояние приложения"""
    with conn() as c:
        c.execute("INSERT INTO app_state(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def dbify(value):
    """Преобразует значение для сохранения в БД (пустые строки -> None)"""
    v = (value if value is not None else "").strip()
    return None if v == "" else v


# ==================== ФУНКЦИИ ДЛЯ РАБОТЫ СО СТРАНАМИ ====================

def search_countries(query):
    """
    Поиск стран по подстроке в названии (без учёта регистра)
    Возвращает список кортежей: (id, name_display, work_permit_category, iso_code, name_short)

    Примечание: SQLite LOWER() не работает с кириллицей, поэтому фильтруем в Python
    """
    with conn() as c:
        query_lower = query.lower()

        # Получаем все страны и фильтруем в Python
        all_countries = c.execute("""
            SELECT id, name_display, work_permit_category, iso_code, name_short,
                   name_common, name_official, aliases
            FROM countries
        """).fetchall()

        # Фильтруем по подстроке (без учёта регистра)
        results = []
        for row in all_countries:
            id_, name_display, work_permit_cat, iso_code, name_short, name_common, name_official, aliases = row

            # Проверяем вхождение подстроки (без учёта регистра)
            if (query_lower in (name_display or '').lower() or
                query_lower in (name_common or '').lower() or
                query_lower in (name_short or '').lower() or
                query_lower in (name_official or '').lower() or
                query_lower in (aliases or '').lower()):

                # Вычисляем приоритет для сортировки
                priority = 4
                if name_common and name_common.lower() == query_lower:
                    priority = 0
                elif name_display and name_display.lower() == query_lower:
                    priority = 1
                elif name_common and name_common.lower().startswith(query_lower):
                    priority = 2
                elif name_display and name_display.lower().startswith(query_lower):
                    priority = 3

                results.append((priority, id_, name_display, work_permit_cat, iso_code, name_short))

        # Сортируем по приоритету, затем по названию
        results.sort(key=lambda x: (x[0], x[2]))

        # Возвращаем только нужные поля (без приоритета) и ограничиваем 20 результатами
        return [(r[1], r[2], r[3], r[4], r[5]) for r in results[:20]]


def get_country_by_display(display_name):
    """
    Получить данные страны по отображаемому имени
    Возвращает кортеж: (id, name_display, work_permit_category, iso_code, name_short) или None
    """
    with conn() as c:
        row = c.execute("""
            SELECT id, name_display, work_permit_category, iso_code, name_short
            FROM countries
            WHERE name_display = ?
        """, (display_name,)).fetchone()
        return row
