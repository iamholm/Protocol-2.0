# Архитектура проекта "АвтоПротокол v. 2.0"

## Оглавление
1. [Общее описание](#общее-описание)
2. [Архитектурная схема](#архитектурная-схема)
3. [Структура проекта](#структура-проекта)
4. [Модули и их назначение](#модули-и-их-назначение)
5. [База данных](#база-данных)
6. [Система шаблонов](#система-шаблонов)
7. [UI компоненты](#ui-компоненты)
8. [Генерация документов](#генерация-документов)
9. [Потоки данных](#потоки-данных)
10. [Ключевые особенности](#ключевые-особенности)

---

## Общее описание

**АвтоПротокол v. 1.2** — это десктопное приложение на Python с графическим интерфейсом (Tkinter) для автоматизации составления административных протоколов по миграционному законодательству РФ.

### Основные характеристики
- **Язык**: Python 3.x
- **UI Framework**: Tkinter + ttk
- **База данных**: SQLite 3
- **Шаблонизация**: Jinja2 + docxtpl (python-docx)
- **Морфология**: pymorphy3 / pymorphy2
- **Размер кодовой базы**: ~8,845 строк Python-кода
- **Количество шаблонов**: 27 документов Word (.docx)

### Поддерживаемые статьи КоАП
1. **18.8 ч.3.1** — уклонение от выезда
2. **18.8 ч.5** — повторность нарушения
3. **18.10 ч.2** — незаконная трудовая деятельность

---

## Архитектурная схема

```
┌─────────────────────────────────────────────────────────────────┐
│                    MAIN APPLICATION LAYER                        │
│              main_refactored.py (App Class)                      │
│         - Главное окно Tkinter (1180x705 px)                    │
│         - Управление вкладками и UI состоянием                  │
│         - Обработка событий и горячих клавиш                    │
└────────────────┬──────────────────┬─────────────────────────────┘
                 │                  │
       ┌─────────▼────────┐  ┌─────▼──────────┐
       │   UI LAYER       │  │  DIALOGS       │
       │   widgets.py     │  │  dialogs.py    │
       │                  │  │                │
       │ - DateEntry      │  │ - SearchDialog │
       │ - TimeEntry      │  │ - DocIDDialog  │
       │ - AutocompleteEntry│ │ - ExplanationDialog│
       │ - InlineActionEntry│ │ - InflectConfirmDialog│
       └─────────┬────────┘  └────────┬───────┘
                 │                    │
                 └────────┬───────────┘
                          │
              ┌───────────▼────────────┐
              │   BUSINESS LOGIC       │
              │      utils.py          │
              │                        │
              │ - Морфология (ФИО)     │
              │ - Расчёт УИН           │
              │ - Валидация данных     │
              │ - Парсинг дат/времени  │
              └───────────┬────────────┘
                          │
         ┌────────────────┼────────────────┐
         │                │                │
    ┌────▼─────┐   ┌─────▼──────┐   ┌────▼──────┐
    │  CONFIG  │   │  DATABASE  │   │ DOCUMENT  │
    │ config.py│   │database.py │   │GENERATOR  │
    │          │   │            │   │document_  │
    │-Константы│   │- SQLite    │   │  gen.py   │
    │-Статьи   │   │- Таблицы   │   │           │
    │-Пути     │   │- CRUD      │   │- Jinja2   │
    │-Реквизиты│   │- Состояние │   │- docxtpl  │
    └──────────┘   └─────┬──────┘   │- QR-коды  │
                         │          │- Морфология│
                    ┌────▼────┐     └─────┬──────┘
                    │protocol │           │
                    │  .db    │           │
                    │         │           │
                    │-cases   │           │
                    │-employees│          │
                    │-managers│           │
                    │-countries│          │
                    │-fabula_templates│  │
                    └─────────┘           │
                                          │
                ┌─────────────────────────▼──────────┐
                │      TEMPLATES & OUTPUT            │
                │                                    │
                │  templates/                output/ │
                │  ├── ПОСТАНОВЛЕНИЕ *.docx         │
                │  ├── ПРОТОКОЛ АП *.docx           │
                │  ├── РАПОРТ *.docx     ───────►   │
                │  ├── ОБЪЯСНЕНИЕ.docx   Готовые    │
                │  └── ... (27 файлов)   документы  │
                └────────────────────────────────────┘
```

---

## Структура проекта

```
Protocol 2.0 - actual/
│
├── main_refactored.py      # Главное окно приложения (150 KB)
├── config.py                # Конфигурация: константы, пути, статьи (9.7 KB)
├── database.py              # Работа с SQLite БД (11.6 KB)
├── utils.py                 # Утилиты: склонение, УИН, валидация (~80 KB)
├── widgets.py               # Кастомные Tkinter виджеты (~120 KB)
├── dialogs.py               # Диалоговые окна (68.4 KB)
├── document_gen.py          # Генерация Word документов (11.4 KB)
│
├── fabula_ui_improved.py    # Улучшенный UI для фабул
├── smart_backspace.py       # Интеллектуальное удаление (Ctrl+Backspace)
├── git_auto_save.py         # Автосохранение в Git
│
├── templates/               # 27 Word шаблонов (.docx)
│   ├── ПОСТАНОВЛЕНИЕ 18.8-3.1 САМОВЫЕЗД.docx
│   ├── ПОСТАНОВЛЕНИЕ 18.8-3.1 ВЫДВОРЕНИЕ.docx
│   ├── ПРОТОКОЛ АП 18.8-3.1.docx
│   ├── РАПОРТ О ВЫЯВЛЕНИИ 18.8-3.1.docx
│   ├── ОБЪЯСНЕНИЕ.docx
│   └── ... (и другие)
│
├── output/                  # Готовые сгенерированные документы
│
├── protocol.db              # SQLite база данных (188 KB)
│
├── load_data.py             # Загрузка данных (страны, шаблоны фабул)
├── populate_fabula_templates.py  # Заполнение шаблонов фабул
├── update_fabula_*.py       # Обновление фабул
├── backup_script.py         # Автоматический бэкап
│
├── test_*.py                # 8 файлов тестирования
│
├── requirements.txt         # Зависимости Python
├── build.bat                # Сборка в EXE (PyInstaller)
├── backup.bat               # Batch-скрипт бэкапа
│
├── countries_full_with_prefixes.csv  # Справочник стран
├── favicon.ico              # Иконка приложения
│
└── *.md                     # Документация (README, отчёты)
```

---

## Модули и их назначение

### 1. main_refactored.py — Главное окно приложения

**Класс**: `App(tk.Tk)`

**Ключевые методы**:
- `__init__()` — инициализация окна, виджетов, горячих клавиш
- `build_layout()` — построение UI: вкладки статей, поля ввода, кнопки
- `rebuild_tabs()` — пересоздание вкладок при смене статьи
- `new_case()` — создание новой карточки
- `save_case()` — сохранение карточки в БД
- `load_case(case_id)` — загрузка карточки из БД
- `build_package()` — генерация пакета документов
- `apply_employee_to_placeholders()` — применение данных составителя
- `apply_manager(role)` — применение данных руководителей (ОП, УМВД, ЦВСИГ)

**UI структура**:
- Верхняя панель: вкладки статей (18.8-3.1 / 18.8-5 / 18.10-2) + кнопка "О программе"
- Панель сотрудников: Составитель, Нач. ОП, Нач. УМВД, Нач. ЦВСИГ
- Внутренние вкладки:
  - **Протокол и процесс**: даты, времена, адреса, УИН
  - **Правонарушитель**: ФИО, документы, гражданство, миграционный учёт
  - **Руководители**: (генерируется динамически по статье)
- Нижняя панель: "Новая карточка", "Сохранить", "Генерируем документы"

**Горячие клавиши**:
- `F1` — справка
- `Ctrl+F` — фокус на № протокола
- `Ctrl+N` — новая карточка
- `Ctrl+S` — сохранить
- `Ctrl+P` — генерировать документы
- `Ctrl+E` — редактирование объяснения
- `Ctrl+C/V/X` — буфер обмена (с поддержкой русской раскладки)
- `Ctrl+Backspace` — интеллектуальное удаление слова

**Особенности**:
- Проверка срока действия программы (до 01.06.2026)
- Автопересчёт УИН при изменении номера протокола
- Автозаполнение инициалов из имени и отчества
- Динамическое семейное положение по полу

---

### 2. config.py — Конфигурация приложения

**Основные константы**:

```python
APP_TITLE = "АвтоПротокол v. 1.2"
ALWAYS_CONFIRM_INFLECTIONS = False  # Показывать диалог склонений
```

**Пути**:
- `APP_ROOT` — корневая директория приложения (поддержка PyInstaller)
- `BASE_DIR` — папка с шаблонами (`templates/`)
- `OUT_ROOT` — папка для готовых документов (`output/`)
- `DB_PATH` — путь к БД (`protocol.db`)

**Платёжные реквизиты** (`PAYMENT`):
```python
{
    "payment_kpp": "784201001",
    "payment_inn": "7830002600",
    "payment_bik": "014030106",
    "payment_kbk": "18811601181019000140",
    # ...
}
```

**УИН (Уникальный идентификатор начисления)**:
```python
UIN_STATIC_HEAD = "1888037825005"  # 13 цифр
UIN_TAIL_DIGITS = 6                 # последние 6 цифр протокола
```

**Конфигурация статей** (`ARTICLE_CFG`):
```python
{
    "18.8-3.1": {
        "title": "18.8 ч.3.1 — уклонение от выезда",
        "files": ["ПОСТАНОВЛЕНИЕ 18.8-3.1 САМОВЫЕЗД.docx", ...],
        "visible_extra": {"migration_purpose", "evasion_date", ...}
    },
    "18.8-5": {...},
    "18.10-2": {...}
}
```

**Группы полей**:
- `FIELDS_PROTOCOL` — 12 полей протокола (даты, номера, адреса)
- `FIELDS_OFFENDER` — 30+ полей правонарушителя
- `HIDDEN_FIELDS` — скрытые поля (в БД есть, в UI нет)
- `INFLECT_FIELDS` — склонения ФИО по 5 падежам
- `ALL_FIELDS` — все поля (180+ полей)

**Падежи русского языка** (`CASES_FULL`):
```python
[
    ("nomn", "nom", "Именительный", "Кто? Что?"),
    ("gent", "gen", "Родительный", "Кого? Чего?"),
    ("datv", "dat", "Дательный", "Кому? Чему?"),
    ("accs", "acc", "Винительный", "Кого? Что?"),
    ("ablt", "ins", "Творительный", "Кем? Чем?"),
    ("loct", "pre", "Предложный", "О ком? О чём?")
]
```

**Семейное положение по полу** (`MARITAL_BY_GENDER`):
```python
{
    "мужской": ["женат", "не женат", "разведён", "вдовец", "холост"],
    "женский": ["замужем", "не замужем", "разведена", "вдова", "незамужняя"]
}
```

---

### 3. database.py — Работа с базой данных

**Основные функции**:

| Функция | Назначение |
|---------|-----------|
| `conn()` | Создание подключения к БД |
| `init_db()` | Инициализация таблиц и индексов |
| `ensure_column(c, table, col, coltype)` | Добавление колонки (миграция схемы) |
| `get_state(key, default)` | Получение настройки приложения |
| `set_state(key, value)` | Сохранение настройки |
| `dbify(value)` | Преобразование значения для БД (пустые → None) |
| `search_countries(query)` | Поиск стран по подстроке |
| `get_country_by_display(name)` | Получение данных страны по имени |

**Таблицы БД**:

#### `cases` — карточки правонарушителей
- **Поля**: `id`, `article_key`, `decision_type`, `protocol_number`, `protocol_date`, `created_at`, `updated_at`
- **+ все поля из `ALL_FIELDS`** (180+ колонок)
- **+ склонения ФИО**: `offender_surname_gen`, `offender_surname_dat`, ... (15 полей)
- **Индексы**: `protocol_number` (unique), `offender_surname`, `article_key`

#### `employees` — составители протоколов
- **Поля**: `id`, `police_department`, `department`, `position`, `rank`, `surname`, `initials`
- **Индекс**: уникальная комбинация (surname, initials, position, rank, police_department)

#### `managers` — руководители
- **Поля**: `id`, `role` ('op'/'umvd'/'cvsig'), `department`, `unit`, `position`, `rank`, `surname`, `initials`, `address`
- **Индекс**: уникальная комбинация (role, surname, initials, position, rank, department)

#### `countries` — справочник стран
- **Поля**: `id`, `name_common`, `name_official`, `name_short`, `name_display`, `state_form`, `display_prefix`, `work_permit_category` (ПАТЕНТ/РАЗРЕШЕНИЕ/БЕЗ_ДОКУМЕНТОВ), `iso_code`, `aliases`
- **Индексы**: `name_display` (unique), `name_common`

#### `fabula_templates` — шаблоны фабул правонарушений
- **Поля**: `id`, `name`, `article_key`, `content` (текст с `{{плейсхолдерами}}`), `category`
- **Индекс**: уникальная пара (name, article_key)

#### `explanation_templates` — шаблоны объяснений
- **Поля**: `id`, `name`, `content`, `article_key`

#### `app_state` — состояние приложения
- **Поля**: `key` (PK), `value`
- Хранит последние выборы сотрудников, руководителей и т.д.

---

### 4. utils.py — Утилиты и бизнес-логика

**Морфология**:
```python
suggest_fio_cases(surname, name, patr, gender)
→ {'offender_surname_gen': '...', 'offender_name_gen': '...', ...}
```
- Склонение ФИО по 5 падежам (gen/dat/acc/ins/pre)
- Сохранение регистра исходного слова (`_preserve_caps`)
- Приоритет на тип слова (Surn/Name/Patr)
- Эвристика неизменяемых фамилий (иностранные на гласную)

**УИН (Уникальный идентификатор начисления)**:
```python
calc_uin_from_protocol("123456")
→ "18880378250050123456" + контрольная цифра
```
- Формула: `<голова 13 цифр>` + `<последние 6 цифр протокола>` + `<контрольная>`
- Контрольная цифра по алгоритму mod 11 (ГОСТ Р 56042-2014)

**Валидация**:
```python
can_print_package(article_key, fields)
→ (True, "") или (False, "сообщение об ошибке")
```
- **18.8-5**: требуется дата предыдущего привлечения (≤365 дней от нарушения)
- **18.8-3.1**: требуются цель въезда, миграционный учёт, дата уклонения/прибытия
- **18.10-2**: предупреждение при оформленном патенте

**Парсинг и нормализация**:
- `parse_ddmmyyyy_to_iso("31.12.2024")` → `"2024-12-31"`
- `sanitize_filename(s)` — очистка от недопустимых символов
- `compute_initials("Иван", "Петрович")` → `"И.П."`
- `_gender_key("мужской")` → `"мужской"` для выбора семейного положения

**Анализ шаблонов**:
```python
discover_placeholders_in_docx(path)
→ {'protocol_number', 'offender_surname', ...}
```
- Извлекает все плейсхолдеры `{{field_name}}` из docx-файла
- Используется для определения обязательных полей
- **⚙️ ИСПРАВЛЕНО (31.01.2026)**: Переписана на использование python-docx для корректного извлечения всех плейсхолдеров
  - Старая версия находила только ~7 плейсхолдеров из-за разбиения Word'ом XML элементов
  - Новая версия находит все ~50+ плейсхолдеров в шаблонах
  - См. [PLACEHOLDER_FIX_REPORT.md](PLACEHOLDER_FIX_REPORT.md)

**Подписант постановления**:
```python
resolve_sign_officer(decision_type, op_data, umvd_data)
→ {'sign_position': '...', 'sign_rank': '...', 'sign_surname': '...', 'sign_initials': '...'}
```
- Самовыезд → подписывает начальник ОП
- Выдворение → подписывает начальник УМВД

---

### 5. widgets.py — Кастомные UI компоненты

**DateEntry** — маскированный ввод даты (ДД.ММ.ГГГГ):
- Автопрыжок через точки
- Валидация при вводе
- Методы: `get_date()` → `datetime.date`, `set_date(dt)`, `set_from_string(s)`, `clear()`

**TimeEntry** — маскированный ввод времени (ЧЧ:ММ):
- Автопрыжок через двоеточие
- Валидация (часы ≤23, минуты ≤59)
- Методы: `get_time_str()` → `"HH:MM"`, `set_time(h, m)`, `clear()`

**DateSplit** (устаревший) — раздельный ввод (день . месяц . год):
- 3 отдельных Entry
- Автопереход между полями
- Синхронизация с StringVar

**TimeSplit** (устаревший) — раздельный ввод (часы : минуты):
- 2 отдельных Entry
- Автопереход между полями

**InlineActionEntry** — Entry с кнопкой действия внутри:
```python
w = InlineActionEntry(parent, textvariable=var, btn_text="…", cmd=callback)
```
- Используется для "Документ удост. личность", "Место жительства" (кнопка "МР")

**AutocompleteEntry** — Entry с выпадающим автодополнением:
```python
w = AutocompleteEntry(parent, search_func=search_countries, on_select=callback)
```
- Асинхронный поиск по мере ввода (debounce 300 мс)
- Выпадающий список с результатами
- Навигация стрелками, выбор Enter или мышью
- Используется для "Гражданство"

**Вспомогательные функции**:
- `set_now(date_var, time_var)` — установка текущих даты/времени
- `enable_return_navigation(root)` — навигация по Enter между полями
- `add_clipboard_bindings(widget)` — привязка операций с буфером обмена

---

### 6. dialogs.py — Диалоговые окна

**SearchDialog** — поиск дел:
- Поиск по фамилии (живая фильтрация)
- Таблица с результатами: № протокола, дата, статья, ФИО, дата обновления
- Двойной клик → загрузка карточки
- Лимит 300 последних дел

**DocIDDialog** — ввод документа, удостоверяющего личность:
- Выбор типа: паспорт иностранного гражданина, вид на жительство и т.д.
- Поля: серия, номер, дата выдачи, кем выдан
- Формат вывода: `"паспорт иностранного гражданина: серия ..., № ..., выдан ..., дата выдачи ..."`

**ExplanationDialog** — редактирование объяснения:
- Многострочное текстовое поле (Text)
- Кнопка "Сформировать (черновик)" — автозаполнение шаблоном
- Шаблон: `"Я, <ФИО>, дата рождения <дата>, место рождения <место>, поясняю: факт правонарушения мне понятен, с протоколом ознакомлен(а). Замечания и дополнения изложены. От дачи показаний не отказываюсь."`

**InflectConfirmDialog** — подтверждение склонений ФИО:
- Таблица падежей × части ФИО (4 видимых падежа × 3 поля)
- Режимы: read-only (по умолчанию) и редактирование
- Автозаполнение из морфологии
- Горячие клавиши: `Ctrl+E` — редактирование, `Enter` — сохранить
- Скрытые падежи (творительный, предложный) заполняются автоматически

**PersonsDialog** — управление сотрудниками и руководителями:
- Вкладки: Сотрудники, ОП, УМВД, ЦВСИГ
- CRUD операции: добавление, редактирование, удаление
- Таблицы с фильтрацией

**FAQDialog** — справка:
- Список часто задаваемых вопросов
- Горячие клавиши
- Контактная информация разработчика

---

### 7. document_gen.py — Генерация документов Word

**Основной процесс**:
```python
render_docx(tpl_path: Path, ctx: dict, out_path: Path)
```

**Шаги**:
1. Создание Jinja2 Environment с кастомными фильтрами
2. Загрузка шаблона docx через DocxTemplate
3. Рендеринг шаблона с контекстом
4. Генерация QR-кода для квитанций
5. Сохранение результата

**Фильтры Jinja2**:

| Фильтр | Назначение | Пример |
|--------|-----------|--------|
| `capfirst` | Первая буква заглавная | `{{ text\|capfirst }}` |
| `lowfirst` | Первая буква строчная | `{{ text\|lowfirst }}` |
| `gender` | **🆕 Гендерная адаптация** | `{{ "его\|её"\|gender(offender_gender) }}` |
| `ru_nom` | Именительный падеж | `{{ text\|ru_nom }}` |
| `ru_gen` | Родительный падеж | `{{ text\|ru_gen }}` |
| `ru_dat` | Дательный падеж | `{{ text\|ru_dat }}` |
| `ru_acc` | Винительный падеж | `{{ text\|ru_acc }}` |
| `ru_ins` | Творительный падеж | `{{ text\|ru_ins }}` |
| `ru_pre` | Предложный падеж | `{{ text\|ru_pre }}` |
| `ru_surn` | Склонение фамилии | `{{ surname\|ru_surn('gent', gender) }}` |
| `ru_name` | Склонение имени | `{{ name\|ru_name('dat') }}` |
| `ru_patr` | Склонение отчества | `{{ patr\|ru_patr('acc') }}` |

**Глобальные функции Jinja2**:
```python
{{ fio_nom(surname, name, patr, gender) }}
{{ fio_gen(surname, name, patr, gender) }}
{{ fio_dat(surname, name, patr, gender) }}
{{ fio_acc(surname, name, patr, gender) }}
{{ fio_ins(surname, name, patr, gender) }}
{{ fio_pre(surname, name, patr, gender) }}
```

**Морфология**:
- Приоритет на тип слова: `Surn` (фамилия), `Name` (имя), `Patr` (отчество)
- Сохранение регистра: `ИВАНОВ` → `ИВАНОВА`, `Иванов` → `Иванова`
- Эвристика неизменяемости: иностранные фамилии на гласную (Гарсия, Дюма)

**QR-код для квитанций**:
- Формат: ГОСТ Р 56042-2014 (Платёжные поручения)
- Размер: 40 мм × 40 мм
- Содержит: УИН, ФИО, адрес, сумму штрафа, реквизиты получателя

**Обработка пустых плейсхолдеров**:
- `SoftUndef` класс — возвращает пустую строку вместо ошибки
- Плейсхолдеры без значений не ломают документ

**🆕 Система гендерной адаптации (добавлено 31.01.2026)**:

Фильтр `gender()` автоматически выбирает правильную форму слова на основе пола нарушителя:

```python
# В шаблоне:
{{ "его|её"|gender(offender_gender) }}         # → "её" если женский пол
{{ "был|была"|gender(offender_gender) }}       # → "была" если женский пол
{{ "задержан|задержана"|gender(offender_gender) }} # → "задержана" если женский пол
```

**Поддерживаемые типы слов** (18 категорий):
- Местоимения: его/её, ему/ей, им/ею
- Глаголы прошедшего времени: был/была, совершил/совершила, нарушил/нарушила, покинул/покинула, уклонился/уклонилась, въехал/въехала, признал/признала, раскаялся/раскаялась, подтвердил/подтвердила, выполнил/выполнила, указал/указала
- Причастия: привлечен/привлечена, задержан/задержана, доставлен/доставлена
- Прилагательные: задержанного/задержанной, задержанный/задержанная, виновным/виновной
- Существительные: уроженца/уроженки, гражданина/гражданки, гражданином/гражданкой

**Обновленные шаблоны**: 13 из 23 шаблонов (постановления, протоколы, ходатайства)

**Реализация**: См. [GENDER_UPDATE_REPORT.md](GENDER_UPDATE_REPORT.md)

---

## База данных

### Схема данных

```sql
-- Карточки правонарушителей
CREATE TABLE cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_key TEXT,                    -- '18.8-3.1' / '18.8-5' / '18.10-2'
    decision_type TEXT,                  -- 'self_leave' / 'deportation'
    protocol_number TEXT UNIQUE,
    protocol_date TEXT,                  -- 'ДД.ММ.ГГГГ'
    protocol_date_iso TEXT,              -- 'YYYY-MM-DD'
    created_at TEXT,
    updated_at TEXT,
    -- + ~180 полей из ALL_FIELDS
    -- + 15 полей склонений ФИО (surname/name/patronymic × 5 падежей)
);

-- Составители протоколов
CREATE TABLE employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    police_department TEXT NOT NULL,
    department TEXT,
    position TEXT NOT NULL,
    rank TEXT NOT NULL,
    surname TEXT NOT NULL,
    initials TEXT NOT NULL,
    created_at TEXT,
    updated_at TEXT,
    UNIQUE(surname, initials, position, rank, police_department)
);

-- Руководители (ОП, УМВД, ЦВСИГ)
CREATE TABLE managers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT NOT NULL,                  -- 'op' / 'umvd' / 'cvsig'
    department TEXT,
    unit TEXT,
    position TEXT NOT NULL,
    rank TEXT NOT NULL,
    surname TEXT NOT NULL,
    initials TEXT NOT NULL,
    address TEXT,
    created_at TEXT,
    updated_at TEXT,
    UNIQUE(role, surname, initials, position, rank, IFNULL(department,''))
);

-- Справочник стран
CREATE TABLE countries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name_common TEXT NOT NULL,           -- 'Россия'
    name_official TEXT,                  -- 'Российская Федерация'
    name_short TEXT,                     -- 'РФ'
    name_display TEXT NOT NULL UNIQUE,   -- 'р. Россия'
    state_form TEXT,                     -- 'Республика', 'Федерация'
    display_prefix TEXT,                 -- 'р.', 'к.'
    work_permit_category TEXT,           -- 'ПАТЕНТ' / 'РАЗРЕШЕНИЕ' / 'БЕЗ_ДОКУМЕНТОВ'
    iso_code TEXT,                       -- 'RUS', 'USA'
    aliases TEXT,                        -- Альтернативные названия
    created_at TEXT,
    updated_at TEXT
);

-- Шаблоны фабул правонарушений
CREATE TABLE fabula_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    article_key TEXT NOT NULL,
    content TEXT NOT NULL,               -- Текст с {{плейсхолдерами}}
    category TEXT,
    created_at TEXT,
    updated_at TEXT,
    UNIQUE(name, article_key)
);

-- Шаблоны объяснений
CREATE TABLE explanation_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    content TEXT NOT NULL,
    article_key TEXT,
    created_at TEXT,
    updated_at TEXT
);

-- Состояние приложения (настройки)
CREATE TABLE app_state (
    key TEXT PRIMARY KEY,
    value TEXT
);
```

### Индексы

```sql
-- cases
CREATE UNIQUE INDEX idx_cases_protocol ON cases(protocol_number);
CREATE INDEX idx_cases_surname ON cases(offender_surname);
CREATE INDEX idx_cases_article ON cases(article_key);

-- employees
CREATE UNIQUE INDEX uniq_employees ON employees(
    surname, initials, position, rank, police_department
);

-- managers
CREATE UNIQUE INDEX uniq_managers ON managers(
    role, surname, initials, position, rank, IFNULL(department,'')
);

-- countries
CREATE UNIQUE INDEX idx_countries_display ON countries(name_display);
CREATE INDEX idx_countries_common ON countries(name_common);

-- fabula_templates
CREATE UNIQUE INDEX idx_fabula_templates_name_article ON fabula_templates(name, article_key);
CREATE INDEX idx_fabula_templates_article ON fabula_templates(article_key);
```

---

## Система шаблонов

### Формат шаблонов

**Word-документы (.docx)** с плейсхолдерами Jinja2:

```
{{protocol_number}}
{{offender_surname}} {{offender_name}} {{offender_patronymic}}
{{violation_date}} в {{violation_time}}
{{offense_address}}
```

### Типы шаблонов

#### 1. Протоколы административного правонарушения
- `ПРОТОКОЛ АП 18.8-3.1.docx`
- `ПРОТОКОЛ АП 18.8-5.docx`
- `ПРОТОКОЛ АП 18.10-2.docx`

#### 2. Постановления
- `ПОСТАНОВЛЕНИЕ 18.8-3.1 САМОВЫЕЗД.docx`
- `ПОСТАНОВЛЕНИЕ 18.8-3.1 ВЫДВОРЕНИЕ.docx`
- `ПОСТАНОВЛЕНИЕ 18.8-5 САМОВЫЕЗД.docx`
- `ПОСТАНОВЛЕНИЕ 18.8-5 ВЫДВОРЕНИЕ.docx`
- `ПОСТАНОВЛЕНИЕ 18.10 САМОВЫЕЗД.docx`
- `ПОСТАНОВЛЕНИЕ 18.10 ВЫДВОРЕНИЕ.docx`

#### 3. Рапорты
- `РАПОРТ О ВЫЯВЛЕНИИ 18.8-3.1.docx`
- `РАПОРТ О ВЫЯВЛЕНИИ 18.8-5.docx`
- `РАПОРТ О ВЫЯВЛЕНИИ 18.10.docx`
- `РАПОРТ ЦВСИГ.docx`

#### 4. Прочие документы (общие для всех статей)
- `ОБЪЯСНЕНИЕ.docx`
- `ХОДАТАЙСТВО.docx`
- `РАСПИСКА.docx`
- `РАСПИСКА НАЧАЛЬНИК.docx`
- `РАСПИСКА РУССКИЙ ЯЗЫК.docx`
- `ИНФОРМАЦИОННАЯ СПРАВКА.docx`
- `КВИТАНЦИЯ.docx`
- `ОБЛОЖКА.docx`
- `ПРОТОКОЛ АЗ.docx` (административное задержание)

### Плейсхолдеры

#### Поля протокола
```
{{protocol_number}}
{{violation_date}} / {{violation_time}}
{{offense_address}}
{{delivery_date}} / {{delivery_time}}
{{detention_date}} / {{detention_time}}
{{protocol_date}} / {{protocol_time}}
{{protocol_acquaintance_date}} / {{protocol_acquaintance_time}}
{{hearing_date}} / {{hearing_time}}
{{penalty_decision_date}} / {{penalty_decision_time}}
{{penalty_amount}}
{{uin}}
```

#### Поля правонарушителя
```
{{offender_gender}}
{{offender_surname}} / {{offender_name}} / {{offender_patronymic}}
{{offender_initials}}
{{offender_birthdate}} / {{offender_birthplace}}
{{offender_id_document}}
{{offender_citizenship}}
{{offender_registration}} / {{offender_residence}}
{{offender_workplace}} / {{offender_jobtitle}}
{{offender_marital_status}} / {{offender_children}}
{{offender_admin_history}} / {{offender_criminal_history}}
```

#### Склонения ФИО (по падежам)
```
{{offender_surname_gen}} / {{offender_name_gen}} / {{offender_patronymic_gen}}
{{offender_surname_dat}} / {{offender_name_dat}} / {{offender_patronymic_dat}}
{{offender_surname_acc}} / {{offender_name_acc}} / {{offender_patronymic_acc}}
{{offender_surname_ins}} / {{offender_name_ins}} / {{offender_patronymic_ins}}
{{offender_surname_pre}} / {{offender_name_pre}} / {{offender_patronymic_pre}}
```

#### Миграционные поля
```
{{arrival_date}} / {{arrival_checkpoint}}
{{migration_registration_status}} / {{migration_registration_address}}
{{migration_purpose}}
{{evasion_date}}
```

#### Поля для 18.10-2 (трудовая деятельность)
```
{{offender_caught_workplace}}     # На кого работал
{{offender_caught_job}}            # Фактически работал (должность)
{{offender_stated_job}}            # Со слов работает
{{patent_type}}                    # Тип патента
{{work_patent_status}}             # оформил / не оформил
```

#### Поля составителя
```
{{employee_position}} / {{employee_rank}}
{{employee_surname}} / {{employee_initials}}
{{employee_department}} / {{police_department}}
```

#### Поля руководителей
```
{{chief_position}} / {{chief_rank}}              # Нач. ОП
{{chief_surname}} / {{chief_initials}}
{{police_chief_position}} / {{police_chief_rank}}  # Нач. УМВД
{{police_chief_surname}} / {{police_chief_initials}}
{{detention_chief_position}} / {{detention_chief_rank}}  # Нач. ЦВСИГ
{{detention_chief_surname}} / {{detention_chief_initials}}
```

#### Платёжные реквизиты
```
{{payment_kpp}} / {{payment_inn}} / {{payment_bik}}
{{payment_account}} / {{payment_corr}}
{{payment_kbk}} / {{payment_oktmo}}
```

#### QR-код (для квитанций)
```
{{QR}}  # InlineImage объект
```

### Примеры использования в шаблонах

```
Протокол № {{protocol_number}} от {{protocol_date}}

Правонарушитель: {{offender_surname}} {{offender_name}} {{offender_patronymic}}
Дата рождения: {{offender_birthdate}}

Родительный падеж: {{offender_surname_gen}} {{offender_name_gen}} {{offender_patronymic_gen}}
Дательный падеж: {{offender_surname_dat}} {{offender_name_dat}} {{offender_patronymic_dat}}

Или с использованием функций:
{{ fio_gen(offender_surname, offender_name, offender_patronymic, offender_gender) }}

Штраф: {{penalty_amount}} рублей
УИН: {{uin}}
```

---

## UI компоненты

### Главное окно (1180×705 px)

```
┌────────────────────────────────────────────────────────────┐
│ [18.8 ч.3.1] [18.8 ч.5] [18.10 ч.2]     [О программе]     │
├────────────────────────────────────────────────────────────┤
│ Составитель: [▼]  Нач. ОП: [▼]  Нач. УМВД: [▼]  Нач. ЦВСИГ: [▼]  [Сотрудники…] │
├────────────────────────────────────────────────────────────┤
│ ┌──────────────────────────────────────────────────────┐  │
│ │ [Протокол и процесс] [Правонарушитель] [Руководители]│  │
│ │                                                        │  │
│ │  № протокола: [______]  [Поиск…]   УИН: [________]   │  │
│ │                                                        │  │
│ │  Решение: ( ) самовыезд  ( ) выдворение              │  │
│ │                                                        │  │
│ │  Дата нарушения: [ДД.ММ.ГГГГ]  [Сейчас]             │  │
│ │  Время нарушения: [ЧЧ:ММ]                           │  │
│ │                                                        │  │
│ │  Адрес правонарушения: [____________________________] […]│
│ │                                                        │  │
│ │  ... (остальные поля)                                │  │
│ │                                                        │  │
│ └──────────────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────────────┤
│ [Новая карточка] [Сохранить]           [Генерируем документы] │
└────────────────────────────────────────────────────────────┘
```

### Вкладка "Протокол и процесс"

- № протокола + кнопка "Поиск…"
- УИН (readonly, автопересчёт)
- Решение: ( ) самовыезд / ( ) выдворение
- Дата/время нарушения + кнопка "Сейчас"
- Адрес правонарушения + кнопка "…" (диалог)
- Дата/время доставления + "Сейчас"
- Дата/время задержания + "Сейчас"
- Дата/время составления протокола + "Сейчас"
- Дата/время ознакомления + "Сейчас"
- Дата/время рассмотрения + "Сейчас"
- Дата/время постановления + "Сейчас"
- Штраф (руб.)

### Вкладка "Правонарушитель"

**Левая колонка**:
- Пол: [▼]
- Фамилия / Имя / Отчество
- Дата рождения (маскированный ввод)
- Место рождения
- Документ удост. личность + кнопка "…" (диалог)
- Гражданство (автодополнение)
- Место регистрации
- Место жительства + кнопка "МР" (копировать из регистрации)
- Место работы (официально)
- Семейное положение: [▼] (зависит от пола)
- Детей на иждивении
- Угол. ответственность: [▼]
- Адм. ответственность: [▼]

**Правая колонка**:
- Дата прибытия в РФ
- КПП въезда
- Мигр. учет - статус: [▼]
- Адрес миграционного учёта + кнопка "МР"
- *(для 18.8-3.1)* Дата уклонения от выезда
- Приложение к протоколу
- Объяснение правонарушителя + кнопка "…" (диалог)
- Иные сведения
- Смягчающие
- Отягчающие
- *(для 18.8-3.1)* Цель въезда (по мигр. карте): [▼]
- *(для 18.10-2)* На кого работал (ООО "Лента")
- *(для 18.10-2)* Фактически работал (официант/курьер)
- *(для 18.8-5)* Дата пред. привлечения (≤1 год)
- *(для 18.10-2)* Фабула правонарушения + кнопка "Конструктор фабулы"

### Специальные виджеты

#### DateEntry (маскированный ввод даты)
```
[ДД.ММ.ГГГГ]
 ↓ ввод цифр
[31.12.2024]
```
- Автопрыжок через точки
- Валидация при вводе (только цифры)
- Автопереход на следующее поле при заполнении

#### TimeEntry (маскированный ввод времени)
```
[ЧЧ:ММ]
 ↓ ввод цифр
[15:30]
```
- Автопрыжок через двоеточие
- Валидация: часы ≤23, минуты ≤59
- Автопереход на следующее поле

#### InlineActionEntry (Entry с кнопкой)
```
┌─────────────────────────────┬───┐
│ паспорт иностранного гражд. │ … │
└─────────────────────────────┴───┘
```
- Кнопка внутри поля справа
- Используется для:
  - Документ удост. личность (кнопка "…")
  - Место жительства (кнопка "МР" — копировать)
  - Адрес миграционного учёта (кнопка "МР")
  - Объяснение (кнопка "…")

#### AutocompleteEntry (автодополнение)
```
┌─────────────────────────────┐
│ Узбе▌                       │  ← ввод текста
├─────────────────────────────┤
│ р. Узбекистан               │  ← выпадающий список
│ к. Узбекистан               │
└─────────────────────────────┘
```
- Асинхронный поиск с debounce 300 мс
- Навигация: стрелки ↑↓, Enter — выбор, Esc — закрыть
- Подсветка совпадений
- Используется для: Гражданство

---

## Генерация документов

### Процесс генерации пакета

```python
def build_package(self):
    # 1. Валидация данных
    ok, msg = can_print_package(article_key, fields)
    if not ok:
        messagebox.showerror("Ошибка", msg)
        return

    # 2. Проверка изменений ФИО → диалог склонений
    if fio_changed or ALWAYS_CONFIRM_INFLECTIONS:
        InflectConfirmDialog(...)
        # Пользователь проверяет/правит склонения

    # 3. Сохранение карточки в БД
    self.save_case()

    # 4. Подготовка контекста
    ctx = {
        **fields,                           # Все поля из карточки
        **PAYMENT,                          # Платёжные реквизиты
        **inflections,                      # Склонения ФИО
        "penalty_article_number": "18.8",
        "penalty_article_part": "3.1",
        "sign_position": ...,               # Подписант (ОП или УМВД)
        ...
    }

    # 5. Определение списка файлов для генерации
    files_to_generate = [
        # Специфичные для статьи
        ARTICLE_CFG[article_key]["files"][0 or 1],  # ПОСТАНОВЛЕНИЕ (самовыезд/выдворение)
        f"ПРОТОКОЛ АП {article_key}.docx",
        f"РАПОРТ О ВЫЯВЛЕНИИ {article_key}.docx",
        # Общие
        "ОБЪЯСНЕНИЕ.docx",
        "ХОДАТАЙСТВО.docx",
        "РАСПИСКА.docx",
        "РАПОРТ ЦВСИГ.docx",
        "РАСПИСКА НАЧАЛЬНИК.docx",
        "РАСПИСКА РУССКИЙ ЯЗЫК.docx",
        "ИНФОРМАЦИОННАЯ СПРАВКА.docx",
        "КВИТАНЦИЯ.docx",
        "ОБЛОЖКА.docx",
    ]

    # 6. Генерация каждого документа
    for filename in files_to_generate:
        tpl_path = BASE_DIR / filename
        out_path = OUT_ROOT / case_folder / filename
        render_docx(tpl_path, ctx, out_path)

    # 7. Открытие папки с результатами
    os.startfile(case_folder)
```

### Структура выходной папки

```
output/
└── 123456_ИВАНОВ_31.12.2024/
    ├── ПОСТАНОВЛЕНИЕ 18.8-3.1 САМОВЫЕЗД.docx
    ├── ПРОТОКОЛ АП 18.8-3.1.docx
    ├── РАПОРТ О ВЫЯВЛЕНИИ 18.8-3.1.docx
    ├── ОБЪЯСНЕНИЕ.docx
    ├── ХОДАТАЙСТВО.docx
    ├── РАСПИСКА.docx
    ├── РАПОРТ ЦВСИГ.docx
    ├── РАСПИСКА НАЧАЛЬНИК.docx
    ├── РАСПИСКА РУССКИЙ ЯЗЫК.docx
    ├── ИНФОРМАЦИОННАЯ СПРАВКА.docx
    ├── КВИТАНЦИЯ.docx
    └── ОБЛОЖКА.docx
```

**Имя папки**: `{protocol_number}_{offender_surname}_{protocol_date}`

Пример: `123456_ИВАНОВ_31.12.2024`

---

## Потоки данных

### 1. Создание новой карточки

```
Пользователь → Кнопка "Новая карточка" → new_case()
  ↓
Очистка всех полей (self.field_vars)
  ↓
Восстановление дефолтных значений:
  - offender_birthdate: "__.__.____"
  - mitigating_circumstances: "признал вину"
  - aggravating_circumstances: "не установлено"
  ↓
Восстановление выбранных сотрудников (из app_state)
  ↓
Фокус на поле № протокола
```

### 2. Сохранение карточки

```
Пользователь → Кнопка "Сохранить" (Ctrl+S) → save_case()
  ↓
Проверка обязательных полей (protocol_number, offender_surname)
  ↓
Подготовка данных:
  - Преобразование дат в ISO формат (YYYY-MM-DD)
  - Применение dbify() для пустых строк → NULL
  ↓
INSERT или UPDATE в таблицу cases
  ↓
Сохранение case_id в self.case_id
  ↓
Обновление app_state (последние выборы сотрудников)
```

### 3. Загрузка карточки

```
Пользователь → Поиск (Ctrl+F) → SearchDialog
  ↓
Выбор карточки → load_case(case_id)
  ↓
SELECT * FROM cases WHERE id=?
  ↓
Заполнение всех полей (self.field_vars)
  ↓
Восстановление специфичных данных:
  - Сотрудники (employee_id → выбор в Combobox)
  - Руководители (manager_op_id, manager_umvd_id, manager_cvsig_id)
  - Решение (decision_type)
  - Статья (article_key → переключение вкладки)
  ↓
Запоминание исходного ФИО для отслеживания изменений
```

### 4. Автозаполнение и связи

#### Инициалы
```
Поле "Имя" или "Отчество" изменено
  ↓
self.field_vars["offender_name"].trace_add("write", ...)
  ↓
_autofill_initials()
  ↓
compute_initials(name, patronymic) → "И.П."
  ↓
self.field_vars["offender_initials"].set("И.П.")
```

#### УИН
```
Поле "№ протокола" изменено
  ↓
self.field_vars["protocol_number"].trace_add("write", ...)
  ↓
_update_uin()
  ↓
calc_uin_from_protocol("123456") → "18880378250050123456" + контрольная
  ↓
self.field_vars["uin"].set(...)
  ↓
Обновление readonly Entry виджета
```

#### Семейное положение
```
Поле "Пол" изменено
  ↓
self.field_vars["offender_gender"].trace_add("write", ...)
  ↓
_update_marital_options()
  ↓
MARITAL_BY_GENDER[gender] → список вариантов
  ↓
Обновление Combobox["offender_marital_status"]["values"]
```

#### Гражданство (18.10-2)
```
Пользователь вводит "Узбе" в AutocompleteEntry
  ↓
Debounce 300 мс
  ↓
search_countries("узбе")
  ↓
Поиск по columns: name_common, name_display, name_short, aliases
  ↓
Сортировка по приоритету (exact match → starts with → contains)
  ↓
Выпадающий список: ["р. Узбекистан", "к. Узбекистан"]
  ↓
Выбор "р. Узбекистан" → on_select callback
  ↓
Сохранение данных страны:
  - _selected_country_data = (id, name_display, work_permit_category, iso_code, name_short)
  ↓
Автозаполнение поля "Тип патента" (если 18.10-2):
  - work_permit_category == "ПАТЕНТ" → "патент на работу"
  - work_permit_category == "РАЗРЕШЕНИЕ" → "разрешение на работу"
```

### 5. Генерация документов

```
Пользователь → Кнопка "Генерируем документы" (Ctrl+P)
  ↓
Валидация: can_print_package(article_key, fields)
  ↓
Проверка изменений ФИО:
  - Если изменилось → InflectConfirmDialog
  - Пользователь проверяет/правит склонения
  ↓
Сохранение карточки (save_case)
  ↓
Подготовка контекста:
  ctx = {**fields, **PAYMENT, **inflections, ...}
  ↓
Для каждого шаблона:
  tpl_path = BASE_DIR / filename
  out_path = OUT_ROOT / case_folder / filename
  render_docx(tpl_path, ctx, out_path)
    ↓
    DocxTemplate(tpl_path)
    ↓
    Jinja2 рендеринг: {{ плейсхолдеры }} → значения
    ↓
    Генерация QR-кода (для КВИТАНЦИЯ.docx)
    ↓
    Сохранение: tpl.save(out_path)
  ↓
os.startfile(case_folder)  # Открыть папку
```

---

## Ключевые особенности

### 1. Модульная архитектура
- Чёткое разделение на слои: UI, логика, БД, генерация документов
- Каждый модуль имеет своё назначение и минимум зависимостей
- Лёгкая расширяемость (добавление новых статей, полей, шаблонов)

### 2. Морфологическая обработка русского языка
- Автоматическое склонение ФИО по 6 падежам
- Сохранение регистра (ИВАНОВ → ИВАНОВА)
- Эвристика неизменяемых фамилий (иностранные)
- Фильтры Jinja2 для склонения произвольных фраз

### 3. Интеллектуальный UI
- Маскированный ввод дат и времени с автопрыжками
- Автодополнение для стран
- Кнопки действий внутри полей (InlineActionEntry)
- Горячие клавиши для основных операций
- Навигация по Enter между полями
- Интеллектуальное удаление (Ctrl+Backspace)

### 4. Автоматизация вычислений
- Автопересчёт УИН при изменении номера протокола
- Автозаполнение инициалов из имени и отчества
- Динамическое семейное положение по полу
- Автоопределение типа патента по гражданству

### 5. Валидация данных
- Проверка обязательных полей перед генерацией
- Специфичные проверки для каждой статьи:
  - 18.8-5: дата предыдущего привлечения ≤365 дней
  - 18.8-3.1: цель въезда, миграционный учёт, дата уклонения
- Предупреждения при потенциальных ошибках

### 6. Система шаблонов
- Jinja2 для гибкой подстановки данных
- Морфологические фильтры прямо в шаблонах
- Мягкое поведение при пустых плейсхолдерах (SoftUndef)
- QR-коды для квитанций (ГОСТ Р 56042-2014)
- **🆕 Гендерная адаптация** (добавлено 31.01.2026):
  - Автоматический выбор формы слова по полу нарушителя
  - Фильтр `gender()` поддерживает 18 категорий слов
  - 13 шаблонов обновлены для поддержки женского пола
  - Исправлена функция извлечения плейсхолдеров (98% точность vs 13%)

### 7. База данных
- SQLite — простота развёртывания, портативность
- Автоматическая миграция схемы (ensure_column)
- Индексы для быстрого поиска
- Сохранение состояния приложения (app_state)

### 8. Поддержка сборки в EXE
- PyInstaller для создания standalone-версии
- Корректная обработка путей (_MEIPASS)
- Иконка приложения (favicon.ico)
- Batch-скрипт для автоматической сборки

### 9. Вспомогательные инструменты
- Скрипты загрузки данных (страны, шаблоны фабул)
- Автоматический бэкап (ZIP-архив)
- Git автосохранение
- Набор тестов (8 файлов)

### 10. Документация
- 7 markdown-файлов с описанием проекта
- Отчёты по реализации и рефакторингу
- Контекст для работы с проектом
- Инструкция по сборке

---

## Технологический стек

### Основные библиотеки

```python
python-docx>=0.8.11          # Работа с Word документами
docxtpl>=0.16.7              # Шаблоны документов (Jinja2)
pymorphy3>=1.2.0             # Морфологический анализатор
pymorphy3-dicts-ru>=2.4.0    # Словари русского языка
qrcode[pil]>=7.4.2           # Генерация QR-кодов
Pillow>=10.0.0               # Работа с изображениями
Jinja2>=3.1.2                # Шаблонизатор
pyinstaller>=6.0.0           # Сборка в EXE
```

### Встроенные модули Python
- `tkinter` / `ttk` — графический интерфейс
- `sqlite3` — база данных
- `datetime` — работа с датами и временем
- `re` — регулярные выражения
- `pathlib` — работа с путями
- `zipfile` — архивация (бэкап, анализ docx)
- `io.BytesIO` — работа с бинарными потоками

---

## Расширение и модификация

### Добавление новой статьи КоАП

1. **config.py**: добавить в `ARTICLE_CFG`
```python
"18.X-Y": {
    "title": "18.X ч.Y — описание",
    "article_number": "18.X",
    "article_part": "Y",
    "files": ["ПОСТАНОВЛЕНИЕ 18.X-Y САМОВЫЕЗД.docx", "..."],
    "visible_extra": {"new_field1", "new_field2"}
}
```

2. **templates/**: создать Word-шаблоны:
   - `ПОСТАНОВЛЕНИЕ 18.X-Y САМОВЫЕЗД.docx`
   - `ПОСТАНОВЛЕНИЕ 18.X-Y ВЫДВОРЕНИЕ.docx`
   - `ПРОТОКОЛ АП 18.X-Y.docx`
   - `РАПОРТ О ВЫЯВЛЕНИИ 18.X-Y.docx`

3. **config.py**: добавить новые поля в `FIELDS_OFFENDER` или `ALL_FIELDS`

4. **utils.py**: добавить специфичную валидацию в `can_print_package()`

5. **main_refactored.py**: добавить UI для новых полей в `rebuild_tabs()`

### Добавление нового плейсхолдера

1. **config.py**: добавить имя поля в соответствующую группу (`FIELDS_PROTOCOL` / `FIELDS_OFFENDER`)

2. **database.py**: `init_db()` автоматически создаст колонку (через `ensure_column`)

3. **main_refactored.py**: добавить UI-элемент для поля

4. **templates/**: использовать `{{new_field}}` в шаблонах

### Добавление нового шаблона документа

1. Создать файл `templates/NEW_DOC.docx`

2. **config.py**: добавить в `ARTICLE_CFG[article_key]["files"]` или `COMMON_FILES`

3. **main_refactored.py**: `build_package()` автоматически подхватит файл

### Добавление нового фильтра Jinja2

1. **document_gen.py**: добавить функцию фильтра
```python
def my_filter(text, param):
    # обработка
    return result
```

2. Зарегистрировать в `render_docx()`:
```python
env.filters["my_filter"] = my_filter
```

3. Использовать в шаблонах:
```
{{ text|my_filter(param) }}
```

---

## Потенциальные улучшения

### Краткосрочные
- [ ] Экспорт в PDF из Word
- [ ] История изменений карточек (audit log)
- [ ] Импорт/экспорт карточек (CSV, JSON)
- [ ] Расширенный поиск (по дате, статье, гражданству)
- [ ] Печать напрямую из приложения

### Среднесрочные
- [ ] Многопользовательский режим (сетевая БД)
- [ ] Синхронизация с облаком
- [ ] Шаблоны писем и уведомлений
- [ ] Отчёты и статистика (по статьям, сотрудникам, периодам)
- [ ] Интеграция с электронной подписью

### Долгосрочные
- [ ] Веб-интерфейс (Flask/Django)
- [ ] Мобильное приложение
- [ ] Интеграция с государственными системами (СМЭВ)
- [ ] Машинное обучение для автозаполнения
- [ ] Распознавание документов (OCR)

---

## Контактная информация

**Разработчик**: Репин Дмитрий Романович
**Telegram**: @iamholm
**Email**: cloudrepin@gmail.com

**Версия**: 1.2
**Дата актуализации документации**: 30.01.2026
**Срок действия программы**: до 01.06.2026

---

## Лицензия и использование

Программа разработана для автоматизации работы МВД России.
Все права защищены.

---

**Конец документа**
