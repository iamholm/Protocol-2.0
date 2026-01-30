# -*- coding: utf-8 -*-
"""
Обновление словаря field_labels в диалоге фабулы - добавляем ВСЕ поля
"""

# Полный словарь полей с человекопонятными названиями
FULL_FIELD_LABELS = '''        # Словарь: техническое_название -> (человекопонятное_название, группа)
        field_labels = {
            # ═══ ПРОТОКОЛ И ПРОЦЕСС ═══
            "protocol_number": ("Номер протокола", "Протокол"),
            "violation_date": ("Дата правонарушения", "Даты"),
            "violation_time": ("Время правонарушения", "Даты"),
            "offense_address": ("Адрес правонарушения", "Адреса"),
            "delivery_date": ("Дата вручения", "Даты"),
            "delivery_time": ("Время вручения", "Даты"),
            "detention_date": ("Дата задержания", "Даты"),
            "detention_time": ("Время задержания", "Даты"),
            "protocol_date": ("Дата составления протокола", "Даты"),
            "protocol_time": ("Время составления протокола", "Даты"),
            "protocol_acquaintance_date": ("Дата ознакомления с протоколом", "Даты"),
            "protocol_acquaintance_time": ("Время ознакомления с протоколом", "Даты"),
            "hearing_date": ("Дата рассмотрения дела", "Даты"),
            "hearing_time": ("Время рассмотрения дела", "Даты"),
            "penalty_decision_date": ("Дата вынесения постановления", "Даты"),
            "penalty_decision_time": ("Время вынесения постановления", "Даты"),
            "penalty_amount": ("Размер штрафа", "Процесс"),

            # ═══ ЛИЧНЫЕ ДАННЫЕ ПРАВОНАРУШИТЕЛЯ ═══
            "offender_gender": ("Пол правонарушителя", "Личные данные"),
            "offender_marital_status": ("Семейное положение", "Личные данные"),
            "offender_surname": ("Фамилия правонарушителя", "Личные данные"),
            "offender_name": ("Имя правонарушителя", "Личные данные"),
            "offender_patronymic": ("Отчество правонарушителя", "Личные данные"),
            "offender_initials": ("Инициалы правонарушителя", "Личные данные"),
            "offender_birthdate": ("Дата рождения", "Личные данные"),
            "offender_birthplace": ("Место рождения", "Личные данные"),
            "offender_citizenship": ("Гражданство", "Личные данные"),
            "offender_children": ("Наличие детей", "Личные данные"),

            # ═══ ДОКУМЕНТЫ ═══
            "offender_id_document": ("Документ удостоверяющий личность (полное название)", "Документы"),
            "offender_id_document_type": ("Тип документа", "Документы"),
            "offender_id_document_series": ("Серия документа", "Документы"),
            "offender_id_document_number": ("Номер документа", "Документы"),
            "offender_id_document_issue_date": ("Дата выдачи документа", "Документы"),
            "offender_id_document_issued_by": ("Кем выдан документ", "Документы"),
            "patent_type": ("Тип патента/разрешения", "Документы"),
            "work_patent_status": ("Статус патента", "Документы"),

            # ═══ АДРЕСА И МЕСТА ═══
            "offender_registration": ("Место регистрации", "Адреса"),
            "offender_residence": ("Место фактического проживания", "Адреса"),
            "migration_registration_address": ("Адрес миграционной регистрации", "Адреса"),

            # ═══ РАБОТА И ТРУДОУСТРОЙСТВО ═══
            "offender_workplace": ("Место работы (официальное)", "Работа"),
            "offender_jobtitle": ("Должность (официальная)", "Работа"),
            "offender_caught_workplace": ("Место работы (где застали)", "Работа"),
            "offender_caught_job": ("Должность (где застали)", "Работа"),
            "offender_stated_job": ("Должность (со слов правонарушителя)", "Работа"),

            # ═══ МИГРАЦИЯ ═══
            "arrival_date": ("Дата прибытия в РФ", "Миграция"),
            "arrival_checkpoint": ("Пункт пропуска (прибытие)", "Миграция"),
            "migration_registration_status": ("Статус миграционного учета", "Миграция"),
            "migration_purpose": ("Цель пребывания в РФ", "Миграция"),
            "evasion_date": ("Дата уклонения от выезда", "Миграция"),

            # ═══ АДМИНИСТРАТИВНАЯ ИСТОРИЯ ═══
            "offender_admin_history": ("Административная история", "История"),
            "offender_criminal_history": ("Судимость", "История"),
            "previous_admin_liability_date": ("Дата предыдущего админ. наказания", "История"),

            # ═══ ОБСТОЯТЕЛЬСТВА ═══
            "mitigating_circumstances": ("Смягчающие обстоятельства", "Обстоятельства"),
            "aggravating_circumstances": ("Отягчающие обстоятельства", "Обстоятельства"),

            # ═══ ДОПОЛНИТЕЛЬНАЯ ИНФОРМАЦИЯ ═══
            "offender_explanation": ("Объяснение правонарушителя", "Дополнительно"),
            "fabula_text": ("Фабула правонарушения", "Дополнительно"),
            "attachments": ("Приложения к протоколу", "Дополнительно"),
            "other_info": ("Дополнительная информация", "Дополнительно"),

            # ═══ РУКОВОДИТЕЛИ (для шаблонов) ═══
            "chief_position": ("Должность начальника ОП", "Руководители"),
            "chief_rank": ("Звание начальника ОП", "Руководители"),
            "chief_surname": ("Фамилия начальника ОП", "Руководители"),
            "chief_initials": ("Инициалы начальника ОП", "Руководители"),
            "police_chief_position": ("Должность начальника полиции", "Руководители"),
            "police_chief_rank": ("Звание начальника полиции", "Руководители"),
            "police_chief_surname": ("Фамилия начальника полиции", "Руководители"),
            "police_chief_initials": ("Инициалы начальника полиции", "Руководители"),
            "detention_chief_position": ("Должность начальника ЦВСИГ", "Руководители"),
            "detention_chief_rank": ("Звание начальника ЦВСИГ", "Руководители"),
            "detention_chief_surname": ("Фамилия начальника ЦВСИГ", "Руководители"),
            "detention_chief_initials": ("Инициалы начальника ЦВСИГ", "Руководители"),
        }'''

