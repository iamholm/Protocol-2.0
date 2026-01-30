# test_placeholders_ui.py
# -*- coding: utf-8 -*-
"""
GUI-утилита для проверки плейсхолдеров в шаблонах DOCX
Показывает соответствие между плейсхолдерами в шаблонах и полями приложения
"""
import re
import zipfile
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from config import ARTICLE_CFG, COMMON_FILES, ALL_FIELDS, BASE_DIR, PAYMENT

# Дополнительные поля, которые генерируются программно
COMPUTED_FIELDS = {
    "uin", "offender_initials", "protocol_date_iso",
    "penalty_decision_place_org", "penalty_decision_place_address",
    "penalty_decision_sign_position", "penalty_decision_sign_rank",
    "penalty_decision_sign_surname", "penalty_decision_sign_initials",
    # Склонения ФИО
    "offender_fio_gen", "offender_fio_dat", "offender_fio_acc", "offender_fio_ins", "offender_fio_pre",
    "offender_surname_gen", "offender_surname_dat", "offender_surname_acc", "offender_surname_ins", "offender_surname_pre",
    "offender_name_gen", "offender_name_dat", "offender_name_acc", "offender_name_ins", "offender_name_pre",
    "offender_patronymic_gen", "offender_patronymic_dat", "offender_patronymic_acc", "offender_patronymic_ins", "offender_patronymic_pre",
    # Алиасы для совместимости
    "violation_address",  # алиас для offense_address
}

# Все доступные поля
AVAILABLE_FIELDS = set(ALL_FIELDS) | COMPUTED_FIELDS | set(PAYMENT.keys())


def extract_placeholders_from_docx(docx_path: Path) -> set:
    """Извлекает все плейсхолдеры из DOCX файла (формат Jinja2)"""
    placeholders = set()

    try:
        with zipfile.ZipFile(docx_path, 'r') as docx:
            xml_content = docx.read('word/document.xml').decode('utf-8')

            # Также проверяем headers и footers
            for name in docx.namelist():
                if 'header' in name or 'footer' in name:
                    try:
                        xml_content += docx.read(name).decode('utf-8')
                    except:
                        pass

            # Убираем все XML теги
            xml_content = re.sub(r'<[^>]+>', '', xml_content)

            # Паттерны Jinja2
            patterns = [
                r'\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)',  # {{ variable
                r'\{%\s*if\s+([a-zA-Z_][a-zA-Z0-9_]*)',  # {% if variable
                r'\{%\s*elif\s+([a-zA-Z_][a-zA-Z0-9_]*)',  # {% elif variable
                r'\{%\s*for\s+\w+\s+in\s+([a-zA-Z_][a-zA-Z0-9_]*)',  # {% for x in variable
            ]

            for pattern in patterns:
                matches = re.findall(pattern, xml_content)
                placeholders.update(matches)

    except Exception as e:
        print(f"Ошибка при чтении {docx_path.name}: {e}")

    return placeholders


class PlaceholderCheckerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Проверка плейсхолдеров в шаблонах")
        self.geometry("1200x700")

        # Собираем все шаблоны
        self.templates = set()
        for key, cfg in ARTICLE_CFG.items():
            for file in cfg["files"]:
                self.templates.add(file)
        for file in COMMON_FILES:
            self.templates.add(file)

        self.build_ui()
        self.scan_templates()

    def build_ui(self):
        # Верхняя панель с информацией
        info_frame = ttk.Frame(self, padding=10)
        info_frame.pack(fill="x")

        self.lbl_info = ttk.Label(info_frame, text="Загрузка...", font=("Arial", 10))
        self.lbl_info.pack(side="left")

        ttk.Button(info_frame, text="Обновить", command=self.scan_templates).pack(side="right", padx=5)

        # Основной контейнер - разделим на две части
        main_paned = ttk.PanedWindow(self, orient="horizontal")
        main_paned.pack(fill="both", expand=True, padx=10, pady=10)

        # Левая панель - список шаблонов
        left_frame = ttk.Frame(main_paned)
        main_paned.add(left_frame, weight=1)

        ttk.Label(left_frame, text="Шаблоны:", font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 5))

        # Список шаблонов
        list_frame = ttk.Frame(left_frame)
        list_frame.pack(fill="both", expand=True)

        self.templates_listbox = tk.Listbox(list_frame, font=("Consolas", 9))
        self.templates_listbox.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.templates_listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.templates_listbox.configure(yscrollcommand=scrollbar.set)

        self.templates_listbox.bind("<<ListboxSelect>>", self.on_template_select)

        # Правая панель - детали плейсхолдеров
        right_frame = ttk.Frame(main_paned)
        main_paned.add(right_frame, weight=2)

        ttk.Label(right_frame, text="Плейсхолдеры в шаблоне:", font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 5))

        # Вкладки для разных категорий
        self.tabs = ttk.Notebook(right_frame)
        self.tabs.pack(fill="both", expand=True)

        # Вкладка "Все плейсхолдеры"
        all_frame = ttk.Frame(self.tabs)
        self.tabs.add(all_frame, text="Все плейсхолдеры")
        self.tree_all = self.create_tree(all_frame)

        # Вкладка "Отсутствующие"
        missing_frame = ttk.Frame(self.tabs)
        self.tabs.add(missing_frame, text="⚠ Отсутствующие")
        self.tree_missing = self.create_tree(missing_frame)

        # Вкладка "Корректные"
        ok_frame = ttk.Frame(self.tabs)
        self.tabs.add(ok_frame, text="✓ Корректные")
        self.tree_ok = self.create_tree(ok_frame)

        # Нижняя панель - статистика
        stats_frame = ttk.Frame(self, padding=10)
        stats_frame.pack(fill="x")

        self.lbl_stats = ttk.Label(stats_frame, text="", font=("Arial", 9))
        self.lbl_stats.pack()

    def create_tree(self, parent):
        """Создает TreeView для отображения плейсхолдеров"""
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)

        tree = ttk.Treeview(tree_frame, columns=("placeholder", "status", "source"), show="tree headings", height=20)
        tree.heading("placeholder", text="Плейсхолдер")
        tree.heading("status", text="Статус")
        tree.heading("source", text="Источник")

        tree.column("#0", width=40)
        tree.column("placeholder", width=300)
        tree.column("status", width=150)
        tree.column("source", width=250)

        tree.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        scrollbar.pack(side="right", fill="y")
        tree.configure(yscrollcommand=scrollbar.set)

        return tree

    def scan_templates(self):
        """Сканирует все шаблоны"""
        self.template_data = {}
        self.all_placeholders = set()
        self.missing_placeholders = set()

        # Очищаем список
        self.templates_listbox.delete(0, tk.END)

        for template_name in sorted(self.templates):
            template_path = BASE_DIR / template_name

            status = "❌"
            placeholders = set()

            if template_path.exists():
                placeholders = extract_placeholders_from_docx(template_path)
                self.all_placeholders.update(placeholders)

                # Проверяем отсутствующие
                missing = [p for p in placeholders if p not in AVAILABLE_FIELDS]
                if missing:
                    status = "⚠"
                    self.missing_placeholders.update(missing)
                else:
                    status = "✓"

            self.template_data[template_name] = {
                "exists": template_path.exists(),
                "placeholders": placeholders,
                "status": status
            }

            # Добавляем в список
            display_name = f"{status} {template_name}"
            self.templates_listbox.insert(tk.END, display_name)

            # Раскрашиваем
            idx = self.templates_listbox.size() - 1
            if status == "❌":
                self.templates_listbox.itemconfig(idx, fg="red")
            elif status == "⚠":
                self.templates_listbox.itemconfig(idx, fg="orange")
            elif status == "✓":
                self.templates_listbox.itemconfig(idx, fg="green")

        # Обновляем информацию
        total = len(self.templates)
        ok_count = sum(1 for d in self.template_data.values() if d["status"] == "✓")
        warn_count = sum(1 for d in self.template_data.values() if d["status"] == "⚠")
        missing_count = sum(1 for d in self.template_data.values() if d["status"] == "❌")

        self.lbl_info.config(
            text=f"Всего шаблонов: {total} | ✓ Корректных: {ok_count} | ⚠ С проблемами: {warn_count} | ❌ Отсутствуют: {missing_count}"
        )

        self.lbl_stats.config(
            text=f"Всего уникальных плейсхолдеров: {len(self.all_placeholders)} | "
                 f"Доступно полей: {len(AVAILABLE_FIELDS)} | "
                 f"Отсутствуют: {len(self.missing_placeholders)}"
        )

    def on_template_select(self, event):
        """Обработчик выбора шаблона"""
        selection = self.templates_listbox.curselection()
        if not selection:
            return

        idx = selection[0]
        display_name = self.templates_listbox.get(idx)
        # Убираем статус-префикс
        template_name = display_name[2:].strip()

        data = self.template_data.get(template_name)
        if not data:
            return

        # Очищаем деревья
        for tree in [self.tree_all, self.tree_missing, self.tree_ok]:
            for item in tree.get_children():
                tree.delete(item)

        if not data["exists"]:
            self.tree_all.insert("", tk.END, text="", values=("Файл не найден", "", ""))
            return

        placeholders = sorted(data["placeholders"])

        # Заполняем деревья
        for ph in placeholders:
            if ph in AVAILABLE_FIELDS:
                status = "✓ OK"
                source = self.get_field_source(ph)
                fg = "green"

                # Добавляем в "Все" и "Корректные"
                self.tree_all.insert("", tk.END, text="✓", values=(ph, status, source), tags=("ok",))
                self.tree_ok.insert("", tk.END, text="✓", values=(ph, status, source), tags=("ok",))
            else:
                status = "⚠ Отсутствует"
                source = "НЕ НАЙДЕНО"
                fg = "red"

                # Добавляем в "Все" и "Отсутствующие"
                self.tree_all.insert("", tk.END, text="⚠", values=(ph, status, source), tags=("missing",))
                self.tree_missing.insert("", tk.END, text="⚠", values=(ph, status, source), tags=("missing",))

        # Настраиваем цвета
        for tree in [self.tree_all, self.tree_missing, self.tree_ok]:
            tree.tag_configure("ok", foreground="green")
            tree.tag_configure("missing", foreground="red")

        # Обновляем название вкладки с количеством
        missing_count = len([p for p in placeholders if p not in AVAILABLE_FIELDS])
        ok_count = len([p for p in placeholders if p in AVAILABLE_FIELDS])

        self.tabs.tab(0, text=f"Все плейсхолдеры ({len(placeholders)})")
        self.tabs.tab(1, text=f"⚠ Отсутствующие ({missing_count})")
        self.tabs.tab(2, text=f"✓ Корректные ({ok_count})")

    def get_field_source(self, field_name):
        """Определяет источник поля"""
        if field_name in ALL_FIELDS:
            return "config.ALL_FIELDS"
        elif field_name in COMPUTED_FIELDS:
            return "Вычисляемое поле (программно)"
        elif field_name in PAYMENT:
            return "config.PAYMENT (реквизиты)"
        else:
            return "Неизвестно"


if __name__ == "__main__":
    app = PlaceholderCheckerApp()
    app.mainloop()
