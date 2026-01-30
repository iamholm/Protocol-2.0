# -*- coding: utf-8 -*-
"""
Тестовый скрипт для проверки AutocompleteEntry
"""
import tkinter as tk
from tkinter import ttk
from widgets import AutocompleteEntry, enable_return_navigation

def search_countries(query):
    """Простой поиск для теста"""
    countries = [
        (1, "Россия", "A", "RU", "RUS"),
        (2, "Российская Федерация", "A", "RU", "RUS"),
        (3, "Беларусь", "B", "BY", "BLR"),
        (4, "Украина", "C", "UA", "UKR"),
    ]
    query = query.lower()
    return [c for c in countries if query in c[1].lower()]

def on_select(row):
    print(f"Выбрано: {row[1]}")

root = tk.Tk()
root.title("Тест AutocompleteEntry")
root.geometry("400x200")

# Включаем навигацию по Enter (как в основном приложении)
enable_return_navigation(root)

frame = ttk.Frame(root, padding=20)
frame.pack(fill='both', expand=True)

ttk.Label(frame, text="Гражданство:").grid(row=0, column=0, sticky='w', pady=5)

var = tk.StringVar()
entry = AutocompleteEntry(
    frame,
    textvariable=var,
    search_func=search_countries,
    on_select=on_select,
    width=30
)
entry.grid(row=0, column=1, sticky='we', pady=5)

ttk.Label(frame, text="Следующее поле:").grid(row=1, column=0, sticky='w', pady=5)
next_entry = ttk.Entry(frame, width=30)
next_entry.grid(row=1, column=1, sticky='we', pady=5)

ttk.Label(frame, text="\nИнструкция:", font=('Arial', 10, 'bold')).grid(row=2, column=0, columnspan=2, sticky='w', pady=(10, 5))
ttk.Label(frame, text="1. Введите 'рос' в поле Гражданство\n2. Нажмите Enter\n3. Проверьте что выбрано и фокус перешел",
          justify='left').grid(row=3, column=0, columnspan=2, sticky='w')

def show_bindtags():
    print(f"\nBindtags для AutocompleteEntry: {entry.bindtags()}")
    print(f"Bindtags для обычного Entry: {next_entry.bindtags()}")

ttk.Button(frame, text="Показать bindtags", command=show_bindtags).grid(row=4, column=0, columnspan=2, pady=10)

frame.columnconfigure(1, weight=1)

print("Приложение запущено. Попробуйте ввести 'рос' и нажать Enter")
root.mainloop()