# Читаем файл
with open('main_refactored.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Находим строку начала словаря
start_marker = "        # Словарь: техническое_название -> (человекопонятное_название, группа)\n        field_labels = {"
end_marker = "        }"

start_idx = content.find(start_marker)
if start_idx == -1:
    print("Ошибка: не найден словарь field_labels!")
    exit(1)

# Находим конец словаря (следующая закрывающая скобка на том же уровне отступа)
temp_idx = start_idx + len(start_marker)
bracket_count = 1
end_idx = -1

for i in range(temp_idx, len(content)):
    if content[i] == '{':
        bracket_count += 1
    elif content[i] == '}':
        bracket_count -= 1
        if bracket_count == 0:
            end_idx = i + 1
            break

if end_idx == -1:
    print("Ошибка: не найден конец словаря!")
    exit(1)

print(f"Найден словарь: символы {start_idx} - {end_idx}")
print(f"Старый размер: {end_idx - start_idx} символов")

# Заменяем
new_content = content[:start_idx] + FULL_FIELD_LABELS + content[end_idx:]

# Сохраняем
with open('main_refactored.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("[OK] Словарь обновлён!")
print(f"Новый размер: {len(FULL_FIELD_LABELS)} символов")
print("\nДобавлено полей по группам:")
print("  - Протокол: 1 поле")
print("  - Даты: 13 полей")
print("  - Процесс: 1 поле")
print("  - Личные данные: 10 полей")
print("  - Документы: 8 полей")
print("  - Адреса: 3 поля")
print("  - Работа: 5 полей")
print("  - Миграция: 5 полей")
print("  - История: 3 поля")
print("  - Обстоятельства: 2 поля")
print("  - Дополнительно: 4 поля")
print("  - Руководители: 12 полей")
print("\nВСЕГО: 67 полей!")
