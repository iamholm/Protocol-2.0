# -*- coding: utf-8 -*-
"""
Скрипт для обновления UI диалога фабулы в main_refactored.py
Заменяет 9 кнопок плейсхолдеров на удобный Combobox
"""

# Читаем файл
with open('main_refactored.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Ищем начало и конец блока для замены
start_marker = "        # Панель вставки плейсхолдеров\n"
end_marker = "        # ===== ФУНКЦИИ =====\n"

start_idx = None
end_idx = None

for i, line in enumerate(lines):
    if line == start_marker and start_idx is None:
        start_idx = i
    if line == end_marker and start_idx is not None and end_idx is None:
        end_idx = i
        break

if start_idx is None or end_idx is None:
    print("Ошибка: не найдены маркеры для замены!")
    print(f"start_idx: {start_idx}, end_idx: {end_idx}")
    exit(1)

print(f"Найден блок для замены: строки {start_idx+1} - {end_idx}")

# Новый код
new_code = '''        # Панель вставки полей (улучшенный UX)
        placeholder_frame = ttk.LabelFrame(right_frame, text="Вставить поле", padding=8)
        placeholder_frame.pack(fill="x", pady=(10, 0))

        # Словарь: техническое_название -> (человекопонятное_название, группа)
        field_labels = {
            # Личные данные
            "offender_surname": ("Фамилия правонарушителя", "Личные данные"),
            "offender_name": ("Имя правонарушителя", "Личные данные"),
            "offender_patronymic": ("Отчество правонарушителя", "Личные данные"),
            "offender_citizenship": ("Гражданство", "Личные данные"),
            "offender_birthdate": ("Дата рождения", "Личные данные"),
            # Работа
            "offender_caught_workplace": ("Место работы (где застали)", "Работа"),
            "offender_caught_job": ("Должность (где застали)", "Работа"),
            "offender_stated_job": ("Должность (со слов)", "Работа"),
            # Документы
            "patent_type": ("Тип патента", "Документы"),
            "work_patent_status": ("Статус патента", "Документы"),
            # Адреса
            "offender_registration": ("Место регистрации", "Адреса"),
            "violation_address": ("Адрес правонарушения", "Адреса"),
            # Даты
            "violation_date": ("Дата правонарушения", "Даты"),
            "protocol_date": ("Дата протокола", "Даты"),
            "arrival_date": ("Дата прибытия в РФ", "Даты"),
        }

        # Группируем поля
        grouped_fields = {}
        for field_name, (label, group) in field_labels.items():
            if group not in grouped_fields:
                grouped_fields[group] = []
            grouped_fields[group].append((field_name, label))

        # Создаём список для Combobox
        field_choices = []
        field_map = {}
        for group_name in ["Личные данные", "Работа", "Документы", "Адреса", "Даты"]:
            if group_name in grouped_fields:
                field_choices.append(f"━━━ {group_name} ━━━")
                for field_name, label in sorted(grouped_fields[group_name], key=lambda x: x[1]):
                    display_label = f"  {label}"
                    field_choices.append(display_label)
                    field_map[display_label] = field_name

        # UI: Combobox + Кнопка
        inner_frame = ttk.Frame(placeholder_frame)
        inner_frame.pack(fill="x")

        ttk.Label(inner_frame, text="Выберите поле:").pack(side="left", padx=(0, 8))

        field_var = tk.StringVar()
        field_combo = ttk.Combobox(inner_frame, textvariable=field_var, values=field_choices, state="readonly", width=40)
        field_combo.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def insert_selected_field():
            selected = field_var.get()
            if selected in field_map:
                field_name = field_map[selected]
                text_widget.insert(tk.INSERT, f"{{{{{field_name}}}}}")
                text_widget.focus()
                text_widget.event_generate("<KeyRelease>")

        insert_btn = ttk.Button(inner_frame, text="Вставить", command=insert_selected_field, width=12)
        insert_btn.pack(side="left")

        # ===== ФУНКЦИИ =====
'''

# Заменяем блок
new_lines = lines[:start_idx] + [new_code] + lines[end_idx+1:]

# Записываем обратно
with open('main_refactored.py', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print(f"[OK] Замена выполнена успешно!")
print(f"  Удалено строк: {end_idx - start_idx + 1}")
print(f"  Добавлена новая реализация (~75 строк)")
print("\nИзменения:")
print("  - Удалены 9 кнопок с техническими названиями")
print("  - Добавлен Combobox с группировкой полей")
print("  - Добавлены человекопонятные названия")
print("  - Группы: Личные данные, Работа, Документы, Адреса, Даты")
