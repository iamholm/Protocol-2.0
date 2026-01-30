# -*- coding: utf-8 -*-
"""
Тест конструктора фабулы для 18.10 ч.2
"""
from utils import build_1810_fabula

# Тест 1: Патент отсутствует (безвизовая страна)
print("=" * 80)
print("ТЕСТ 1: Патент отсутствует")
print("=" * 80)
ctx1 = {
    "work_permit_category": "ПАТЕНТ",
    "work_permit_violation_type": "отсутствует",
    "offender_caught_workplace": "ООО «Лента»",
    "offender_caught_job": "курьер",
    "offender_citizenship": "р. Узбекистан"
}
print(build_1810_fabula(ctx1))
print()

# Тест 2: Патент другой регион
print("=" * 80)
print("ТЕСТ 2: Патент другой регион")
print("=" * 80)
ctx2 = {
    "work_permit_category": "ПАТЕНТ",
    "work_permit_violation_type": "другой_регион",
    "offender_caught_workplace": "ООО «Магнит»",
    "offender_caught_job": "официант",
    "patent_region": "Московская область"
}
print(build_1810_fabula(ctx2))
print()

# Тест 3: Патент другая профессия
print("=" * 80)
print("ТЕСТ 3: Патент другая профессия")
print("=" * 80)
ctx3 = {
    "work_permit_category": "ПАТЕНТ",
    "work_permit_violation_type": "другая_профессия",
    "offender_caught_workplace": "ООО «Строймонтаж»",
    "offender_caught_job": "строитель",
    "patent_profession": "дворник",
    "actual_profession": "строитель"
}
print(build_1810_fabula(ctx3))
print()

# Тест 4: Патент просрочен
print("=" * 80)
print("ТЕСТ 4: Патент просрочен")
print("=" * 80)
ctx4 = {
    "work_permit_category": "ПАТЕНТ",
    "work_permit_violation_type": "просрочен",
    "offender_caught_workplace": "ИП Иванов",
    "offender_caught_job": "курьер"
}
print(build_1810_fabula(ctx4))
print()

# Тест 5: Виза гостевая, разрешение отсутствует
print("=" * 80)
print("ТЕСТ 5: Виза гостевая, разрешение отсутствует")
print("=" * 80)
ctx5 = {
    "work_permit_category": "РАЗРЕШЕНИЕ",
    "work_permit_violation_type": "отсутствует",
    "visa_type": "гостевая",
    "offender_caught_workplace": "к. Марокко",
    "offender_caught_job": "повар"
}
print(build_1810_fabula(ctx5))
print()

# Тест 6: Виза рабочая, разрешение отсутствует
print("=" * 80)
print("ТЕСТ 6: Виза рабочая, разрешение отсутствует")
print("=" * 80)
ctx6 = {
    "work_permit_category": "РАЗРЕШЕНИЕ",
    "work_permit_violation_type": "отсутствует",
    "visa_type": "рабочая",
    "offender_caught_workplace": "ООО «Рестораны Петербурга»",
    "offender_caught_job": "повар"
}
print(build_1810_fabula(ctx6))
print()

# Тест 7: Разрешение другой регион
print("=" * 80)
print("ТЕСТ 7: Разрешение другой регион")
print("=" * 80)
ctx7 = {
    "work_permit_category": "РАЗРЕШЕНИЕ",
    "work_permit_violation_type": "другой_регион",
    "visa_type": "рабочая",
    "offender_caught_workplace": "ООО «Торговый дом»",
    "offender_caught_job": "менеджер"
}
print(build_1810_fabula(ctx7))
print()

# Тест 8: Документ не предъявил
print("=" * 80)
print("ТЕСТ 8: Документ не предъявил")
print("=" * 80)
ctx8 = {
    "work_permit_category": "ПАТЕНТ",
    "work_permit_violation_type": "не_предъявил",
    "offender_caught_workplace": "ООО «Доставка 24»",
    "offender_caught_job": "курьер"
}
print(build_1810_fabula(ctx8))
print()

# Тест 9: ЕАЭС (не требуется разрешение)
print("=" * 80)
print("ТЕСТ 9: ЕАЭС (не требуется разрешение)")
print("=" * 80)
ctx9 = {
    "work_permit_category": "ЕАЭС",
    "offender_caught_workplace": "ООО «Логистика»",
    "offender_caught_job": "водитель",
    "offender_citizenship": "р. Казахстан"
}
print(build_1810_fabula(ctx9))
print()
