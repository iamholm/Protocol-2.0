# -*- coding: utf-8 -*-
"""
Тестовый скрипт для проверки поиска стран
"""
from database import search_countries

# Тестовые запросы
test_queries = ["сс", "росс", "рос", "россия", "Россия", "РОССИЯ", "бел", "укр"]

print("=" * 60)
print("ТЕСТ ПОИСКА СТРАН")
print("=" * 60)

for query in test_queries:
    print(f"\nЗапрос: '{query}'")
    results = search_countries(query)

    if results:
        print(f"Найдено {len(results)} результатов:")
        for i, row in enumerate(results[:5], 1):  # Показываем первые 5
            # row = (id, name_display, work_permit_category, iso_code, name_short)
            print(f"  {i}. {row[1]} (id={row[0]})")
    else:
        print("  Ничего не найдено")

print("\n" + "=" * 60)

# Проверим что в базе для "Россия"
import sqlite3
conn = sqlite3.connect('protocol.db')
c = conn.cursor()

print("\nДанные для России в базе:")
rows = c.execute("""
    SELECT id, name_common, name_display, name_short, name_official, aliases
    FROM countries
    WHERE name_common LIKE '%росс%' OR name_display LIKE '%росс%'
""").fetchall()

for row in rows:
    print(f"  ID: {row[0]}")
    print(f"  name_common: {row[1]}")
    print(f"  name_display: {row[2]}")
    print(f"  name_short: {row[3]}")
    print(f"  name_official: {row[4]}")
    print(f"  aliases: {row[5]}")
    print()

conn.close()
