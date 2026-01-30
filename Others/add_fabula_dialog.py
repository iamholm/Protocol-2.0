# -*- coding: utf-8 -*-
"""
Скрипт для добавления метода open_fabula_dialog() в main_refactored.py
"""

fabula_dialog_code = '''
    def open_fabula_dialog(self):
        """Открывает диалог для работы с шаблонами фабул"""
        import datetime
        import re

        win = tk.Toplevel(self)
        current_article = self.article_key.get()
        article_title = ARTICLE_CFG.get(current_article, {}).get("title", current_article)
        win.title(f"Фабула правонарушения — {article_title}")
        win.geometry("950x700")
        win.transient(self)
        win.grab_set()

        # Центрируем окно
        win.update_idletasks()
        x = (win.winfo_screenwidth() // 2) - (win.winfo_width() // 2)
        y = (win.winfo_screenheight() // 2) - (win.winfo_height() // 2)
        win.geometry(f"+{x}+{y}")

        # ===== ВЕРХНЯЯ ПАНЕЛЬ: фильтр по статье =====
        top_frame = ttk.Frame(win)
        top_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(top_frame, text="Фильтр по статье:").pack(side="left", padx=(0, 5))

        article_filter_var = tk.StringVar(value=current_article)
        article_values = ["Все статьи"] + list(ARTICLE_CFG.keys())
        article_filter_cb = ttk.Combobox(top_frame, textvariable=article_filter_var,
                                         values=article_values, state="readonly", width=30)
        article_filter_cb.pack(side="left", padx=(0, 10))

        # ===== ОСНОВНАЯ ПАНЕЛЬ: split view =====
        main_paned = ttk.PanedWindow(win, orient="horizontal")
        main_paned.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # --- ЛЕВАЯ ПАНЕЛЬ: список шаблонов ---
        left_frame = ttk.Frame(main_paned, width=300)
        main_paned.add(left_frame, weight=1)

        ttk.Label(left_frame, text="Шаблоны:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=(0, 5))

        templates_listbox = tk.Listbox(left_frame, height=20, activestyle="dotbox")
        templates_listbox.pack(fill="both", expand=True, side="left")

        templates_scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=templates_listbox.yview)
        templates_scrollbar.pack(side="right", fill="y")
        templates_listbox.configure(yscrollcommand=templates_scrollbar.set)

        # Кнопки управления
        left_btn_frame = ttk.Frame(left_frame)
        left_btn_frame.pack(fill="x", pady=(5, 0))

        # --- ПРАВАЯ ПАНЕЛЬ: редактор ---
        right_frame = ttk.Frame(main_paned)
        main_paned.add(right_frame, weight=3)

        # Превью (верхнее поле - только для чтения)
        ttk.Label(right_frame, text="Превью (с подставленными значениями):", font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=(0, 5))

        preview_frame = ttk.Frame(right_frame)
        preview_frame.pack(fill="x")

        preview_text = tk.Text(preview_frame, wrap="word", height=4, font=("Arial", 10), state="disabled", bg="#f0f0f0")
        preview_text.pack(side="left", fill="x", expand=True)

        preview_scrollbar = ttk.Scrollbar(preview_frame, orient="vertical", command=preview_text.yview)
        preview_scrollbar.pack(side="right", fill="y")
        preview_text.configure(yscrollcommand=preview_scrollbar.set)

        ttk.Separator(right_frame, orient="horizontal").pack(fill="x", pady=10)

        # Текстовое поле редактора
        ttk.Label(right_frame, text="Текст шаблона (редактируемый):", font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=(0, 5))

        text_frame = ttk.Frame(right_frame)
        text_frame.pack(fill="both", expand=True)

        text_widget = tk.Text(text_frame, wrap="word", height=10, font=("Arial", 10))
        text_widget.pack(side="left", fill="both", expand=True)
        self._enable_text_operations(text_widget)

        text_scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=text_widget.yview)
        text_scrollbar.pack(side="right", fill="y")
        text_widget.configure(yscrollcommand=text_scrollbar.set)

        # Панель вставки плейсхолдеров
        placeholder_frame = ttk.LabelFrame(right_frame, text="Вставить плейсхолдер", padding=5)
        placeholder_frame.pack(fill="x", pady=(5, 0))

        # Список плейсхолдеров
        placeholders = [
            "offender_caught_workplace",
            "offender_caught_job",
            "offender_citizenship",
            "offender_surname",
            "offender_name",
            "offender_patronymic",
            "arrival_date",
            "violation_date",
            "violation_address",
        ]

        def insert_placeholder(ph):
            text_widget.insert(tk.INSERT, f"{{{{{ph}}}}}")
            text_widget.focus()

        # Создаём кнопки для вставки плейсхолдеров (по 3 в ряд)
        for i, ph in enumerate(placeholders):
            btn = ttk.Button(placeholder_frame, text=ph,
                           command=lambda p=ph: insert_placeholder(p), width=25)
            btn.grid(row=i // 3, column=i % 3, padx=2, pady=2, sticky="we")

        # ===== ФУНКЦИИ =====
        templates_data = []

        def substitute_placeholders(template_text):
            """Подставляет значения из текущего дела в шаблон"""
            result = template_text
            # Заменяем все {{field_name}} на значения из self.field_vars
            pattern = r'\\{\\{(\\w+)\\}\\}'

            def replacer(match):
                field_name = match.group(1)
                if field_name in self.field_vars:
                    value = self.field_vars[field_name].get()
                    return value if value else f"[{field_name}]"
                return match.group(0)

            result = re.sub(pattern, replacer, result)
            return result

        def update_preview():
            """Обновляет превью с подставленными значениями"""
            template_text = text_widget.get("1.0", "end-1c")
            preview_result = substitute_placeholders(template_text)

            preview_text.configure(state="normal")
            preview_text.delete("1.0", "end")
            preview_text.insert("1.0", preview_result)
            preview_text.configure(state="disabled")

        def load_templates(filter_article=None):
            nonlocal templates_data
            with conn() as c:
                if filter_article and filter_article != "Все статьи":
                    rows = c.execute(
                        "SELECT id, name, article_key, content FROM fabula_templates WHERE article_key=? ORDER BY name",
                        (filter_article,)
                    ).fetchall()
                else:
                    rows = c.execute(
                        "SELECT id, name, article_key, content FROM fabula_templates ORDER BY article_key, name"
                    ).fetchall()

            templates_data = rows
            templates_listbox.delete(0, tk.END)
            for row in rows:
                display = f"{row[1]} [{row[2]}]"
                templates_listbox.insert(tk.END, display)

        def on_template_select(event):
            selection = templates_listbox.curselection()
            if not selection:
                return
            idx = selection[0]
            if idx >= len(templates_data):
                return

            template_id, name, article_key, content = templates_data[idx]

            text_widget.delete("1.0", "end")
            text_widget.insert("1.0", content)
            update_preview()

        def on_apply():
            """Применить фабулу в главное окно"""
            final_content = text_widget.get("1.0", "end-1c").strip()
            # Подставляем значения
            final_content = substitute_placeholders(final_content)
            self.field_vars["fabula_text"].set(final_content)
            win.destroy()

        def on_save_template():
            """Сохранить текущий шаблон в БД"""
            selection = templates_listbox.curselection()
            if not selection:
                messagebox.showwarning("Предупреждение", "Выберите шаблон для сохранения")
                return

            idx = selection[0]
            template_id = templates_data[idx][0]
            new_content = text_widget.get("1.0", "end-1c").strip()

            with conn() as c:
                c.execute(
                    "UPDATE fabula_templates SET content=?, updated_at=? WHERE id=?",
                    (new_content, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), template_id)
                )

            messagebox.showinfo("Успех", "Шаблон сохранён в БД")
            load_templates(article_filter_var.get())

        def on_create_template():
            """Создать новый шаблон"""
            name = tk.simpledialog.askstring("Новый шаблон", "Введите название шаблона:")
            if not name:
                return

            content = text_widget.get("1.0", "end-1c").strip()
            if not content:
                messagebox.showwarning("Предупреждение", "Введите текст шаблона")
                return

            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with conn() as c:
                c.execute(
                    "INSERT INTO fabula_templates(name, article_key, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (name, current_article, content, now, now)
                )

            messagebox.showinfo("Успех", f"Шаблон \\"{name}\\" создан")
            load_templates(article_filter_var.get())

        def on_delete_template():
            """Удалить выбранный шаблон"""
            selection = templates_listbox.curselection()
            if not selection:
                return

            idx = selection[0]
            template_id, name, _, _ = templates_data[idx]

            if messagebox.askyesno("Подтверждение", f"Удалить шаблон \\"{name}\\"?"):
                with conn() as c:
                    c.execute("DELETE FROM fabula_templates WHERE id=?", (template_id,))
                messagebox.showinfo("Успех", "Шаблон удалён")
                load_templates(article_filter_var.get())

        # ===== ПРИВЯЗКИ СОБЫТИЙ =====
        templates_listbox.bind("<<ListboxSelect>>", on_template_select)
        article_filter_cb.bind("<<ComboboxSelected>>", lambda e: load_templates(article_filter_var.get()))
        text_widget.bind("<KeyRelease>", lambda e: update_preview())

        # Кнопки слева
        ttk.Button(left_btn_frame, text="Создать", command=on_create_template).pack(side="left", padx=2)
        ttk.Button(left_btn_frame, text="Удалить", command=on_delete_template).pack(side="left", padx=2)

        # Кнопки внизу
        bottom_frame = ttk.Frame(win)
        bottom_frame.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Button(bottom_frame, text="Сохранить в БД", command=on_save_template).pack(side="right", padx=2)
        ttk.Button(bottom_frame, text="Применить", command=on_apply).pack(side="right", padx=2)
        ttk.Button(bottom_frame, text="Отмена", command=win.destroy).pack(side="right", padx=2)

        # Загружаем шаблоны
        load_templates(current_article)

'''

def add_method_to_file():
    with open('main_refactored.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # Ищем метод open_explanation_templates_dialog и вставляем после него
    import re
    # Ищем конец метода open_explanation_templates_dialog
    pattern = r'(    def open_explanation_templates_dialog\(self\):.*?(?=\n    def [a-z_]+\(self\)))'

    match = re.search(pattern, content, re.DOTALL)
    if match:
        insert_pos = match.end()
        new_content = content[:insert_pos] + '\\n' + fabula_dialog_code + content[insert_pos:]

        with open('main_refactored.py', 'w', encoding='utf-8') as f:
            f.write(new_content)

        print('[OK] Метод open_fabula_dialog() добавлен в main_refactored.py')
    else:
        print('[ERROR] Не найдена точка вставки')

if __name__ == '__main__':
    add_method_to_file()
