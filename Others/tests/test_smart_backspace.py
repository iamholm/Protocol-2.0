# -*- coding: utf-8 -*-
"""
Тестовый скрипт для проверки умного удаления
"""
import tkinter as tk
from tkinter import ttk
from smart_backspace import SmartBackspaceSettings, find_word_segment_boundary


def test_boundary_detection():
    """Тестирует определение границ сегментов"""
    settings = SmartBackspaceSettings()
    
    test_cases = [
        # (текст, позиция, ожидаемая_граница, описание)
        ("Привет мир", 10, 7, "Удаление слова с пробелом"),
        ("foo bar", 7, 4, "Удаление слова с пробелом"),
        ("слово,... ещё", 12, 6, "Удаление разделителей и слова"),
        ("very_long_name", 14, 10, "snake_case: удаление name"),
        ("helloWorld", 10, 5, "camelCase: удаление World"),
        ("helloWorld", 10, 0, "camelCase OFF: удаление всего"),
        ("test123", 7, 4, "Переход буква-цифра"),
        ("123test", 7, 3, "Переход цифра-буква"),
        ("", 0, 0, "Пустой текст"),
        ("word", 0, 0, "Курсор в начале"),
    ]
    
    print("Тестирование определения границ сегментов:")
    print("=" * 50)
    
    for text, pos, expected, description in test_cases:
        result = find_word_segment_boundary(text, pos, settings)
        status = "✓" if result == expected else "✗"
        print(f"{status} {description}")
        print(f"  Текст: '{text}' | Позиция: {pos} | Ожидаемо: {expected} | Получено: {result}")
        if result != expected:
            print(f"  ОШИБКА: ожидалось {expected}, получено {result}")
        print()


def create_test_window():
    """Создаёт тестовое окно с различными полями"""
    root = tk.Tk()
    root.title("Тест умного удаления")
    root.geometry("800x600")
    
    # Настройки умного удаления
    settings = SmartBackspaceSettings()
    from smart_backspace import apply_smart_backspace_to_window
    apply_smart_backspace_to_window(root, settings)
    
    # Основной фрейм
    main_frame = ttk.Frame(root, padding=10)
    main_frame.pack(fill="both", expand=True)
    
    # Заголовок
    ttk.Label(main_frame, text="Тест умного удаления Ctrl+Backspace", 
              font=("Arial", 14, "bold")).pack(pady=(0, 20))
    
    # Инструкции
    instructions = """
Инструкции:
• Ctrl+Backspace удаляет сегменты слов умно
• Поддерживает camelCase, snake_case, разделители
• Попробуйте в разных полях ниже
• Примеры для тестирования:
  - helloWorld (camelCase)
  - very_long_name (snake_case)  
  - слово,... ещё (разделители)
  - test123 (буква-цифра)
"""
    
    ttk.Label(main_frame, text=instructions, justify="left").pack(pady=(0, 20))
    
    # Entry поля
    ttk.Label(main_frame, text="Entry поля:").pack(anchor="w")
    
    entry_frame = ttk.Frame(main_frame)
    entry_frame.pack(fill="x", pady=5)
    
    ttk.Label(entry_frame, text="Обычный текст:").pack(side="left", padx=(0, 5))
    entry1 = ttk.Entry(entry_frame, width=30)
    entry1.pack(side="left", padx=(0, 20))
    entry1.insert(0, "Привет мир")
    
    ttk.Label(entry_frame, text="camelCase:").pack(side="left", padx=(0, 5))
    entry2 = ttk.Entry(entry_frame, width=30)
    entry2.pack(side="left")
    entry2.insert(0, "helloWorld")
    
    # Text области
    ttk.Label(main_frame, text="Text области:").pack(anchor="w", pady=(20, 5))
    
    text_frame = ttk.Frame(main_frame)
    text_frame.pack(fill="both", expand=True)
    
    # Левая Text область
    left_text_frame = ttk.Frame(text_frame)
    left_text_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
    
    ttk.Label(left_text_frame, text="snake_case примеры:").pack(anchor="w")
    text1 = tk.Text(left_text_frame, height=8, wrap="word")
    text1.pack(fill="both", expand=True)
    text1.insert("1.0", """very_long_name
some_variable_name
test_function_call
mixed_case_example""")
    
    # Правая Text область
    right_text_frame = ttk.Frame(text_frame)
    right_text_frame.pack(side="left", fill="both", expand=True)
    
    ttk.Label(right_text_frame, text="camelCase примеры:").pack(anchor="w")
    text2 = tk.Text(right_text_frame, height=8, wrap="word")
    text2.pack(fill="both", expand=True)
    text2.insert("1.0", """helloWorld
getUserName
calculateTotal
processData123""")
    
    # Кнопки
    button_frame = ttk.Frame(main_frame)
    button_frame.pack(fill="x", pady=(20, 0))
    
    ttk.Button(button_frame, text="Запустить тесты", 
              command=lambda: test_boundary_detection()).pack(side="left", padx=(0, 10))
    
    ttk.Button(button_frame, text="Очистить все", 
              command=lambda: clear_all_fields()).pack(side="left")
    
    def clear_all_fields():
        entry1.delete(0, tk.END)
        entry2.delete(0, tk.END)
        text1.delete("1.0", tk.END)
        text2.delete("1.0", tk.END)
    
    return root


if __name__ == "__main__":
    # Запускаем тесты
    test_boundary_detection()
    
    # Создаём тестовое окно
    root = create_test_window()
    root.mainloop()
