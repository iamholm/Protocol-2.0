# -*- coding: utf-8 -*-
"""
Умное удаление сегментов слов для Ctrl+Backspace
Поддерживает camelCase, snake_case, разделители и многоязычный текст
"""
import re
import unicodedata
import platform


class SmartBackspaceSettings:
    """Настройки для умного удаления"""
    def __init__(self):
        # Основные настройки
        self.camel_case = True
        self.snake_case = True
        self.underscore_is_separator = True
        self.enable_option_on_macos = True
        
        # Определение символов
        self.word_chars = set()
        self.separator_chars = set()
        self._init_char_categories()
    
    def _init_char_categories(self):
        """Инициализация категорий символов"""
        # Словесные символы: буквы, цифры, опционально подчёркивание
        for i in range(0x110000):  # Все Unicode символы
            char = chr(i)
            category = unicodedata.category(char)
            
            # Буквы и цифры
            if category.startswith(('L', 'N')):
                self.word_chars.add(char)
            # Подчёркивание (если не разделитель)
            elif char == '_' and not self.underscore_is_separator:
                self.word_chars.add(char)
        
        # Разделители: пробелы, табы, пунктуация, категории Z*/P*
        for i in range(0x110000):
            char = chr(i)
            category = unicodedata.category(char)
            
            # Пробелы и табы
            if char in ' \t\n\r':
                self.separator_chars.add(char)
            # Пунктуация и разделители
            elif category.startswith(('Z', 'P')):
                self.separator_chars.add(char)
            # Подчёркивание как разделитель
            elif char == '_' and self.underscore_is_separator:
                self.separator_chars.add(char)


def find_word_segment_boundary(text, cursor_pos, settings):
    """
    Находит левую границу сегмента слова для удаления
    
    Args:
        text: текст
        cursor_pos: позиция курсора
        settings: настройки SmartBackspaceSettings
    
    Returns:
        int: индекс начала удаления
    """
    if cursor_pos <= 0:
        return cursor_pos
    
    # Начинаем с позиции курсора
    pos = cursor_pos
    
    # Шаг 1: Удаляем разделители
    while pos > 0 and text[pos - 1] in settings.separator_chars:
        pos -= 1
    
    # Если перед курсором только разделители - удаляем их
    if pos == cursor_pos:
        return pos
    
    # Шаг 2: Обрабатываем слово с учётом правил
    word_start = pos
    
    # Ищем начало слова
    while word_start > 0 and text[word_start - 1] in settings.word_chars:
        word_start -= 1
    
    # Если нет слова - возвращаем позицию после разделителей
    if word_start == pos:
        return pos
    
    # Шаг 3: Применяем правила camelCase и snake_case
    word_text = text[word_start:pos]
    
    if settings.snake_case:
        # Ищем последнее подчёркивание
        last_underscore = word_text.rfind('_')
        if last_underscore > 0:
            return word_start + last_underscore + 1
    
    if settings.camel_case:
        # Ищем переходы: aA, буква-цифра, цифра-буква
        for i in range(len(word_text) - 1, 0, -1):
            prev_char = word_text[i - 1]
            curr_char = word_text[i]
            
            # Переход строчная -> заглавная
            if (prev_char.islower() and curr_char.isupper()):
                return word_start + i
            
            # Переход буква -> цифра
            if (prev_char.isalpha() and curr_char.isdigit()):
                return word_start + i
            
            # Переход цифра -> буква
            if (prev_char.isdigit() and curr_char.isalpha()):
                return word_start + i
    
    # Если правила не применились - удаляем всё слово
    return word_start


def get_smart_backspace_key():
    """Возвращает правильную комбинацию клавиш для текущей ОС"""
    if platform.system() == "Darwin":  # macOS
        return "<Option-BackSpace>"
    else:  # Windows/Linux
        return "<Control-BackSpace>"


