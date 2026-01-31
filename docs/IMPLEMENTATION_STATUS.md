# Статус реализации системы шаблонов фабул

## ✅ БЛОК 1: Очистка (ЗАВЕРШЁН)

- [x] Удалён Combobox из вкладки 18.10-2
- [x] Удалены лишние поля UI (Тип нарушения, Тип визы, детали и т.д.)
- [x] Удалены методы пресетов (_preset_*)
- [x] Удалена функция build_1810_fabula() из utils.py
- [x] Удалено предупреждение ЕАЭС

**Результат:** Удалено ~11KB кода

## ✅ БЛОК 2: База данных (ЗАВЕРШЁН)

- [x] Создана таблица fabula_templates
- [x] Добавлено поле fabula_text в таблицу cases

**Структура fabula_templates:**
```sql
CREATE TABLE fabula_templates(
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,         -- Название шаблона
    article_key TEXT NOT NULL,  -- Привязка к статье
    content TEXT NOT NULL,      -- Текст с плейсхолдерами
    category TEXT,              -- Категория
    created_at TEXT,
    updated_at TEXT
)
```

## ⏳ БЛОК 3-5: Осталось реализовать

### 3. Заполнить начальные шаблоны для 18.10-2

Нужно добавить 8 шаблонов в БД:

```python
templates = [
    ("Патент отсутствует", "18.10-2", "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, не имея патента на работу"),
    ("Патент другой регион", "18.10-2", "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, патент на работу выдан на [укажите регион], фактически работал в г. Санкт-Петербурге"),
    # ... остальные 6 шаблонов
]
```

### 4. Добавить поле "Фабула" в главное окно

В main_refactored.py, после поля "Объяснение правонарушителя" (~строка 470):

```python
# Фабула правонарушения
put("Фабула правонарушения", "fabula_text", rR, 1)
w_fabula = EntryWithButtonWidget(
    inner2,
    textvariable=self.field_vars["fabula_text"],
    btn_text="...",
    cmd=self.open_fabula_dialog,
)
w_fabula.grid(row=rR, column=3, sticky="we", padx=(0, 12), pady=4)
self._widgets["fabula_text"] = w_fabula.get_entry_widget()
rR += 1
```

### 5. Создать диалог редактора фабулы

Новый метод `open_fabula_dialog()` по образцу `open_explanation_templates_dialog()`:

**Структура:**
- Левая панель: Listbox со списком шаблонов из БД
- Правая панель верх: Text (readonly) - превью с подставленными значениями
- Правая панель низ: Text (editable) - редактор шаблона
- Dropdown "Вставить плейсхолдер" - вставка {{field_name}}
- Кнопки: "Применить", "Сохранить в БД", "Создать", "Удалить"

### 6. Интеграция в gather_context()

В методе gather_context() (~строка 2040):

```python
# Добавляем фабулу
ctx["fabula_text"] = self.field_vars.get("fabula_text", tk.StringVar()).get()
```

## Рекомендации по завершению

### Вариант A: Продолжить с Claude
Попросите Claude продолжить реализацию блоков 3-6.

### Вариант B: Ручная реализация
1. Запустите `python` и выполните:
```python
from database import conn
import datetime

templates = [
    ("Патент отсутствует", "18.10-2", "осуществлял трудовую деятельность на {{offender_caught_workplace}}, в должности {{offender_caught_job}}, не имея патента на работу", None),
    # ... добавьте все 8 шаблонов
]

with conn() as c:
    for name, article, content, category in templates:
        c.execute("""
            INSERT INTO fabula_templates(name, article_key, content, category, created_at, updated_at)
            VALUES (?, ?, ?, ?, datetime('now'), datetime('now'))
        """, (name, article, content, category))
```

2. Откройте `main_refactored.py` и добавьте поле "Фабула" (см. выше)

3. Скопируйте метод `open_explanation_templates_dialog()` и адаптируйте его для фабул

## Что уже работает

- ✅ База данных готова принимать шаблоны
- ✅ Поле fabula_text есть в таблице cases
- ✅ Весь старый код удалён и не мешает
- ✅ Базовые поля "На кого работал" и "Должность" остались

## След

ующий шаг

**ПРОДОЛЖИТЬ РЕАЛИЗАЦИЮ БЛОКОВ 3-6**

Текущий прогресс: **40%** (2 из 5 блоков завершены)
