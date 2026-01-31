# Рефакторинг кода

## Структура проекта после рефакторинга

```
PROTOCOL v.1.0 Beta/
├── main.py               # Исходный монолитный файл (2325 строк) - СОХРАНЁН
├── main_refactored.py    # Новая точка входа (~500 строк)
├── config.py             # Константы, настройки, пути
├── database.py           # Работа с SQLite
├── utils.py              # Утилиты: УИН, склонение, валидация
├── widgets.py            # Кастомные виджеты (DateEntry, TimeEntry и др.)
├── document_gen.py       # Рендеринг документов Word
├── dialogs.py            # Диалоговые окна
└── protocol.db           # База данных

```

## Модули

### config.py
- Константы приложения (APP_TITLE, PAYMENT, UIN_STATIC_HEAD)
- Пути (APP_ROOT, BASE_DIR, OUT_ROOT, DB_PATH)
- Конфигурация статей (ARTICLE_CFG)
- Группы полей (FIELDS_PROTOCOL, FIELDS_OFFENDER, HIDDEN_FIELDS)
- Падежи (CASES_FULL, CASES)

### database.py
- `conn()` - подключение к БД
- `init_db()` - инициализация таблиц
- `get_state()`, `set_state()` - состояние приложения
- `dbify()` - преобразование для БД

### utils.py
- Морфология: `suggest_fio_cases()`, `_inflect_one()`
- УИН: `calc_uin_from_protocol()`
- Парсинг: `parse_ddmmyyyy_to_iso()`, `sanitize_filename()`
- Валидация: `can_print_package()`, `required_fields_for_article()`
- Плейсхолдеры: `discover_placeholders_in_docx()`

### widgets.py
- `DateEntry` - маскированный ввод даты ДД.ММ.ГГГГ
- `TimeEntry` - маскированный ввод времени ЧЧ:ММ
- `InlineActionEntry` - поле с кнопкой справа
- `DateSplit`, `TimeSplit` - устаревшие виджеты
- `set_now()` - установка текущей даты/времени
- `enable_return_navigation()` - навигация по Enter

### document_gen.py
- `render_docx()` - рендеринг Word из шаблона
- Фильтры Jinja2: `capfirst`, `lowfirst`
- Склонения: `ru_surn`, `ru_name`, `ru_patr`, `ru_gen`, `ru_dat`, `ru_acc`, `ru_ins`, `ru_pre`
- Функции ФИО: `fio_nom`, `fio_gen`, `fio_dat`, `fio_acc`, `fio_ins`, `fio_pre`

### dialogs.py
- `SearchDialog` - поиск дел
- `DocIDDialog` - ввод документа
- `ExplanationDialog` - генерация объяснения
- `InflectConfirmDialog` - подтверждение склонений
- `EmpEdit` - редактирование сотрудника
- `MgrEdit` - редактирование руководителя
- `PersonsDialog` - управление персоналом

### main_refactored.py
- Класс `App` - главное окно приложения
- Точка входа `if __name__ == "__main__"`

## Преимущества рефакторинга

1. **Модульность** - код разбит на логические модули
2. **Переиспользование** - функции можно импортировать в другие проекты
3. **Тестируемость** - каждый модуль можно тестировать отдельно
4. **Читаемость** - проще найти нужный код
5. **Поддержка** - легче вносить изменения

## Запуск

### Старая версия (монолит):
```bash
python main.py
```

### Новая версия (модульная):
```bash
python main_refactored.py
```

## Совместимость

Оба варианта используют одну БД (`protocol.db`) и одни шаблоны документов.
