# Отчет о проблемах с заменой плейсхолдеров

**Дата анализа:** 31.01.2026
**Версия:** АвтоПротокол v. 1.2
**Анализируемые модули:** document_gen.py, main_refactored.py, config.py, utils.py

---

## Оглавление

1. [Критические проблемы](#критические-проблемы)
2. [Потенциальные проблемы](#потенциальные-проблемы)
3. [Проблемы архитектуры](#проблемы-архитектуры)
4. [Рекомендации по исправлению](#рекомендации-по-исправлению)
5. [Детальный анализ](#детальный-анализ)

---

## Критические проблемы

### ❌ ПРОБЛЕМА 1: Невозможность обнаружения плейсхолдеров в Word-шаблонах

**Описание:**
Функция `discover_placeholders_in_docx()` из [utils.py:158-170](utils.py#L158-L170) находит только **7 плейсхолдеров** из всех 22 шаблонов, хотя в коде используется гораздо больше полей (~180+ полей в ALL_FIELDS).

**Причина:**
Word при сохранении документов часто разбивает текст плейсхолдеров на несколько XML-элементов:
```xml
<!-- Ожидается -->
<w:t>{{protocol_number}}</w:t>

<!-- Реально в файле -->
<w:t>{{proto</w:t><w:t>col_number}}</w:t>
```

**Найденные плейсхолдеры:**
```json
{
  "КВИТАНЦИЯ.docx": ["QR"],
  "ПОСТАНОВЛЕНИЕ 18.8-3.1 САМОВЫЕЗД.docx": ["migration_registration_status"],
  "ПРОТОКОЛ АП 18.8-3.1.docx": ["migration_registration_status"],
  "РАСПИСКА РУССКИЙ ЯЗЫК.docx": ["protocol_date"],
  "РАСПИСКА.docx": ["offender_birthdate", "offender_name", "offender_patronymic", "offender_surname"]
}
```

**Локация проблемы:**
- [utils.py:158-170](utils.py#L158-L170) — функция `discover_placeholders_in_docx()`

**Влияние:**
- ⚠️ Невозможно автоматически проверить соответствие плейсхолдеров в шаблонах и полей в коде
- ⚠️ Невозможно автоматически определить обязательные поля для статей
- ⚠️ Сложно отлаживать проблемы с отсутствующими данными в документах

**Текущее решение:**
Используется `SoftUndef` в [document_gen.py:28-31](document_gen.py#L28-L31), который скрывает ошибки, заменяя отсутствующие плейсхолдеры пустой строкой.

---

### ❌ ПРОБЛЕМА 2: Динамически создаваемые поля не добавлены в ALL_FIELDS

**Описание:**
Поля `offender_fio_gen`, `offender_fio_dat`, `offender_fio_acc`, `offender_fio_ins`, `offender_fio_pre` создаются динамически в методе `ensure_inflections()`, но **НЕ добавлены** в `ALL_FIELDS` в config.py.

**Локация проблемы:**
- [main_refactored.py:1089-1095](main_refactored.py#L1089-L1095) — создание offender_fio_*
```python
for suf in ["gen", "dat", "acc", "ins", "pre"]:
    fio = " ".join([
        self.field_vars.get(f"offender_surname_{suf}", tk.StringVar()).get().strip(),
        self.field_vars.get(f"offender_name_{suf}", tk.StringVar()).get().strip(),
        self.field_vars.get(f"offender_patronymic_{suf}", tk.StringVar()).get().strip(),
    ]).strip()
    self.field_vars[f"offender_fio_{suf}"] = tk.StringVar(value=fio)
```

- [config.py:166-174](config.py#L166-L174) — формирование ALL_FIELDS (offender_fio_* отсутствуют)
```python
ALL_FIELDS = []
for f in FIELDS_PROTOCOL + FIELDS_OFFENDER + list(HIDDEN_FIELDS):
    if f not in ALL_FIELDS:
        ALL_FIELDS.append(f)

# Добавляем поля склонений
for k in INFLECT_FIELDS:
    if k not in ALL_FIELDS:
        ALL_FIELDS.append(k)
# ❌ offender_fio_* НЕ добавлены
```

**Влияние:**
- ⚠️ Поля `offender_fio_*` НЕ сохраняются в базу данных
- ⚠️ При повторной загрузке карточки эти поля будут пересчитаны заново
- ⚠️ Если шаблоны используют `{{offender_fio_gen}}` вместо `{{offender_surname_gen}} {{offender_name_gen}} {{offender_patronymic_gen}}`, данные будут потеряны при перезагрузке

**Как проверить:**
1. Открыть существующую карточку
2. Проверить, есть ли в БД колонки offender_fio_gen/dat/acc/ins/pre
3. Если НЕТ — проблема подтверждена

---

## Потенциальные проблемы

### ⚠️ ПРОБЛЕМА 3: Дублирование полей offense_address и violation_address

**Описание:**
В коде создается алиас `violation_address` для `offense_address`, но в `FIELDS_PROTOCOL` указано только `offense_address`.

**Локация проблемы:**
- [config.py:115](config.py#L115) — FIELDS_PROTOCOL содержит только "offense_address"
```python
FIELDS_PROTOCOL = [
    "protocol_number",
    "violation_date", "violation_time",
    "offense_address",  # ← только это поле
    # ...
]
```

- [main_refactored.py:2459](main_refactored.py#L2459) — создание алиаса
```python
# Алиас для совместимости с шаблонами (violation_address = offense_address)
ctx["violation_address"] = ctx.get("offense_address", "")
```

**Влияние:**
- ✅ Шаблоны могут использовать ЛИБО `{{offense_address}}` ЛИБО `{{violation_address}}`
- ⚠️ Если пользователь вручную заполнит оба поля в БД, будет непонятно, какое использовать
- ⚠️ Название `violation_address` более логично (адрес правонарушения), чем `offense_address`

**Рекомендация:**
Использовать единое название во всем проекте.

---

### ⚠️ ПРОБЛЕМА 4: Конфликт имен полей руководителей

**Описание:**
В коде используются ДВА набора полей для руководителей:
1. **Специфичные поля** (заполняются в `apply_manager()`):
   - `police_chief_*` — начальник ОП
   - `chief_*` — начальник УМВД
   - `detention_chief_*` — начальник ЦВСИГ

2. **Единый подписант** (заполняются в `gather_context()` через `resolve_sign_officer()`):
   - `sign_position`, `sign_rank`, `sign_surname`, `sign_initials`

**Локация проблемы:**
- [main_refactored.py:852-872](main_refactored.py#L852-L872) — метод `apply_manager()`
```python
if role == "op":
    self.field_vars["op_unit"].set(unit or "")
    self.field_vars["police_chief_position"].set(position or "")  # ← police_chief_*
    self.field_vars["police_chief_rank"].set(rank or "")
    self.field_vars["police_chief_surname"].set(surname or "")
    self.field_vars["police_chief_initials"].set(initials or "")
elif role == "umvd":
    self.field_vars["umvd_unit"].set(unit or "")
    self.field_vars["chief_position"].set(position or "")  # ← chief_*
    self.field_vars["chief_rank"].set(rank or "")
    self.field_vars["chief_surname"].set(surname or "")
    self.field_vars["chief_initials"].set(initials or "")
else:  # cvsig
    self.field_vars["cvsig_unit"].set(unit or "")
    self.field_vars["detention_chief_position"].set(position or "")  # ← detention_chief_*
    self.field_vars["detention_chief_rank"].set(rank or "")
    self.field_vars["detention_chief_surname"].set(surname or "")
    self.field_vars["detention_chief_initials"].set(initials or "")
```

- [main_refactored.py:2434-2449](main_refactored.py#L2434-L2449) — gather_context()
```python
# Единый подписант для постановления (self_leave -> ОП, deportation -> УМВД)
op_data = {}
umvd_data = {}

if hasattr(self, "_mgr_op") and self.cb_op.current() >= 0:
    row = self._mgr_op[self.cb_op.current()]
    op_data = {"position": row[2] or "", "rank": row[3] or "",
               "surname": row[4] or "", "initials": row[5] or ""}

if hasattr(self, "_mgr_umvd") and self.cb_umvd.current() >= 0:
    row = self._mgr_umvd[self.cb_umvd.current()]
    umvd_data = {"position": row[2] or "", "rank": row[3] or "",
                 "surname": row[4] or "", "initials": row[5] or ""}

sign_officer = resolve_sign_officer(self.decision_type.get(), op_data, umvd_data)
ctx.update(sign_officer)  # ← добавляет sign_position, sign_rank, sign_surname, sign_initials
```

- [utils.py:261-281](utils.py#L261-L281) — функция `resolve_sign_officer()`
```python
def resolve_sign_officer(decision_type: str, op_data: dict, umvd_data: dict) -> dict:
    """
    Возвращает единого подписанта для постановления.
    op_data/umvd_data: {position, rank, surname, initials}
    """
    if decision_type == "self_leave":
        # Самовыезд - подписывает начальник ОП
        return {
            "sign_position": op_data.get("position", ""),
            "sign_rank": op_data.get("rank", ""),
            "sign_surname": op_data.get("surname", ""),
            "sign_initials": op_data.get("initials", "")
        }
    else:
        # Выдворение - подписывает начальник УМВД
        return {
            "sign_position": umvd_data.get("position", ""),
            "sign_rank": umvd_data.get("rank", ""),
            "sign_surname": umvd_data.get("surname", ""),
            "sign_initials": umvd_data.get("initials", "")
        }
```

**Влияние:**
- ⚠️ Если шаблоны ПОСТАНОВЛЕНИЙ используют `{{chief_*}}` вместо `{{sign_*}}`, данные будут **НЕПРАВИЛЬНЫЕ**:
  - При самовыезде вместо начальника ОП подставится начальник УМВД
  - При выдворении данные будут правильными
- ⚠️ Если шаблоны РАПОРТОВ и ПРОТОКОЛОВ используют `{{sign_*}}`, данные будут отсутствовать
- ✅ Правильная логика: ПОСТАНОВЛЕНИЯ → `{{sign_*}}`, РАПОРТЫ/ПРОТОКОЛЫ → специфичные поля

**Как проверить:**
1. Открыть шаблон "ПОСТАНОВЛЕНИЕ 18.8-3.1 САМОВЫЕЗД.docx"
2. Найти плейсхолдеры для подписанта
3. Если используется `{{chief_*}}` — проблема подтверждена
4. Если используется `{{sign_*}}` — всё правильно

---

### ⚠️ ПРОБЛЕМА 5: Недостаточная валидация контекста перед рендерингом

**Описание:**
В `document_gen.py` используется `SoftUndef`, который заменяет отсутствующие плейсхолдеры пустой строкой **без предупреждения**.

**Локация проблемы:**
- [document_gen.py:28-31](document_gen.py#L28-L31) — класс SoftUndef
```python
class SoftUndef(Undefined):
    """Не выбрасывает ошибку при пустых плейсхолдерах, возвращает пустую строку"""
    def _fail_with_undefined_error(self, *args, **kwargs):
        return ""
```

- [document_gen.py:272](document_gen.py#L272) — использование SoftUndef
```python
env = Environment(undefined=SoftUndef, autoescape=False)
```

**Влияние:**
- ⚠️ Если в контексте отсутствует плейсхолдер, в документе появится **пустое место**
- ⚠️ Ошибки обнаруживаются только при просмотре готовых документов
- ⚠️ Сложно отлаживать проблемы с отсутствующими данными

**Рекомендация:**
Добавить логирование или предупреждения при обращении к отсутствующим плейсхолдерам.

---

## Проблемы архитектуры

### 📋 ПРОБЛЕМА 6: Отсутствие централизованного реестра плейсхолдеров

**Описание:**
Нет единого места, где перечислены **ВСЕ** плейсхолдеры, используемые в шаблонах.

**Локация проблемы:**
- Плейсхолдеры разбросаны по разным местам:
  - `ALL_FIELDS` в [config.py:166-174](config.py#L166-L174)
  - Динамически создаваемые в `gather_context()` [main_refactored.py:2402-2479](main_refactored.py#L2402-L2479)
  - Динамически создаваемые в `ensure_inflections()` [main_refactored.py:1031-1097](main_refactored.py#L1031-L1097)
  - Фильтры Jinja2 в шаблонах (например, `{{offender_surname|ru_gen}}`)

**Влияние:**
- ⚠️ Невозможно автоматически проверить полноту данных перед генерацией
- ⚠️ При добавлении нового поля легко забыть добавить его во все нужные места
- ⚠️ Сложно поддерживать синхронизацию между кодом и шаблонами

**Рекомендация:**
Создать централизованный реестр плейсхолдеров с описанием, где они формируются и в каких шаблонах используются.

---

### 📋 ПРОБЛЕМА 7: Сложность отслеживания потока данных

**Описание:**
Данные для контекста собираются из **множества источников**:

1. `field_vars` (основные поля из UI)
2. `PAYMENT` (платежные реквизиты из config.py)
3. Динамически вычисляемые поля (УИН, penalty_article_*)
4. Данные из БД для руководителей
5. Склонения ФИО
6. Алиасы (violation_address, offender_fio_*)
7. Данные о стране (work_permit_category)

**Локация проблемы:**
- [main_refactored.py:2402-2479](main_refactored.py#L2402-L2479) — метод `gather_context()`

**Влияние:**
- ⚠️ Сложно отлаживать проблемы с отсутствующими или неправильными данными
- ⚠️ Высокая вероятность забыть добавить новое поле в контекст
- ⚠️ Код метода `gather_context()` будет постоянно расти

**Рекомендация:**
Разбить `gather_context()` на несколько методов:
- `_gather_basic_fields()` — основные поля из field_vars
- `_gather_article_data()` — данные статьи
- `_gather_payment_data()` — платежные реквизиты
- `_gather_managers_data()` — данные руководителей
- `_gather_inflections()` — склонения ФИО
- `_gather_country_data()` — данные о стране

---

## Рекомендации по исправлению

### 🔧 Рекомендация 1: Улучшить функцию обнаружения плейсхолдеров

**Проблема:** [ПРОБЛЕМА 1](#-проблема-1-невозможность-обнаружения-плейсхолдеров-в-word-шаблонах)

**Решение:**
Использовать библиотеку `python-docx` для чтения полного текста документа, а не парсинга XML:

```python
from docx import Document

def discover_placeholders_in_docx_improved(path: Path) -> set:
    """Находит все плейсхолдеры {{ field_name }} в docx-файле"""
    names = set()
    try:
        doc = Document(path)

        # Извлекаем текст из всех параграфов
        full_text = "\n".join([para.text for para in doc.paragraphs])

        # Извлекаем текст из таблиц
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    full_text += "\n" + cell.text

        # Извлекаем текст из колонтитулов
        for section in doc.sections:
            if section.header:
                for para in section.header.paragraphs:
                    full_text += "\n" + para.text
            if section.footer:
                for para in section.footer.paragraphs:
                    full_text += "\n" + para.text

        # Находим все плейсхолдеры
        for match in re.finditer(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}", full_text):
            names.add(match.group(1))

        # Также находим фильтры Jinja2: {{field|filter}}
        for match in re.finditer(r"\{\{\s*([a-zA-Z0-9_]+)\s*\|", full_text):
            names.add(match.group(1))

    except Exception as e:
        print(f"Ошибка при чтении {path}: {e}")

    return names
```

**Файл для изменения:** [utils.py:158-170](utils.py#L158-L170)

---

### 🔧 Рекомендация 2: Добавить offender_fio_* в ALL_FIELDS и БД

**Проблема:** [ПРОБЛЕМА 2](#-проблема-2-динамически-создаваемые-поля-не-добавлены-в-all_fields)

**Решение 1:** Добавить offender_fio_* в config.py:

```python
# config.py

# Добавить после INFLECT_FIELDS
INFLECT_FIO_FIELDS = [f"offender_fio_{s}" for s in ["gen", "dat", "acc", "ins", "pre"]]

# Добавить в ALL_FIELDS
for k in INFLECT_FIO_FIELDS:
    if k not in ALL_FIELDS:
        ALL_FIELDS.append(k)
```

**Решение 2:** Сохранять offender_fio_* в БД при сохранении карточки:

```python
# main_refactored.py, метод save_case()

# Перед сохранением убедиться, что offender_fio_* заполнены
for suf in ["gen", "dat", "acc", "ins", "pre"]:
    fio_key = f"offender_fio_{suf}"
    if fio_key not in self.field_vars or not self.field_vars[fio_key].get():
        # Создаем, если отсутствует
        fio = " ".join([
            self.field_vars.get(f"offender_surname_{suf}", tk.StringVar()).get().strip(),
            self.field_vars.get(f"offender_name_{suf}", tk.StringVar()).get().strip(),
            self.field_vars.get(f"offender_patronymic_{suf}", tk.StringVar()).get().strip(),
        ]).strip()
        self.field_vars[fio_key] = tk.StringVar(value=fio)
```

**Файлы для изменения:**
- [config.py:166-174](config.py#L166-L174)
- [database.py:26-145](database.py#L26-L145) — `init_db()`

---

### 🔧 Рекомендация 3: Унифицировать offense_address и violation_address

**Проблема:** [ПРОБЛЕМА 3](#-проблема-3-дублирование-полей-offense_address-и-violation_address)

**Решение:** Использовать единое имя `violation_address` везде:

1. Переименовать в `FIELDS_PROTOCOL`:
```python
# config.py
FIELDS_PROTOCOL = [
    "protocol_number",
    "violation_date", "violation_time",
    "violation_address",  # ← было offense_address
    # ...
]
```

2. Переименовать в UI и БД (миграция):
```python
# database.py, в init_db()
# Добавить миграцию для переименования колонки
c.execute("ALTER TABLE cases RENAME COLUMN offense_address TO violation_address")
```

3. Удалить алиас из `gather_context()`:
```python
# main_refactored.py, метод gather_context()
# УДАЛИТЬ строку:
# ctx["violation_address"] = ctx.get("offense_address", "")
```

**Файлы для изменения:**
- [config.py:115](config.py#L115)
- [main_refactored.py:2459](main_refactored.py#L2459)
- [database.py](database.py) — добавить миграцию

---

### 🔧 Рекомендация 4: Проверить корректность полей руководителей в шаблонах

**Проблема:** [ПРОБЛЕМА 4](#-проблема-4-конфликт-имен-полей-руководителей)

**Решение:**
1. Открыть ВСЕ шаблоны и проверить, какие поля используются:
   - ПОСТАНОВЛЕНИЯ → должны использовать `{{sign_*}}`
   - РАПОРТЫ → должны использовать `{{police_chief_*}}` (составитель = ОП)
   - ПРОТОКОЛЫ АП → должны использовать `{{employee_*}}` (составитель)
   - РАПОРТ ЦВСИГ → должен использовать `{{detention_chief_*}}`

2. Если в ПОСТАНОВЛЕНИЯХ используется `{{chief_*}}`:
```python
# ВАРИАНТ A: Добавить алиасы в gather_context()
ctx["chief_position"] = sign_officer["sign_position"]
ctx["chief_rank"] = sign_officer["sign_rank"]
ctx["chief_surname"] = sign_officer["sign_surname"]
ctx["chief_initials"] = sign_officer["sign_initials"]
```

```python
# ВАРИАНТ B (лучше): Исправить шаблоны
# Заменить в шаблонах {{chief_*}} на {{sign_*}}
```

**Файлы для проверки:**
- Все шаблоны в `templates/`
- [main_refactored.py:2434-2449](main_refactored.py#L2434-L2449)

---

### 🔧 Рекомендация 5: Добавить валидацию контекста перед рендерингом

**Проблема:** [ПРОБЛЕМА 5](#-проблема-5-недостаточная-валидация-контекста-перед-рендерингом)

**Решение:** Создать класс `LoggingSoftUndef`, который логирует обращения к отсутствующим плейсхолдерам:

```python
# document_gen.py

import logging

class LoggingSoftUndef(Undefined):
    """Логирует обращения к отсутствующим плейсхолдерам и возвращает пустую строку"""

    def _fail_with_undefined_error(self, *args, **kwargs):
        # Получаем имя плейсхолдера из контекста вызова
        try:
            import inspect
            frame = inspect.currentframe()
            if frame and frame.f_back:
                local_vars = frame.f_back.f_locals
                if "_undefined_name" in local_vars:
                    name = local_vars["_undefined_name"]
                    logging.warning(f"Плейсхолдер '{name}' отсутствует в контексте")
        except:
            pass

        return ""

# Использовать LoggingSoftUndef вместо SoftUndef
env = Environment(undefined=LoggingSoftUndef, autoescape=False)
```

**Дополнительно:** Добавить функцию валидации контекста:

```python
# document_gen.py

def validate_context(ctx: dict, required_fields: set) -> tuple[bool, list]:
    """
    Проверяет наличие обязательных полей в контексте

    Returns:
        (all_present: bool, missing_fields: list)
    """
    missing = []
    for field in required_fields:
        if field not in ctx or not str(ctx[field]).strip():
            missing.append(field)

    return (len(missing) == 0, missing)

# Использовать перед рендерингом
def render_docx(tpl_path: Path, ctx: dict, out_path: Path):
    # Извлекаем плейсхолдеры из шаблона
    required_fields = discover_placeholders_in_docx_improved(tpl_path)

    # Проверяем наличие всех полей
    all_present, missing = validate_context(ctx, required_fields)

    if not all_present:
        logging.warning(f"Шаблон {tpl_path.name}: отсутствуют поля {missing}")

    # ... остальной код рендеринга
```

**Файл для изменения:** [document_gen.py:28-31, 262-314](document_gen.py#L28-L314)

---

### 🔧 Рекомендация 6: Создать централизованный реестр плейсхолдеров

**Проблема:** [ПРОБЛЕМА 6](#-проблема-6-отсутствие-централизованного-реестра-плейсхолдеров)

**Решение:** Создать файл `placeholder_registry.py`:

```python
# placeholder_registry.py

"""
Централизованный реестр всех плейсхолдеров, используемых в шаблонах
"""

# Базовые поля из field_vars
BASE_FIELDS = {
    # Протокол
    "protocol_number": "Номер протокола",
    "violation_date": "Дата нарушения",
    "violation_time": "Время нарушения",
    # ... все поля из FIELDS_PROTOCOL и FIELDS_OFFENDER
}

# Вычисляемые поля
COMPUTED_FIELDS = {
    "penalty_article_number": "Номер статьи (из ARTICLE_CFG)",
    "penalty_article_part": "Часть статьи (из ARTICLE_CFG)",
    "uin": "УИН (вычисляется из номера протокола)",
    "protocol_date_iso": "Дата протокола в ISO формате",
    "penalty_decision_place_org": "Орган, вынесший постановление",
    "penalty_decision_place_address": "Адрес органа",
}

# Поля руководителей
MANAGER_FIELDS = {
    # Единый подписант (ПОСТАНОВЛЕНИЯ)
    "sign_position": "Должность подписанта",
    "sign_rank": "Звание подписанта",
    "sign_surname": "Фамилия подписанта",
    "sign_initials": "Инициалы подписанта",

    # Начальник ОП (РАПОРТЫ)
    "police_chief_position": "Должность нач. ОП",
    "police_chief_rank": "Звание нач. ОП",
    "police_chief_surname": "Фамилия нач. ОП",
    "police_chief_initials": "Инициалы нач. ОП",

    # Начальник УМВД
    "chief_position": "Должность нач. УМВД",
    "chief_rank": "Звание нач. УМВД",
    "chief_surname": "Фамилия нач. УМВД",
    "chief_initials": "Инициалы нач. УМВД",

    # Начальник ЦВСИГ
    "detention_chief_position": "Должность нач. ЦВСИГ",
    "detention_chief_rank": "Звание нач. ЦВСИГ",
    "detention_chief_surname": "Фамилия нач. ЦВСИГ",
    "detention_chief_initials": "Инициалы нач. ЦВСИГ",
}

# Склонения ФИО
INFLECTION_FIELDS = {
    f"offender_{part}_{case}": f"{part_name} ({case_name})"
    for part, part_name in [("surname", "Фамилия"), ("name", "Имя"), ("patronymic", "Отчество")]
    for case, case_name in [("gen", "род."), ("dat", "дат."), ("acc", "вин."),
                            ("ins", "тв."), ("pre", "пред.")]
}

# Полные ФИО по падежам
FIO_FIELDS = {
    "offender_fio_gen": "ФИО (родительный)",
    "offender_fio_dat": "ФИО (дательный)",
    "offender_fio_acc": "ФИО (винительный)",
    "offender_fio_ins": "ФИО (творительный)",
    "offender_fio_pre": "ФИО (предложный)",
}

# Платежные реквизиты
PAYMENT_FIELDS = {
    "payment_kpp": "КПП получателя",
    "payment_inn": "ИНН получателя",
    "payment_oktmo": "ОКТМО",
    "payment_account": "Счет получателя",
    "payment_bik": "БИК банка",
    "payment_corr": "Корр. счет",
    "payment_kbk": "КБК",
}

# Специальные плейсхолдеры
SPECIAL_FIELDS = {
    "QR": "QR-код для квитанции (InlineImage)",
}

# Алиасы
ALIASES = {
    "violation_address": "offense_address",
}

# Все плейсхолдеры
ALL_PLACEHOLDERS = {
    **BASE_FIELDS,
    **COMPUTED_FIELDS,
    **MANAGER_FIELDS,
    **INFLECTION_FIELDS,
    **FIO_FIELDS,
    **PAYMENT_FIELDS,
    **SPECIAL_FIELDS,
}

def get_placeholder_description(name: str) -> str:
    """Возвращает описание плейсхолдера"""
    # Проверяем алиасы
    if name in ALIASES:
        name = ALIASES[name]

    return ALL_PLACEHOLDERS.get(name, f"❌ НЕИЗВЕСТНЫЙ ПЛЕЙСХОЛДЕР: {name}")
```

**Использование:**
```python
# В document_gen.py перед рендерингом
from placeholder_registry import get_placeholder_description

for placeholder in missing_fields:
    desc = get_placeholder_description(placeholder)
    logging.warning(f"Отсутствует {placeholder}: {desc}")
```

---

### 🔧 Рекомендация 7: Рефакторинг метода gather_context()

**Проблема:** [ПРОБЛЕМА 7](#-проблема-7-сложность-отслеживания-потока-данных)

**Решение:** Разбить на несколько методов:

```python
# main_refactored.py

def gather_context(self):
    """Собирает полный контекст для рендеринга шаблонов"""
    ctx = {}

    # Базовые поля из UI
    ctx.update(self._gather_basic_fields())

    # Данные статьи
    ctx.update(self._gather_article_data())

    # Платежные реквизиты
    ctx.update(self._gather_payment_data())

    # Данные руководителей и подписанта
    ctx.update(self._gather_managers_data())

    # Склонения ФИО
    ctx.update(self._gather_inflections())

    # Данные о стране
    ctx.update(self._gather_country_data())

    # Алиасы для обратной совместимости
    ctx.update(self._gather_aliases())

    return ctx

def _gather_basic_fields(self) -> dict:
    """Собирает базовые поля из field_vars"""
    ctx = {k: v.get().strip() for k, v in self.field_vars.items()}

    # Автозаполнение инициалов
    if not ctx.get("offender_initials"):
        ctx["offender_initials"] = compute_initials(
            ctx.get("offender_name", ""),
            ctx.get("offender_patronymic", "")
        )

    return ctx

def _gather_article_data(self) -> dict:
    """Собирает данные о статье"""
    art = self.article_key.get()
    return {
        "penalty_article_number": ARTICLE_CFG[art]["article_number"],
        "penalty_article_part": ARTICLE_CFG[art]["article_part"],
    }

def _gather_payment_data(self) -> dict:
    """Собирает платежные реквизиты"""
    ctx = dict(PAYMENT)

    # УИН
    ctx["uin"] = self.field_vars["uin"].get() or calc_uin_from_protocol(
        self.field_vars["protocol_number"].get()
    )

    # ISO дата протокола
    iso = parse_ddmmyyyy_to_iso(self.field_vars["protocol_date"].get())
    ctx["protocol_date_iso"] = iso or ""
    self.field_vars["protocol_date_iso"].set(ctx["protocol_date_iso"])

    return ctx

def _gather_managers_data(self) -> dict:
    """Собирает данные руководителей и определяет подписанта"""
    ctx = {}

    # Орган и адрес вынесения постановления
    org = ""
    addr = ""

    if self.decision_type.get() == "deportation":
        idx = self.cb_umvd.current()
        if idx is not None and idx >= 0 and getattr(self, "_mgr_umvd", None):
            row = self._mgr_umvd[idx]
            org = row[1] or ""   # department
            addr = row[7] or ""  # address
    else:
        idx = self.cb_op.current()
        if idx is not None and idx >= 0 and getattr(self, "_mgr_op", None):
            row = self._mgr_op[idx]
            org = row[1] or ""
            addr = row[7] or ""

    ctx["penalty_decision_place_org"] = org
    ctx["penalty_decision_place_address"] = addr

    # Единый подписант
    op_data = {}
    umvd_data = {}

    if hasattr(self, "_mgr_op") and self.cb_op.current() >= 0:
        row = self._mgr_op[self.cb_op.current()]
        op_data = {
            "position": row[2] or "",
            "rank": row[3] or "",
            "surname": row[4] or "",
            "initials": row[5] or ""
        }

    if hasattr(self, "_mgr_umvd") and self.cb_umvd.current() >= 0:
        row = self._mgr_umvd[self.cb_umvd.current()]
        umvd_data = {
            "position": row[2] or "",
            "rank": row[3] or "",
            "surname": row[4] or "",
            "initials": row[5] or ""
        }

    sign_officer = resolve_sign_officer(self.decision_type.get(), op_data, umvd_data)
    ctx.update(sign_officer)

    return ctx

def _gather_inflections(self) -> dict:
    """Собирает склонения ФИО"""
    ctx = {}

    # Склонения по частям (surname_gen, name_gen, patronymic_gen, ...)
    # уже есть в field_vars

    # Полные ФИО по падежам
    for suf in ["gen", "dat", "acc", "ins", "pre"]:
        key = f"offender_fio_{suf}"
        var = self.field_vars.get(key)
        if var:
            ctx[key] = var.get()

    return ctx

def _gather_country_data(self) -> dict:
    """Собирает данные о стране гражданства"""
    ctx = {}

    if self._selected_country_data:
        ctx["country_id"] = self._selected_country_data[0]
        ctx["work_permit_category"] = self._selected_country_data[2]
    else:
        # Пытаемся определить из гражданства через БД
        citizenship = self.field_vars.get("offender_citizenship", tk.StringVar()).get().strip()
        if citizenship:
            country_info = get_country_by_display(citizenship)
            if country_info:
                ctx["country_id"] = country_info[0]
                ctx["work_permit_category"] = country_info[2]

    return ctx

def _gather_aliases(self) -> dict:
    """Собирает алиасы для обратной совместимости"""
    # Пока пустой, но можно добавить алиасы при необходимости
    return {}
```

**Файл для изменения:** [main_refactored.py:2402-2479](main_refactored.py#L2402-L2479)

---

## Детальный анализ

### Анализ document_gen.py

**Функция `render_docx()`:**
- ✅ Использует `docxtpl.DocxTemplate` для рендеринга
- ✅ Регистрирует фильтры Jinja2 для склонений
- ✅ Регистрирует глобальные функции для ФИО
- ⚠️ Использует `SoftUndef` — скрывает ошибки отсутствующих плейсхолдеров
- ✅ Генерирует QR-код для квитанций
- ✅ Создает директорию для выходных файлов

**Проблемы:**
1. Нет валидации контекста перед рендерингом
2. Нет логирования обращений к отсутствующим плейсхолдерам
3. QR-код генерируется только для файлов с "КВИТАНЦИЯ" в имени

---

### Анализ main_refactored.py

**Метод `gather_context()`:**
- ✅ Собирает данные из field_vars
- ✅ Добавляет платежные реквизиты
- ✅ Вычисляет УИН
- ✅ Определяет подписанта (самовыезд/выдворение)
- ⚠️ Создает алиас violation_address
- ⚠️ Код сложный и трудно поддерживать

**Метод `ensure_inflections()`:**
- ✅ Показывает диалог подтверждения склонений
- ✅ Создает offender_fio_* из частей ФИО
- ⚠️ offender_fio_* не добавлены в ALL_FIELDS
- ⚠️ Склонения могут быть потеряны при перезагрузке

**Метод `apply_manager()`:**
- ✅ Заполняет специфичные поля руководителей
- ⚠️ Названия полей отличаются от используемых в gather_context()

---

### Анализ config.py

**FIELDS_PROTOCOL, FIELDS_OFFENDER:**
- ✅ Содержат основные поля
- ⚠️ Нет offender_fio_*
- ⚠️ Нет sign_*

**HIDDEN_FIELDS:**
- ✅ Содержат служебные поля
- ✅ Включены в ALL_FIELDS

**INFLECT_FIELDS:**
- ✅ Содержат склонения по частям (surname_gen, name_gen, ...)
- ⚠️ Не содержат полные ФИО (offender_fio_*)

---

### Анализ utils.py

**Функция `discover_placeholders_in_docx()`:**
- ❌ Работает некорректно из-за разбиения плейсхолдеров в XML
- ❌ Находит только 7 из многих плейсхолдеров
- ❌ Использует регулярное выражение на XML вместо чтения полного текста

**Функция `resolve_sign_officer()`:**
- ✅ Правильно определяет подписанта в зависимости от решения
- ✅ Возвращает словарь с sign_*

---

## Приоритет исправлений

### Высокий приоритет (критичные проблемы):

1. ⚠️ **[ПРОБЛЕМА 1]** Улучшить функцию `discover_placeholders_in_docx()`
   - Использовать `python-docx` для чтения полного текста

2. ⚠️ **[ПРОБЛЕМА 2]** Добавить `offender_fio_*` в ALL_FIELDS
   - Убедиться, что поля сохраняются в БД

3. ⚠️ **[ПРОБЛЕМА 4]** Проверить корректность полей руководителей в шаблонах
   - ПОСТАНОВЛЕНИЯ должны использовать `{{sign_*}}`
   - РАПОРТЫ должны использовать специфичные поля

### Средний приоритет (потенциальные проблемы):

4. ⚠️ **[ПРОБЛЕМА 3]** Унифицировать `offense_address` и `violation_address`
   - Выбрать одно название

5. ⚠️ **[ПРОБЛЕМА 5]** Добавить валидацию и логирование
   - Создать `LoggingSoftUndef`
   - Добавить функцию `validate_context()`

### Низкий приоритет (улучшения архитектуры):

6. 📋 **[ПРОБЛЕМА 6]** Создать централизованный реестр плейсхолдеров
   - Создать `placeholder_registry.py`

7. 📋 **[ПРОБЛЕМА 7]** Рефакторинг метода `gather_context()`
   - Разбить на несколько методов

---

## Контрольный список для проверки шаблонов

### Для каждого шаблона проверить:

- [ ] Все плейсхолдеры присутствуют в контексте
- [ ] Названия плейсхолдеров совпадают с полями в config.py
- [ ] Для постановлений используется `{{sign_*}}`, а не `{{chief_*}}`
- [ ] Для рапортов используются специфичные поля (police_chief_*, detention_chief_*)
- [ ] Склонения ФИО: используются ли `{{offender_fio_gen}}` или `{{offender_surname_gen}} {{offender_name_gen}}...`
- [ ] QR-код в квитанции: `{{QR}}`

---

## Заключение

Выявлено **7 проблем** с заменой плейсхолдеров:
- **2 критические** (ПРОБЛЕМЫ 1-2)
- **3 потенциальные** (ПРОБЛЕМЫ 3-5)
- **2 архитектурные** (ПРОБЛЕМЫ 6-7)

**Основные риски:**
1. Отсутствующие данные в документах из-за неправильных имен плейсхолдеров
2. Потеря склонений ФИО при перезагрузке карточки
3. Сложность отладки из-за SoftUndef

**Рекомендации:**
1. Немедленно исправить функцию обнаружения плейсхолдеров
2. Добавить offender_fio_* в ALL_FIELDS и БД
3. Проверить все шаблоны на корректность полей
4. Добавить валидацию и логирование

---

**Дата актуализации:** 31.01.2026
**Следующая проверка:** После внесения исправлений