def create_smart_backspace_handler(settings=None):
    """
    Создаёт обработчик умного удаления для Tkinter виджетов
    
    Args:
        settings: настройки SmartBackspaceSettings (опционально)
    
    Returns:
        function: обработчик события
    """
    import tkinter as tk
    
    if settings is None:
        settings = SmartBackspaceSettings()
    
    def handler(event):
        """Обработчик умного удаления"""
        widget = event.widget
        
        try:
            # Проверяем, есть ли выделение
            if hasattr(widget, 'tag_ranges'):
                # Text виджет
                if widget.tag_ranges("sel"):
                    # Удаляем выделение
                    widget.delete("sel.first", "sel.last")
                    return "break"
            elif hasattr(widget, 'selection_present'):
                # Entry виджет
                if widget.selection_present():
                    # Удаляем выделение
                    widget.delete("sel.first", "sel.last")
                    return "break"
            
            # Получаем текст и позицию курсора
            if hasattr(widget, 'get'):
                if hasattr(widget, 'get') and hasattr(widget, 'index'):
                    # Text виджет
                    text = widget.get("1.0", "end-1c")
                    cursor_pos = widget.index(tk.INSERT)
                    
                    # Конвертируем позицию курсора в число
                    if isinstance(cursor_pos, str) and '.' in cursor_pos:
                        # Для Text виджетов: "line.column" -> позиция
                        line, col = map(int, cursor_pos.split('.'))
                        # Подсчитываем позицию в тексте
                        lines = text.split('\n')
                        pos = sum(len(lines[i]) + 1 for i in range(line - 1)) + col - 1
                    else:
                        pos = int(cursor_pos) if cursor_pos.isdigit() else 0
                    
                    # Находим границу сегмента
                    boundary = find_word_segment_boundary(text, pos, settings)
                    
                    if boundary < pos:
                        # Удаляем сегмент
                        start_line = text[:boundary].count('\n') + 1
                        start_col = boundary - text[:boundary].rfind('\n') - 1
                        end_line = text[:pos].count('\n') + 1
                        end_col = pos - text[:pos].rfind('\n') - 1
                        
                        widget.delete(f"{start_line}.{start_col}", f"{end_line}.{end_col}")
                        return "break"
                else:
                    # Entry виджет
                    text = widget.get()
                    cursor_pos = widget.index(tk.INSERT)
                    pos = int(cursor_pos) if cursor_pos.isdigit() else 0
                    
                    # Находим границу сегмента
                    boundary = find_word_segment_boundary(text, pos, settings)
                    
                    if boundary < pos:
                        # Удаляем сегмент
                        widget.delete(boundary, pos)
                        return "break"
        
        except Exception as e:
            # В случае ошибки - стандартное поведение
            print(f"Ошибка в умном удалении: {e}")
            pass
    
    return handler


# Глобальные настройки по умолчанию
DEFAULT_SETTINGS = SmartBackspaceSettings()


def apply_smart_backspace_to_widget(widget, settings=None):
    """
    Применяет умное удаление к виджету
    
    Args:
        widget: Tkinter виджет (Entry или Text)
        settings: настройки (опционально)
    """
    if settings is None:
        settings = DEFAULT_SETTINGS
    
    handler = create_smart_backspace_handler(settings)
    key = get_smart_backspace_key()
    
    # Привязываем обработчик
    widget.bind(key, handler)
    
    # Для macOS также поддерживаем Ctrl+Backspace
    if platform.system() == "Darwin" and settings.enable_option_on_macos:
        widget.bind("<Control-BackSpace>", handler)


def apply_smart_backspace_to_window(window, settings=None):
    """
    Применяет умное удаление ко всем виджетам в окне
    
    Args:
        window: Tkinter окно
        settings: настройки (опционально)
    """
    if settings is None:
        settings = DEFAULT_SETTINGS
    
    handler = create_smart_backspace_handler(settings)
    key = get_smart_backspace_key()
    
    # Привязываем к окну
    window.bind(key, handler)
    
    # Для macOS также поддерживаем Ctrl+Backspace
    if platform.system() == "Darwin" and settings.enable_option_on_macos:
        window.bind("<Control-BackSpace>", handler)
    
    # Привязываем к классам виджетов
    window.bind_class("Entry", key, handler)
    window.bind_class("Text", key, handler)
    
    if platform.system() == "Darwin" and settings.enable_option_on_macos:
        window.bind_class("Entry", "<Control-BackSpace>", handler)
        window.bind_class("Text", "<Control-BackSpace>", handler)
