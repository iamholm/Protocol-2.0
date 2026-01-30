# Others - Архив неосновных файлов

**Дата создания:** 31.01.2026

---

## Описание

Эта папка содержит **все неосновные файлы** проекта:
- Неиспользуемые/устаревшие скрипты
- Backup файлы
- Вспомогательные скрипты (папка scripts/)
- Тестовые файлы (папка tests/)

---

## Содержимое

### 📁 scripts/ (7 файлов)

**Вспомогательные скрипты для настройки и обслуживания:**

| Файл | Описание | Использование |
|------|----------|---------------|
| `load_data.py` | Загрузка стран из CSV и шаблонов фабул | Первоначальная настройка БД |
| `populate_fabula_templates.py` | Заполнение таблицы fabula_templates | Добавление шаблонов фабул |
| `backup_script.py` | Создание ZIP-бэкапа проекта | Резервное копирование |
| `extract_placeholders.py` | Извлечение плейсхолдеров из Word | Анализ шаблонов |
| `verify_fields.py` | Проверка полей и плейсхолдеров | Валидация |
| `inspect_templates.py` | Анализ шаблонов 18.10 | Отладка |
| `show_fabula_paragraphs.py` | Просмотр параграфов с фабулой | Отладка |

**Запуск** (из корня проекта):
```bash
python Others/scripts/load_data.py
python Others/scripts/backup_script.py
```

---

### 📁 tests/ (8 файлов)

**Тестовые файлы для проверки функциональности:**

| Файл | Описание |
|------|----------|
| `test_placeholders.py` | Проверка плейсхолдеров в конфиге |
| `test_placeholders_ui.py` | GUI для проверки плейсхолдеров |
| `test_delivery_db.py` | Тест полей доставления в БД |
| `test_full_delivery_integration.py` | Полный тест интеграции delivery |
| `test_fabula.py` | Тест генерации фабул для 18.10 |
| `test_autocomplete.py` | Тест виджета автодополнения |
| `test_search.py` | Тест поиска стран |
| `test_smart_backspace.py` | Тест умного удаления |

**Запуск** (из корня проекта):
```bash
python Others/tests/test_placeholders.py
python Others/tests/test_fabula.py
```

---

### 📄 Неиспользуемые файлы (12 файлов)

**Устаревшие скрипты модификации (выполнены один раз):**

| Файл | Статус | Описание |
|------|--------|----------|
| `fabula_ui_improved.py` | ❌ Устарел | Код UI для диалога фабулы (заменен интеграцией) |
| `add_fabula_dialog.py` | ❌ Выполнен | Добавление метода open_fabula_dialog() |
| `update_fabula_ui.py` | ❌ Выполнен | Обновление UI диалога фабулы |
| `update_fabula_all_fields.py` | ❌ Выполнен | Обновление словаря field_labels |
| `update_templates_fabula.py` | ❌ Выполнен | Замена фабулы на плейсхолдер |
| `cleanup_script.py` | ❌ Выполнен | Очистка main_refactored.py |

**Экспериментальные модули (не интегрированы):**

| Файл | Статус | Описание |
|------|--------|----------|
| `smart_backspace.py` | ⚠️ Не используется | Умное удаление сегментов слов |
| `git_auto_save.py` | ⚠️ Не используется | Автосохранение в Git |

**Backup файлы:**

| Файл | Статус | Описание |
|------|--------|----------|
| `main_refactored.py.backup` | 📦 Архив | Резервная копия главного файла |
| `main_refactored.py.bak` | 📦 Архив | Резервная копия главного файла |
| `widgets.py.temp` | 📦 Архив | Временная копия widgets.py |

---

## Можно ли удалить эту папку?

### ✅ Безопасно удалить:

Неиспользуемые файлы (12 файлов) - эти файлы **НЕ влияют** на работу приложения:
- fabula_ui_improved.py
- add_fabula_dialog.py
- update_fabula_ui.py
- update_fabula_all_fields.py
- update_templates_fabula.py
- cleanup_script.py
- smart_backspace.py
- git_auto_save.py
- *.backup
- *.bak
- *.temp

### ⚠️ Полезно оставить:

**scripts/** и **tests/** - эти папки содержат полезные инструменты:
- Скрипты для обслуживания БД
- Скрипты для создания бэкапов
- Тесты для проверки функциональности

**Рекомендация:**
1. Можно удалить 12 неиспользуемых файлов
2. Оставить папки scripts/ и tests/ для будущего использования
3. Или переместить scripts/ и tests/ обратно в корень, если часто используете

---

## Как запускать скрипты и тесты

### ⚠️ Важно: запускать из корня проекта

Все скрипты и тесты импортируют модули из корня проекта (config.py, database.py и т.д.), поэтому нужно:

```bash
# 1. Перейти в корень проекта
cd "d:\Protocol 2.0 - actual"

# 2. Запустить скрипт/тест с указанием пути
python Others/scripts/load_data.py
python Others/tests/test_fabula.py

# ❌ НЕ ДЕЛАЙТЕ ТАК:
cd Others/scripts
python load_data.py  # Ошибка импорта!
```

### Альтернатива: добавить корень в PYTHONPATH

```bash
# Windows (PowerShell)
$env:PYTHONPATH = "d:\Protocol 2.0 - actual"

# Windows (CMD)
set PYTHONPATH=d:\Protocol 2.0 - actual;%PYTHONPATH%

# Linux/Mac
export PYTHONPATH="/d/Protocol 2.0 - actual:$PYTHONPATH"
```

---

## Рекомендации

### Вариант A: Оставить как есть (рекомендуется)

- Папка не мешает работе
- Скрипты и тесты доступны при необходимости
- Можно вернуться к backup файлам
- Занимает минимум места

### Вариант B: Очистить от мусора

```bash
# Удалить только неиспользуемые файлы
cd "d:\Protocol 2.0 - actual\Others"
rm fabula_ui_improved.py add_fabula_dialog.py update_*.py cleanup_script.py
rm smart_backspace.py git_auto_save.py *.backup *.bak *.temp

# Оставить scripts/ и tests/
```

### Вариант C: Архивировать и удалить всё

```bash
# Создать архив
cd "d:\Protocol 2.0 - actual"
zip -r Others_archive_2026-01-31.zip Others/

# Удалить папку
rm -rf Others/
```

### Вариант D: Переместить scripts/ и tests/ в корень

Если вы часто используете скрипты и тесты, можно вернуть их в корень:

```bash
cd "d:\Protocol 2.0 - actual"
mv Others/scripts .
mv Others/tests .

# Удалить остатки Others/
rm -rf Others/
```

---

## Заключение

Эта папка - **архив всего неосновного кода**:
- ✅ Безопасно удалить неиспользуемые файлы
- ✅ scripts/ и tests/ - полезные инструменты
- ✅ Не влияет на работу основного приложения
- ✅ Можно оставить, архивировать или удалить

**Решайте сами, как удобнее!**

---

**Дата актуализации:** 31.01.2026
