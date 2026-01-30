# -*- coding: utf-8 -*-
"""
Улучшенный код для вставки в open_fabula_dialog (строки 1693-1718)
Заменяет 9 кнопок плейсхолдеров на удобный Combobox с группировкой
"""

NEW_CODE = '''        # Панель вставки полей (улучшенный UX)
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

        # ===== ФУНКЦИИ ====='''

print("Код для замены подготовлен")
print("\nИнструкция:")
print("1. Найдите в main_refactored.py строки 1693-1720")
print("2. Удалите код от '# Панель вставки плейсхолдеров' до '# ===== ФУНКЦИИ ====='")
print("3. Вставьте NEW_CODE из этого файла")
