# main_refactored.py
# -*- coding: utf-8 -*-
"""
Главное окно приложения (рефакторенная версия)
Использует импорты из модулей: config, database, utils, widgets, document_gen, dialogs
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import datetime
import sys

# Импорты из наших модулей
from config import (
    APP_TITLE, ALWAYS_CONFIRM_INFLECTIONS, ARTICLE_CFG, COMMON_FILES,
    ALL_FIELDS, CASES_FULL, PAYMENT, BASE_DIR, OUT_ROOT,
    MARITAL_BY_GENDER, IGNORE_REQUIRED
)
from database import conn, init_db, get_state, set_state, dbify, search_countries, get_country_by_display
from utils import (
    calc_uin_from_protocol, compute_initials, _gender_key, parse_ddmmyyyy_to_iso,
    sanitize_filename, required_fields_for_article, can_print_package, resolve_sign_officer,
)
from widgets import DateEntry, TimeEntry, DateSplit, TimeSplit, InlineActionEntry, AutocompleteEntry, set_now, set_datetime_from, get_datetime_from, enable_return_navigation
from document_gen import render_docx
from dialogs import SearchDialog, DocIDDialog, ExplanationDialog, InflectConfirmDialog, PersonsDialog, FAQDialog, add_clipboard_bindings


class App(tk.Tk):
    def __init__(self):
        super().__init__()

        # Проверка срока действия программы
        self._check_expiration()

        self.title(APP_TITLE)
        self.geometry("1180x705")
        self.minsize(1180, 705)

        # Устанавливаем иконку окна
        try:
            self.iconbitmap("favicon.ico")
        except:
            pass  # Если файл не найден, используем стандартную иконку

        self.case_id = None
        self.article_key = tk.StringVar(value="18.8-3.1")
        self.decision_type = tk.StringVar(value="self_leave")  # 'self_leave' | 'deportation'
        self.field_vars = {name: tk.StringVar() for name in ALL_FIELDS}
        # Устанавливаем дефолтные значения
        self.field_vars.setdefault("offender_birthdate", tk.StringVar(value="__.__.____"))
        self.field_vars.setdefault("mitigating_circumstances", tk.StringVar(value="признал вину"))
        self.field_vars.setdefault("aggravating_circumstances", tk.StringVar(value="не установлено"))
        self._widgets = {}
        self._split_objs = {}  # key -> DateSplit/TimeSplit объект для принудительной синхронизации
        self._date_widgets = {}  # key -> DateEntry объект
        self._time_widgets = {}  # key -> TimeEntry объект
        self._combobox_values = {
            "offender_gender": ["мужской", "женский"],
            "offender_marital_status": [],  # будет наполняться по полу
            "offender_admin_history": ["не привлекался", "привлекался"],
            "offender_criminal_history": ["не привлекался", "привлекался"],
            "migration_registration_status": ["встал", "не встал"],
            "migration_purpose": ["частная", "работа", "туризм", "учёба", "транзит"],
            "work_patent_status": ["оформил", "не оформил"],
        }
        self.sel_employee = tk.StringVar()
        self.sel_op = tk.StringVar()
        self.sel_umvd = tk.StringVar()
        self.sel_cvsig = tk.StringVar()

        # Запоминаем исходное ФИО для отслеживания изменений
        self._last_inflected_fio = {"surname": "", "name": "", "patronymic": ""}

        # Данные о выбранной стране для 18.10 ч.2
        self._selected_country_data = None  # (id, name_display, work_permit_category, iso_code, name_short)

        self.build_layout()
        self.refresh_person_lists()
        self._restore_last_choices()

        # Авто-пересчёт УИНа при изменении номера протокола
        self.field_vars["protocol_number"].trace_add("write", self._update_uin)

        # Обновление семейного положения при смене пола
        self.field_vars["offender_gender"].trace_add("write", lambda *a: self._update_marital_options())
        self._update_marital_options()

        # Горячие клавиши
        self.bind("<F1>", lambda e: self.show_help())
        self.bind("<Control-f>", lambda e: self._focus_protocol_number())
        self.bind("<Control-n>", lambda e: self.new_case())
        self.bind("<Control-s>", lambda e: self.save_case())
        self.bind("<Control-p>", lambda e: self.build_package())
        self.bind("<Control-e>", lambda e: self._open_explanation_hotkey())
        
        # Стандартные операции с буфером обмена
        # Привязки на уровне окна для всех виджетов (с высоким приоритетом)
        self.bind("<Control-c>", self._handle_copy, add="+")
        self.bind("<Control-v>", self._handle_paste, add="+")
        self.bind("<Control-x>", self._handle_cut, add="+")
        self.bind("<Control-a>", self._handle_select_all, add="+")
        
        # Поддержка русской раскладки (по кодам клавиш)
        # Клавиши C, V, X на русской раскладке имеют те же коды
        self.bind("<Control-KeyPress>", self._handle_keypress, add="+")
        
        # Дополнительные привязки для классов виджетов
        self.bind_class("Entry", "<Control-c>", lambda e: e.widget.event_generate("<<Copy>>"))
        self.bind_class("Entry", "<Control-v>", lambda e: e.widget.event_generate("<<Paste>>"))
        self.bind_class("Entry", "<Control-x>", lambda e: e.widget.event_generate("<<Cut>>"))
        self.bind_class("Entry", "<Control-a>", lambda e: e.widget.select_range(0, "end"))
        
        self.bind_class("Text", "<Control-c>", lambda e: e.widget.event_generate("<<Copy>>"))
        self.bind_class("Text", "<Control-v>", lambda e: e.widget.event_generate("<<Paste>>"))
        self.bind_class("Text", "<Control-x>", lambda e: e.widget.event_generate("<<Cut>>"))
        self.bind_class("Text", "<Control-a>", lambda e: e.widget.tag_add("sel", "1.0", "end"))
        
        # Ctrl+Backspace для удаления слова
        self.bind("<Control-BackSpace>", self._handle_ctrl_backspace, add="+")
        
        # Дополнительные привязки для классов виджетов
        self.bind_class("Entry", "<Control-BackSpace>", lambda e: self._handle_ctrl_backspace_entry(e.widget))
        self.bind_class("Text", "<Control-BackSpace>", lambda e: self._handle_ctrl_backspace_text(e.widget))

    def _check_expiration(self):
        """Проверка срока действия программы"""
        from datetime import datetime

        # Дата окончания работы программы
        expiration_date = datetime(2026, 6, 1)
        current_date = datetime.now()

        if current_date > expiration_date:
            # Создаём окно с сообщением
            self.withdraw()  # Скрываем главное окно
            messagebox.showerror(
                "Программа устарела",
                "Срок действия программы истёк.\n\n"
                "Для получения новой версии обратитесь к разработчику:\n\n"
                "Репин Дмитрий Романович\n"
                "Telegram: @iamholm\n"
                "Email: cloudrepin@gmail.com"
            )
            self.destroy()
            sys.exit(0)

    # ----- UI построение -----
    def build_layout(self):
        # Контейнер для вкладок статей и кнопки "О программе"
        top_bar = ttk.Frame(self)
        top_bar.pack(fill="x", padx=8, pady=(8, 0))

        # вкладки статей (слева)
        artbar = ttk.Notebook(top_bar)
        artbar.pack(side="left", fill="x", expand=True)
        self._art_tabs = {}
        for key in ["18.8-3.1", "18.8-5", "18.10-2"]:
            frm = ttk.Frame(artbar, padding=6)
            artbar.add(frm, text=ARTICLE_CFG[key]["title"])
            self._art_tabs[key] = frm

        artbar.select(0)
        artbar.bind("<<NotebookTabChanged>>", lambda e: self._on_article_tab(artbar))

        # Кнопки справа
        ttk.Button(top_bar, text="О программе", command=self.show_about).pack(side="right", padx=(8, 0))

        # Составитель + Руководители — в одну строку, компактно
        people = ttk.Frame(self, padding=(8, 4, 8, 0))
        people.pack(fill="x")

        r, c = 0, 0
        ttk.Label(people, text="Составитель:").grid(row=r, column=c, sticky="w")
        c += 1
        self.cb_emp = ttk.Combobox(
            people, textvariable=self.sel_employee, state="readonly", width=24
        )
        self.cb_emp.grid(row=r, column=c, sticky="w", padx=(4, 10))
        c += 1

        ttk.Label(people, text="Нач. ОП").grid(row=r, column=c, sticky="w")
        c += 1
        self.cb_op = ttk.Combobox(
            people, textvariable=self.sel_op, state="readonly", width=20
        )
        self.cb_op.grid(row=r, column=c, sticky="w", padx=(4, 8))
        c += 1

        ttk.Label(people, text="Нач. УМВД").grid(row=r, column=c, sticky="w")
        c += 1
        self.cb_umvd = ttk.Combobox(
            people, textvariable=self.sel_umvd, state="readonly", width=20
        )
        self.cb_umvd.grid(row=r, column=c, sticky="w", padx=(4, 8))
        c += 1

        ttk.Label(people, text="Нач. ЦВСИГ").grid(row=r, column=c, sticky="w")
        c += 1
        self.cb_cvsig = ttk.Combobox(
            people, textvariable=self.sel_cvsig, state="readonly", width=20
        )
        self.cb_cvsig.grid(row=r, column=c, sticky="w", padx=(4, 8))
        c += 1

        ttk.Button(people, text="Сотрудники…", command=self.open_persons)\
            .grid(row=r, column=c, sticky="e", padx=(10, 0))

        # Делаем растягивающейся последнюю колонку (с кнопкой)
        people.grid_columnconfigure(c, weight=1)

        # бинды
        self.cb_emp.bind("<<ComboboxSelected>>",
                         lambda e: self.apply_employee_to_placeholders())
        self.cb_op.bind("<<ComboboxSelected>>",
                        lambda e: self.apply_manager("op"))
        self.cb_umvd.bind("<<ComboboxSelected>>",
                          lambda e: self.apply_manager("umvd"))
        self.cb_cvsig.bind("<<ComboboxSelected>>",
                           lambda e: self.apply_manager("cvsig"))

        # внутренние вкладки
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=8)
        self._tab_frames = {}
        self.rebuild_tabs()

        # Нижняя панель:
        # слева — "Новая карточка"/"Сохранить",
        # справа — "Генерируем документы"
        bottom = ttk.Frame(self, padding=(8, 6, 8, 8))
        bottom.pack(fill="x")

        left_bar = ttk.Frame(bottom)
        left_bar.pack(side="left")
        right_bar = ttk.Frame(bottom)
        right_bar.pack(side="right")

        # левая группа (нижний левый угол)
        ttk.Button(left_bar, text="Новая карточка",
                   command=self.new_case).pack(side="left", padx=(0, 6))
        ttk.Button(left_bar, text="Сохранить",
                   command=self.save_case).pack(side="left")

        # правая группа (нижний правый угол)
        ttk.Button(right_bar, text="Генерируем документы",
                   command=self.build_package).pack(side="left", padx=(4, 0))

        # Включаем навигацию по Enter для всех полей
        enable_return_navigation(self)

    def _on_article_tab(self, artbar):
        idx = artbar.index(artbar.select())
        key = list(self._art_tabs.keys())[idx]
        if self.article_key.get() != key:
            self.article_key.set(key)
            self.rebuild_tabs()

    def open_persons(self):
        PersonsDialog(self, on_changed=self.refresh_person_lists)

    # ----- вкладки -----
    def rebuild_tabs(self):
        for frm in self._tab_frames.values():
            try:
                self.tabs.forget(frm)
                frm.destroy()
            except:
                pass
        self._tab_frames.clear()
        self._widgets.clear()

        # TAB 1 — Протокол и процесс
        f1 = ttk.Frame(self.tabs)
        self.tabs.add(f1, text="Протокол и процесс")
        self._tab_frames["proto"] = f1
        inner1 = self._scrollable(f1)
        row = 0

        # Верхняя строка: № протокола | [Поиск...] | УИН
        ttk.Label(inner1, text="№ протокола").grid(row=row, column=0, sticky="w", padx=8, pady=6)
        protocol_entry = ttk.Entry(inner1, textvariable=self.field_vars["protocol_number"], width=24)
        protocol_entry.grid(row=row, column=1, sticky="w", padx=(0, 6), pady=6)
        self._enable_entry_operations(protocol_entry)
        self._widgets["protocol_number"] = protocol_entry
        ttk.Button(inner1, text="Поиск…", command=lambda: SearchDialog(self, self.load_case)).grid(row=row, column=2, sticky="w", padx=4)
        ttk.Label(inner1, text="УИН").grid(row=row, column=3, sticky="w", padx=8, pady=6)
        uin_entry = ttk.Entry(inner1, textvariable=self.field_vars["uin"], width=26, state="readonly")
        uin_entry.grid(row=row, column=4, sticky="w", padx=(0, 12), pady=6)
        self._uin_entry = uin_entry  # Сохраним для программного обновления
        self._widgets["uin"] = uin_entry
        row += 1

        ttk.Label(inner1, text="Решение по делу").grid(row=row, column=0, sticky="w", padx=8, pady=6)
        box = ttk.Frame(inner1)
        box.grid(row=row, column=1, columnspan=2, sticky="w")
        ttk.Radiobutton(box, text="самовыезд", value="self_leave", variable=self.decision_type).pack(side="left", padx=2)
        ttk.Radiobutton(box, text="выдворение", value="deportation", variable=self.decision_type).pack(side="left", padx=8)
        row += 1

        # Даты с новыми виджетами DateEntry + TimeEntry + кнопка "Сейчас"
        self._pair_dt_new(inner1, row, "Дата нарушения", "Время нарушения", "violation_date", "violation_time")
        row += 1

        # Адрес правонарушения
        ttk.Label(inner1, text="Адрес правонарушения").grid(row=row, column=0, sticky="w", padx=8, pady=6)
        addr_entry = ttk.Entry(inner1, textvariable=self.field_vars["offense_address"], width=70)
        addr_entry.grid(row=row, column=1, columnspan=3, sticky="we", padx=(0, 6), pady=6)
        self._enable_entry_operations(addr_entry)
        ttk.Button(inner1, text="…", width=3, command=self._addr_offense_dialog).grid(row=row, column=4, sticky="w", padx=4, pady=6)
        self._widgets["offense_address"] = addr_entry
        row += 1

        # Дата/время доставления
        self._pair_dt_new(inner1, row, "Дата доставления", "Время доставления", "delivery_date", "delivery_time")
        row += 1

        # Дата/время задержания
        self._pair_dt_new(inner1, row, "Дата задержания", "Время задержания", "detention_date", "detention_time")
        row += 1

        self._pair_dt_new(inner1, row, "Дата составления протокола", "Время составления", "protocol_date", "protocol_time")
        row += 1
        self._pair_dt_new(inner1, row, "Дата ознакомления", "Время ознакомления", "protocol_acquaintance_date", "protocol_acquaintance_time")
        row += 1
        self._pair_dt_new(inner1, row, "Дата рассмотрения", "Время рассмотрения", "hearing_date", "hearing_time")
        row += 1
        self._pair_dt_new(inner1, row, "Дата постановления", "Время постановления", "penalty_decision_date", "penalty_decision_time")
        row += 1

        ttk.Label(inner1, text="Штраф (руб.)").grid(row=row, column=0, sticky="w", padx=8, pady=6)
        penalty_entry = ttk.Entry(inner1, textvariable=self.field_vars["penalty_amount"], width=18)
        penalty_entry.grid(row=row, column=1, sticky="w", padx=0, pady=6)
        self._enable_entry_operations(penalty_entry)
        self._widgets["penalty_amount"] = penalty_entry
        row += 1

        for i in range(5):
            inner1.grid_columnconfigure(i, weight=1)

        # Порядок фокуса для вкладки "Протокол и процесс"
        self._wire_focus_order_process()

        # TAB 2 — Правонарушитель
        f2 = ttk.Frame(self.tabs)
        self.tabs.add(f2, text="Правонарушитель")
        self._tab_frames["offender"] = f2
        inner2 = self._scrollable(f2)
        extras = ARTICLE_CFG[self.article_key.get()]["visible_extra"]

        def put(label, key, row, col=0, readonly=False, is_text=False):
            ttk.Label(inner2, text=label).grid(row=row, column=col * 2, sticky="w", padx=8, pady=4)
            w = self._make_widget(inner2, key, readonly=readonly, is_text=is_text)
            if isinstance(w, (DateSplit, TimeSplit)):
                w.grid(row=row, column=col * 2 + 1, sticky="w", padx=(0, 12), pady=4)
                self._widgets[key] = ('date', w.children_entries()) if isinstance(w, DateSplit) else ('time', w.children_entries())
                self._split_objs[key] = w   # <-- чтобы тоже синкать
            else:
                w.grid(row=row, column=col * 2 + 1, sticky="we", padx=(0, 12), pady=4)
                self._widgets[key] = w

        # Два счётчика строк: левая и правая колонки
        rL = 0  # левая колонка
        rR = 4  # правая колонка (первые 4 строки пустые)

        # ЛЕВАЯ КОЛОНКА: от "Пол" до "Адм. ответственность" включительно
        put("Пол", "offender_gender", rL, 0)
        rL += 1
        put("Фамилия", "offender_surname", rL, 0)
        rL += 1
        put("Имя", "offender_name", rL, 0)
        rL += 1
        put("Отчество", "offender_patronymic", rL, 0)
        rL += 1
        for k in ["offender_name", "offender_patronymic"]:
            self.field_vars[k].trace_add("write", lambda *a: self._autofill_initials())

        put("Дата рождения", "offender_birthdate", rL, 0)
        rL += 1
        put("Место рождения", "offender_birthplace", rL, 0)
        rL += 1

        # Документ удостоверяющий личность с кнопкой
        ttk.Label(inner2, text="Документ удост. личность").grid(row=rL, column=0, sticky="w", padx=8, pady=4)
        w_id_doc = InlineActionEntry(
            inner2,
            textvariable=self.field_vars["offender_id_document"],
            entry_width=48,
            btn_text="…",
            cmd=self.open_id_document_dialog,
        )
        w_id_doc.grid(row=rL, column=1, sticky="we", padx=(0, 12), pady=4)
        self._widgets["offender_id_document"] = w_id_doc.get_entry_widget()
        rL += 1

        # Гражданство с автодополнением
        ttk.Label(inner2, text="Гражданство").grid(row=rL, column=0, sticky="w", padx=8, pady=4)
        w_citizenship = AutocompleteEntry(
            inner2,
            textvariable=self.field_vars["offender_citizenship"],
            search_func=search_countries,
            on_select=self._on_citizenship_select,
            width=48
        )
        w_citizenship.grid(row=rL, column=1, sticky="we", padx=(0, 12), pady=4)
        self._widgets["offender_citizenship"] = w_citizenship
        self._citizenship_widget = w_citizenship  # Сохраняем ссылку для доступа к выбранным данным
        rL += 1
        put("Место регистрации", "offender_registration", rL, 0)
        rL += 1

        # Место жительства + кнопка внутри поля
        ttk.Label(inner2, text="Место жительства").grid(row=rL, column=0, sticky="w", padx=8, pady=4)
        w_residence = InlineActionEntry(
            inner2,
            textvariable=self.field_vars["offender_residence"],
            entry_width=48,
            btn_text="МР",
            cmd=lambda: self._copy_from_registration_to("offender_residence"),
        )
        w_residence.grid(row=rL, column=1, sticky="we", padx=(0, 12), pady=4)
        self._widgets["offender_residence"] = w_residence.get_entry_widget()
        rL += 1

        put("Место работы (официально)", "offender_workplace", rL, 0)
        rL += 1
        put("Семейное положение", "offender_marital_status", rL, 0)
        rL += 1
        put("Детей на иждивении", "offender_children", rL, 0)
        rL += 1
        put("Угол. ответственность", "offender_criminal_history", rL, 0)
        rL += 1
        put("Адм. ответственность", "offender_admin_history", rL, 0)
        rL += 1

        # ПРАВАЯ КОЛОНКА: с "Дата прибытия в РФ" и всё ниже
        put("Дата прибытия в РФ", "arrival_date", rR, 1)
        rR += 1
        put("КПП въезда", "arrival_checkpoint", rR, 1)
        rR += 1
        put("Мигр. учет - статус", "migration_registration_status", rR, 1)
        rR += 1

        # Адрес миграционного учёта + кнопка внутри поля
        ttk.Label(inner2, text="Адрес миграционного учёта").grid(row=rR, column=2, sticky="w", padx=8, pady=4)
        w_migration = InlineActionEntry(
            inner2,
            textvariable=self.field_vars["migration_registration_address"],
            entry_width=48,
            btn_text="МР",
            cmd=lambda: self._copy_from_registration_to("migration_registration_address"),
        )
        w_migration.grid(row=rR, column=3, sticky="we", padx=(0, 12), pady=4)
        self._widgets["migration_registration_address"] = w_migration.get_entry_widget()
        rR += 1

        if "evasion_date" in extras:
            put("Дата уклонения от выезда", "evasion_date", rR, 1)
            rR += 1

        put("Приложение к протоколу", "attachments", rR, 1)
        rR += 1

        # Объяснение правонарушителя с кнопкой
        ttk.Label(inner2, text="Объяснение правонарушителя").grid(row=rR, column=2, sticky="w", padx=8, pady=4)
        w_explanation = InlineActionEntry(
            inner2,
            textvariable=self.field_vars["offender_explanation"],
            entry_width=48,
            btn_text="…",
            cmd=self.open_explanation_templates_dialog,
        )
        w_explanation.grid(row=rR, column=3, sticky="we", padx=(0, 12), pady=4)
        self._widgets["offender_explanation"] = w_explanation.get_entry_widget()
        rR += 1

        put("Иные сведения", "other_info", rR, 1)
        rR += 1
        put("Смягчающие", "mitigating_circumstances", rR, 1)
        rR += 1
        put("Отягчающие", "aggravating_circumstances", rR, 1)
        rR += 1

        if "migration_purpose" in extras:
            put("Цель въезда (по мигр. карте)", "migration_purpose", rR, 1)
            rR += 1

        # Поля для 18.10-2 (трудовая деятельность)
        if "offender_caught_workplace" in extras:
            # Основные поля 18.10
            put("На кого работал (ООО \"Лента\")", "offender_caught_workplace", rL, 0)
            rL += 1
            put("Фактически работал (официант/курьер)", "offender_caught_job", rL, 0)
            rL += 1


        if "previous_admin_liability_date" in extras:
            put("Дата пред. привлечения (≤1 год)", "previous_admin_liability_date", rR, 1)
            rR += 1

        # Фабула правонарушения с кнопкой (в самом низу правой колонки)
        ttk.Label(inner2, text="Фабула правонарушения").grid(row=rR, column=2, sticky="w", padx=8, pady=4)
        w_fabula = InlineActionEntry(
            inner2,
            textvariable=self.field_vars["fabula_text"],
            entry_width=48,
            btn_text="…",
            cmd=self.open_fabula_dialog,
        )
        w_fabula.grid(row=rR, column=3, sticky="we", padx=(0, 12), pady=4)
        self._widgets["fabula_text"] = w_fabula.get_entry_widget()
        rR += 1

        for i in range(4):
            inner2.grid_columnconfigure(i, weight=1)

        self.field_vars["penalty_article_number"].set(ARTICLE_CFG[self.article_key.get()]["article_number"])
        self.field_vars["penalty_article_part"].set(ARTICLE_CFG[self.article_key.get()]["article_part"])
        if not self.field_vars["mitigating_circumstances"].get():
            self.field_vars["mitigating_circumstances"].set("признал вину")
        if not self.field_vars["aggravating_circumstances"].get():
            self.field_vars["aggravating_circumstances"].set("не установлено")

        self.sync_all_from_vars()

        # Порядок фокуса: сначала левая колонка, потом правая
        self._wire_focus_order()

    def _wire_focus_order(self):
        """Настраивает порядок фокуса: сначала левая колонка, потом правая"""
        focus_keys = [
            # ЛЕВАЯ КОЛОНКА (сверху вниз)
            "offender_gender", "offender_surname", "offender_name", "offender_patronymic",
            "offender_birthdate", "offender_birthplace", "offender_id_document", "offender_citizenship",
            "offender_registration", "offender_residence", "offender_workplace", "offender_marital_status",
            "offender_children", "offender_criminal_history", "offender_admin_history",
            "offender_caught_workplace", "offender_caught_job",
            # ПРАВАЯ КОЛОНКА (сверху вниз)
            "arrival_date", "arrival_checkpoint", "migration_registration_status", "migration_registration_address",
            "evasion_date", "attachments", "offender_explanation", "other_info",
            "mitigating_circumstances", "aggravating_circumstances", "migration_purpose", "fabula_text",
        ]
        order = [self._widgets[k] for k in focus_keys if k in self._widgets]

        def bind_jump(w, nxt):
            def go(_e):
                nxt.focus_set()
                return "break"
            w.bind("<Return>", go)
            w.bind("<Tab>", go)

        for i, w in enumerate(order):
            nxt = order[(i + 1) % len(order)]
            bind_jump(w, nxt)

    def _copy_from_registration_to(self, target_key: str):
        """Копирует текст из поля 'Место регистрации' в указанное поле"""
        src = self.field_vars.get("offender_registration")
        dst = self.field_vars.get(target_key)
        if not (src and dst):
            return
        dst.set(src.get().strip())

    def _wire_focus_order_process(self):
        """Настраивает порядок фокуса для вкладки 'Протокол и процесс'"""
        # Перечислим ключи виджетов в нужном порядке
        keys = [
            "protocol_number",     # № протокола
            "uin",                 # УИН (readonly)
            "violation_date",      # Дата нарушения
            "violation_time",      # Время нарушения
            "offense_address",     # Адрес правонарушения
            "delivery_date",       # Дата доставления
            "delivery_time",       # Время доставления
            "detention_date",      # Дата задержания
            "detention_time",      # Время задержания
            "protocol_date",       # Дата составления протокола
            "protocol_time",       # Время составления протокола
            "protocol_acquaintance_date",  # Дата ознакомления
            "protocol_acquaintance_time",  # Время ознакомления
            "hearing_date",        # Дата рассмотрения
            "hearing_time",        # Время рассмотрения
            "penalty_decision_date",  # Дата постановления
            "penalty_decision_time",  # Время постановления
            "penalty_amount",      # Штраф (руб.)
        ]

        # Соберём реальные виджеты
        order = [self._widgets[k] for k in keys if k in self._widgets]

        def bind_jump(w, nxt):
            def go(_e):
                nxt.focus_set()
                return "break"
            w.bind("<Tab>", go)
            w.bind("<Return>", go)

        for i, w in enumerate(order):
            nxt = order[(i + 1) % len(order)]
            bind_jump(w, nxt)

        # Отключаем фокус для кнопок и лейблов
        proto_frame = self._tab_frames.get("proto")
        if proto_frame:
            for widget in proto_frame.winfo_children():
                if isinstance(widget, (ttk.Button, ttk.Label)):
                    widget.configure(takefocus=0)

    def _scrollable(self, parent):
        canvas = tk.Canvas(parent, borderwidth=0, highlightthickness=0)
        scroll = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        inner.bind("<Configure>", lambda e, c=canvas: c.configure(scrollregion=c.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return inner

    def _pair_dt(self, parent, row, lbl_d, lbl_t, key_d, key_t):
        ttk.Label(parent, text=lbl_d).grid(row=row, column=0, sticky="w", padx=8, pady=6)
        d = DateSplit(parent, self.field_vars[key_d])
        d.grid(row=row, column=1, sticky="w", padx=(0, 12), pady=6)
        self._widgets[key_d] = ('date', d.children_entries())
        self._split_objs[key_d] = d   # <-- добавили
        ttk.Label(parent, text=lbl_t).grid(row=row, column=2, sticky="w", padx=8, pady=6)
        t = TimeSplit(parent, self.field_vars[key_t])
        t.grid(row=row, column=3, sticky="w", padx=(0, 12), pady=6)
        self._widgets[key_t] = ('time', t.children_entries())
        self._split_objs[key_t] = t   # <-- добавили

    def _single_date(self, parent, row, lbl, key):
        ttk.Label(parent, text=lbl).grid(sticky="w", row=row, column=0, padx=8, pady=6)
        d = DateSplit(parent, self.field_vars[key])
        d.grid(row=row, column=1, sticky="w", padx=(0, 12), pady=6)
        self._widgets[key] = ('date', d.children_entries())
        self._split_objs[key] = d      # <-- добавили

    def _pair_dt_new(self, parent, row, lbl_d, lbl_t, key_d, key_t):
        """Новая версия с DateEntry/TimeEntry + кнопка 'Сейчас'"""
        ttk.Label(parent, text=lbl_d).grid(row=row, column=0, sticky="w", padx=8, pady=6)

        date_entry = DateEntry(parent, self.field_vars[key_d])
        date_entry.grid(row=row, column=1, sticky="w", padx=(0, 6), pady=6)
        self._date_widgets[key_d] = date_entry

        ttk.Label(parent, text=lbl_t).grid(row=row, column=2, sticky="w", padx=8, pady=6)

        time_entry = TimeEntry(parent, self.field_vars[key_t])
        time_entry.grid(row=row, column=3, sticky="w", padx=(0, 6), pady=6)
        self._time_widgets[key_t] = time_entry

        # Кнопка "Сейчас" для violation_date/time, для остальных автоматически
        if key_d == "violation_date":
            btn_now = ttk.Button(parent, text="Сейчас", width=8,
                                 command=lambda: set_now(date_entry, time_entry))
            btn_now.grid(row=row, column=4, sticky="w", padx=4, pady=6)
            # Ctrl+любая клавиша на дату нарушения - заполняет системным временем
            def set_now_on_ctrl(e, de=date_entry, te=time_entry):
                set_now(de, te)
                return "break"
            date_entry.bind("<Control-n>", set_now_on_ctrl)
            date_entry.bind("<Control-N>", set_now_on_ctrl)
            date_entry.bind("<Control-space>", set_now_on_ctrl)
            time_entry.bind("<Control-n>", set_now_on_ctrl)
            time_entry.bind("<Control-N>", set_now_on_ctrl)
            time_entry.bind("<Control-space>", set_now_on_ctrl)
        else:
            # Для остальных полей - автозаполнение при получении фокуса
            date_entry.bind("<FocusIn>", lambda e, kd=key_d, kt=key_t: self._autofill_datetime(kd, kt))

        self._widgets[key_d] = date_entry
        self._widgets[key_t] = time_entry

    def _enable_entry_operations(self, entry_widget):
        """Включает копирование/вставку для однострочного Entry"""
        # Контекстное меню для Entry
        context_menu = tk.Menu(entry_widget, tearoff=0)

        def copy_text():
            try:
                entry_widget.event_generate("<<Copy>>")
            except:
                pass

        def cut_text():
            try:
                entry_widget.event_generate("<<Cut>>")
            except:
                pass

        def paste_text():
            try:
                entry_widget.event_generate("<<Paste>>")
            except:
                pass

        def select_all():
            entry_widget.select_range(0, "end")
            entry_widget.icursor("end")

        context_menu.add_command(label="Копировать", command=copy_text)
        context_menu.add_command(label="Вырезать", command=cut_text)
        context_menu.add_command(label="Вставить", command=paste_text)
        context_menu.add_separator()
        context_menu.add_command(label="Выделить всё", command=select_all)

        def show_context_menu(event):
            try:
                context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                context_menu.grab_release()

        entry_widget.bind("<Button-3>", show_context_menu)

    def _enable_text_operations(self, text_widget):
        """Включает копирование/вставку для текстового виджета - использует встроенную функциональность Tkinter"""
        # Tkinter уже поддерживает Ctrl+C/V/X по умолчанию для Text виджетов
        # Но на Windows иногда нужно явно включить
        
        def select_all(event=None):
            text_widget.tag_add("sel", "1.0", "end")
            return "break"
        
        # Ctrl+A для выделения всего
        text_widget.bind("<Control-a>", select_all)
        text_widget.bind("<Control-A>", select_all)
        
        # Контекстное меню
        context_menu = tk.Menu(text_widget, tearoff=0)
        context_menu.add_command(label="Копировать", command=lambda: text_widget.event_generate("<<Copy>>"))
        context_menu.add_command(label="Вырезать", command=lambda: text_widget.event_generate("<<Cut>>"))
        context_menu.add_command(label="Вставить", command=lambda: text_widget.event_generate("<<Paste>>"))
        context_menu.add_separator()
        context_menu.add_command(label="Выделить всё", command=select_all)
        
        def show_context_menu(event):
            try:
                context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                context_menu.grab_release()
        
        text_widget.bind("<Button-3>", show_context_menu)

    def _make_widget(self, parent, key, readonly=False, is_text=False):
        if key in self._combobox_values:
            return ttk.Combobox(parent, textvariable=self.field_vars[key], values=self._combobox_values[key], state="readonly", width=40)
        # Смягчающие/Отягчающие — однострочные Entry
        if key in ("mitigating_circumstances", "aggravating_circumstances"):
            e = ttk.Entry(parent, textvariable=self.field_vars[key], width=60)
            self._widgets[key] = e
            return e
        # Тонкие Entry для трех полей (вместо Text) с автозаполнением
        if key == "attachments":
            e = ttk.Entry(parent, textvariable=self.field_vars[key], width=60)
            # Автозаполнение при получении фокуса
            def autofill_attachments(event):
                if not self.field_vars["attachments"].get():
                    self.field_vars["attachments"].set("рапорт, ИБД-Р, ГИСМУ")
            e.bind("<FocusIn>", autofill_attachments)
            self._widgets[key] = e
            return e
        if key == "other_info":
            e = ttk.Entry(parent, textvariable=self.field_vars[key], width=60)
            # Автозаполнение при получении фокуса
            def autofill_other_info(event):
                if not self.field_vars["other_info"].get():
                    self.field_vars["other_info"].set("нет")
            e.bind("<FocusIn>", autofill_other_info)
            self._widgets[key] = e
            return e
        if key == "offender_explanation":
            e = ttk.Entry(parent, textvariable=self.field_vars[key], width=60)
            self._widgets[key] = e
            return e
        # Дата рождения - явная ветка для DateEntry
        if key == "offender_birthdate":
            w = DateEntry(parent, textvariable=self.field_vars[key])
            self._widgets[key] = w
            return w
        # Используем новые виджеты DateEntry для дат в правонарушителе
        if key.endswith("_date") and key in ["arrival_date", "evasion_date", "previous_admin_liability_date"]:
            de = DateEntry(parent, self.field_vars[key])
            self._date_widgets[key] = de
            return de
        if key.endswith("_date"):
            return DateSplit(parent, self.field_vars[key])
        if key.endswith("_time"):
            return TimeSplit(parent, self.field_vars[key])
        if is_text or key in {"attachments", "other_info"}:
            txt = tk.Text(parent, height=3, width=50)
            def on_out(e, k=key, t=txt):
                self.field_vars[k].set(t.get("1.0", "end-1c"))
            def on_in(e, k=key, t=txt):
                t.delete("1.0", "end")
                t.insert("1.0", self.field_vars[k].get())
            txt.bind("<FocusOut>", on_out)
            txt.bind("<FocusIn>", on_in)

            # Включаем копирование/вставку
            self._enable_text_operations(txt)

            if readonly:
                txt.configure(state="disabled")
            return txt
        e = ttk.Entry(parent, textvariable=self.field_vars[key], width=48)
        if readonly:
            e.configure(state="readonly")
            try:
                e.configure(readonlybackground="white")
            except:
                pass

        # Включаем контекстное меню для Entry
        self._enable_entry_operations(e)

        return e

    # ----- списки сотрудников к комбобоксам -----
    def refresh_person_lists(self):
        with conn() as c:
            self._employees = c.execute("SELECT id, police_department, department, position, rank, surname, initials FROM employees ORDER BY surname").fetchall()
            self._mgr_op = c.execute("SELECT id, department, unit, position, rank, surname, initials, address FROM managers WHERE role='op' ORDER BY surname").fetchall()
            self._mgr_umvd = c.execute("SELECT id, department, unit, position, rank, surname, initials, address FROM managers WHERE role='umvd' ORDER BY surname").fetchall()
            self._mgr_cvsig = c.execute("SELECT id, department, unit, position, rank, surname, initials, address FROM managers WHERE role='cvsig' ORDER BY surname").fetchall()
        self.cb_emp["values"] = [f"{s} {i}" for _, pd, d, p, r, s, i in self._employees]
        self.cb_op["values"] = [f"{s} {i}" for _, d, u, p, r, s, i, a in self._mgr_op]
        self.cb_umvd["values"] = [f"{s} {i}" for _, d, u, p, r, s, i, a in self._mgr_umvd]
        self.cb_cvsig["values"] = [f"{s} {i}" for _, d, u, p, r, s, i, a in self._mgr_cvsig]
        fallback = self.case_id is None and not any(self.field_vars.get(k, tk.StringVar()).get() for k in ("employee_id", "manager_op_id", "manager_umvd_id", "manager_cvsig_id"))
        self._restore_people_selection(fallback_to_state=fallback)

    def apply_employee_to_placeholders(self):
        idx = self.cb_emp.current()
        if idx is None or idx < 0 or not self._employees:
            return
        _id, police_dept, dept, pos, rank, surname, initials = self._employees[idx]
        self.field_vars["police_department"].set(police_dept or "")
        self.field_vars["employee_department"].set(dept or "")
        self.field_vars["employee_position"].set(pos or "")
        self.field_vars["employee_rank"].set(rank or "")
        self.field_vars["employee_surname"].set(surname or "")
        self.field_vars["employee_initials"].set(initials or "")
        self.field_vars["employee_id"].set(str(_id))
        set_state("last_employee_id", str(_id))

    def apply_manager(self, role):
        lst = {"op": self._mgr_op, "umvd": self._mgr_umvd, "cvsig": self._mgr_cvsig}[role]
        idx = {"op": self.cb_op.current(), "umvd": self.cb_umvd.current(), "cvsig": self.cb_cvsig.current()}[role]
        if not lst or idx is None or idx < 0:
            return
        _id, department, unit, position, rank, surname, initials, address = lst[idx]
        if role == "op":
            self.field_vars["op_unit"].set(unit or "")
            self.field_vars["police_chief_position"].set(position or "")
            self.field_vars["police_chief_rank"].set(rank or "")
            self.field_vars["police_chief_surname"].set(surname or "")
            self.field_vars["police_chief_initials"].set(initials or "")
            self.field_vars["manager_op_id"].set(str(_id))
        elif role == "umvd":
            self.field_vars["umvd_unit"].set(unit or "")
            self.field_vars["chief_position"].set(position or "")
            self.field_vars["chief_rank"].set(rank or "")
            self.field_vars["chief_surname"].set(surname or "")
            self.field_vars["chief_initials"].set(initials or "")
            self.field_vars["manager_umvd_id"].set(str(_id))
        else:
            self.field_vars["cvsig_unit"].set(unit or "")
            self.field_vars["detention_chief_position"].set(position or "")
            self.field_vars["detention_chief_rank"].set(rank or "")
            self.field_vars["detention_chief_surname"].set(surname or "")
            self.field_vars["detention_chief_initials"].set(initials or "")
            self.field_vars["manager_cvsig_id"].set(str(_id))
        set_state(f"last_{role}_id", str(_id))

    def _restore_last_choices(self):
        self._restore_people_selection(fallback_to_state=True)

    def _set_combo_by_id(self, combo, rows, target_id: str | None) -> bool:
        if not target_id:
            return False
        for i, row in enumerate(rows):
            if str(row[0]) == str(target_id):
                combo.current(i)
                combo.event_generate("<<ComboboxSelected>>")
                return True
        return False

    def _restore_people_selection(self, fallback_to_state: bool):
        mapping = [
            (self.cb_emp, self._employees, "employee_id", "last_employee_id"),
            (self.cb_op, self._mgr_op, "manager_op_id", "last_op_id"),
            (self.cb_umvd, self._mgr_umvd, "manager_umvd_id", "last_umvd_id"),
            (self.cb_cvsig, self._mgr_cvsig, "manager_cvsig_id", "last_cvsig_id"),
        ]
        for combo, rows, field_name, state_key in mapping:
            field_var = self.field_vars.get(field_name)
            case_id = field_var.get().strip() if field_var else ""
            if self._set_combo_by_id(combo, rows, case_id):
                continue
            if fallback_to_state and self._set_combo_by_id(combo, rows, get_state(state_key)):
                continue
            combo.set("")

    def sync_all_from_vars(self):
        from widgets import DateEntry, TimeEntry, DateSplit, TimeSplit

        # даты/время — использовать правильные методы для установки значений
        for key, w in self._widgets.items():
            try:
                val = self.field_vars[key].get()
                if isinstance(w, DateEntry):
                    w.set_from_string(val)
                elif isinstance(w, TimeEntry):
                    w.set_from_string(val)
            except Exception:
                pass

        # старые DateSplit/TimeSplit виджеты
        for key, obj in self._split_objs.items():
            try:
                obj._split_from_var()  # просто используем внутренний метод
            except Exception:
                pass

        # большие текстовые — сразу показать содержимое
        for key, w in self._widgets.items():
            try:
                if isinstance(w, tk.Text):
                    w.delete("1.0", "end")
                    w.insert("1.0", self.field_vars[key].get())
                elif isinstance(w, ttk.Combobox):
                    # если у комбобокса есть текст — выставим его
                    val = self.field_vars.get(key).get() if key in self.field_vars else ""
                    if val:
                        w.set(val)
            except Exception:
                pass

    def _update_uin(self, *args):
        pn = self.field_vars["protocol_number"].get().strip()
        uin_value = calc_uin_from_protocol(pn)
        # Обновляем УИН через temporary normal state
        if hasattr(self, '_uin_entry'):
            try:
                self._uin_entry.configure(state="normal")
                self.field_vars["uin"].set(uin_value)
                self._uin_entry.configure(state="readonly")
            except:
                # Виджет уже уничтожен (например, при пересоздании вкладок)
                self.field_vars["uin"].set(uin_value)
        else:
            self.field_vars["uin"].set(uin_value)

    def _update_marital_options(self):
        """Обновляет список семейного положения в зависимости от пола"""
        cb = self._widgets.get("offender_marital_status")
        if not isinstance(cb, ttk.Combobox):
            return
        gkey = _gender_key(self.field_vars["offender_gender"].get())
        vals = MARITAL_BY_GENDER[gkey]
        cb.configure(values=vals)
        # если текущее значение не подходит — сбрасываем на первое
        cur = self.field_vars["offender_marital_status"].get().strip().lower()
        if not any(cur == v.lower() for v in vals):
            if vals:
                self.field_vars["offender_marital_status"].set(vals[0])

    def _on_citizenship_select(self, country_data):
        """
        Callback при выборе страны из автодополнения
        country_data = (id, name_display, work_permit_category, iso_code, name_short)
        """
        self._selected_country_data = country_data

        # Автоматически определяем категорию для 18.10 ч.2
        if len(country_data) >= 3:
            category = country_data[2]  # work_permit_category: ЕАЭС | ПАТЕНТ | РАЗРЕШЕНИЕ





    def _addr_offense_dialog(self):
        """Диалог для заполнения адреса правонарушения"""
        win = tk.Toplevel(self)
        win.title("Адрес правонарушения")
        win.geometry("500x220")
        win.transient(self)
        win.grab_set()
        
        # Добавляем привязки клавиш для операций с буфером обмена
        add_clipboard_bindings(win)

        def add_row(lbl, default=""):
            fr = ttk.Frame(win)
            fr.pack(fill="x", padx=10, pady=4)
            ttk.Label(fr, text=lbl, width=14).pack(side="left")
            ent = ttk.Entry(fr, width=40)
            ent.pack(side="left", fill="x", expand=True)
            if default:
                ent.insert(0, default)
            return ent

        e_city = add_row("Город", "Санкт-Петербург")
        e_street = add_row("Улица")
        e_house = add_row("Дом")
        e_flat = add_row("Квартира")

        def ok():
            parts = []
            city = e_city.get().strip()
            street = e_street.get().strip()
            house = e_house.get().strip()
            flat = e_flat.get().strip()
            if city:
                parts.append(city)
            if street:
                parts.append(f"ул. {street}")
            if house:
                parts.append(f"д. {house}")
            if flat:
                parts.append(f"кв. {flat}")
            self.field_vars["offense_address"].set(", ".join(parts))
            win.destroy()

        btns = ttk.Frame(win)
        btns.pack(fill="x", padx=10, pady=(6, 10))
        ttk.Button(btns, text="ОК", command=ok).pack(side="right")
        ttk.Button(btns, text="Отмена", command=win.destroy).pack(side="right", padx=(0, 6))

    def ensure_inflections(self) -> bool:
        """Показывает окно подтверждения склонений ФИО. Возвращает True, если подтверждено."""
        s = self.field_vars["offender_surname"].get().strip()
        n = self.field_vars["offender_name"].get().strip()
        p = self.field_vars["offender_patronymic"].get().strip()
        g = self.field_vars["offender_gender"].get().strip()
        if not (s and n):
            return True  # без базовых Ф/И нечего подтверждать

        # текущие значения (что уже сохранено в карточке)
        current = {}
        for _gram, suf, _title, _q in CASES_FULL:
            for part in ["surname", "name", "patronymic"]:
                key = f"offender_{part}_{suf}"
                current[key] = self.field_vars.get(key, tk.StringVar()).get().strip()
        confirmed = {"ok": False}

        def _apply(res: dict):
            for k, v in res.items():
                if k in self.field_vars:
                    self.field_vars[k].set(v)
                else:
                    self.field_vars[k] = tk.StringVar(value=v)
            # Запоминаем для какого ФИО были подтверждены склонения
            self._last_inflected_fio = {"surname": s, "name": n, "patronymic": p}
            confirmed["ok"] = True

        # Проверяем, изменилось ли ФИО с момента последнего склонения
        fio_changed = (
            self._last_inflected_fio.get("surname") != s or
            self._last_inflected_fio.get("name") != n or
            self._last_inflected_fio.get("patronymic") != p
        )

        # Если ФИО изменилось - очищаем старые склонения
        if fio_changed:
            for _gram, suf, _title, _q in CASES_FULL:
                if suf == "nom":  # именительный не трогаем
                    continue
                for part in ["surname", "name", "patronymic"]:
                    key = f"offender_{part}_{suf}"
                    if key in self.field_vars:
                        self.field_vars[key].set("")
                    current[key] = ""

        # Показывать всегда или только когда не хватает значений или ФИО изменилось
        need_dialog = ALWAYS_CONFIRM_INFLECTIONS or fio_changed or any(
            not v for k, v in current.items() if not k.endswith("_nom")
        )

        if need_dialog:
            dlg = InflectConfirmDialog(self,
                                       base_fio={"surname": s, "name": n, "patr": p, "gender": g},
                                       current=current,
                                       on_ok=_apply)
            self.wait_window(dlg)

        # Сформируем «склеенные» строки ФИО для контекста
        for suf in ["gen", "dat", "acc", "ins", "pre"]:
            fio = " ".join([
                self.field_vars.get(f"offender_surname_{suf}", tk.StringVar()).get().strip(),
                self.field_vars.get(f"offender_name_{suf}", tk.StringVar()).get().strip(),
                self.field_vars.get(f"offender_patronymic_{suf}", tk.StringVar()).get().strip(),
            ]).strip()
            self.field_vars[f"offender_fio_{suf}"] = tk.StringVar(value=fio)

        return True if (not need_dialog or confirmed["ok"]) else False

    # ----- логика полей -----
    def _autofill_datetime(self, key_d, key_t):
        """Автоматически заполняет дату и время с интервалами от предыдущих значений"""
        # Проверяем, что поле пустое, если нет - не трогаем
        date_widget = self._date_widgets.get(key_d)
        time_widget = self._time_widgets.get(key_t)
        if not date_widget or not time_widget:
            return

        current_dt = get_datetime_from(date_widget, time_widget)
        if current_dt:
            # Уже заполнено - не трогаем
            return

        # Определяем базовое время в зависимости от поля
        if key_d == "delivery_date":
            # +10 минут от времени нарушения
            base_date = self._date_widgets.get("violation_date")
            base_time = self._time_widgets.get("violation_time")
            if base_date and base_time:
                base_dt = get_datetime_from(base_date, base_time)
                if base_dt:
                    new_dt = base_dt + datetime.timedelta(minutes=10)
                    set_datetime_from(date_widget, time_widget, new_dt)

        elif key_d == "detention_date":
            # +10 минут от времени доставления
            base_date = self._date_widgets.get("delivery_date")
            base_time = self._time_widgets.get("delivery_time")
            if base_date and base_time:
                base_dt = get_datetime_from(base_date, base_time)
                if base_dt:
                    new_dt = base_dt + datetime.timedelta(minutes=10)
                    set_datetime_from(date_widget, time_widget, new_dt)

        elif key_d == "protocol_date":
            # +10 минут от времени задержания
            base_date = self._date_widgets.get("detention_date")
            base_time = self._time_widgets.get("detention_time")
            if base_date and base_time:
                base_dt = get_datetime_from(base_date, base_time)
                if base_dt:
                    new_dt = base_dt + datetime.timedelta(minutes=10)
                    set_datetime_from(date_widget, time_widget, new_dt)

        elif key_d == "protocol_acquaintance_date":
            # +10 минут от времени составления протокола
            base_date = self._date_widgets.get("protocol_date")
            base_time = self._time_widgets.get("protocol_time")
            if base_date and base_time:
                base_dt = get_datetime_from(base_date, base_time)
                if base_dt:
                    new_dt = base_dt + datetime.timedelta(minutes=10)
                    set_datetime_from(date_widget, time_widget, new_dt)

        elif key_d == "hearing_date":
            # Рассмотрение в 09:00. Если ознакомление было до 09:00, то в тот же день.
            # Если после 09:00, то на следующий день в 09:00
            base_date = self._date_widgets.get("protocol_acquaintance_date")
            base_time = self._time_widgets.get("protocol_acquaintance_time")
            if base_date and base_time:
                base_dt = get_datetime_from(base_date, base_time)
                if base_dt:
                    # Если ознакомление было до 09:00, рассмотрение сегодня в 09:00
                    if base_dt.hour < 9:
                        new_dt = datetime.datetime.combine(base_dt.date(), datetime.time(9, 0))
                    else:
                        # Иначе на следующий день в 09:00
                        new_date = base_dt.date() + datetime.timedelta(days=1)
                        new_dt = datetime.datetime.combine(new_date, datetime.time(9, 0))
                    set_datetime_from(date_widget, time_widget, new_dt)

        elif key_d == "penalty_decision_date":
            # +20 минут от времени рассмотрения
            base_date = self._date_widgets.get("hearing_date")
            base_time = self._time_widgets.get("hearing_time")
            if base_date and base_time:
                base_dt = get_datetime_from(base_date, base_time)
                if base_dt:
                    new_dt = base_dt + datetime.timedelta(minutes=20)
                    set_datetime_from(date_widget, time_widget, new_dt)

    def _autofill_initials(self):
        self.field_vars["offender_initials"].set(compute_initials(self.field_vars["offender_name"].get(),
                                                                   self.field_vars["offender_patronymic"].get()))

    def open_docid_dialog(self):
        DocIDDialog(self, on_insert=lambda txt: self.field_vars["offender_id_document"].set(txt))

    def open_id_document_dialog(self):
        """Открывает диалог для ввода данных документа удостоверяющего личность"""
        win = tk.Toplevel(self)
        win.title("Документ удостоверяющий личность")
        win.geometry("500x350")
        win.transient(self)
        win.grab_set()
        
        # Добавляем привязки клавиш для операций с буфером обмена
        add_clipboard_bindings(win)

        # Центрируем окно
        win.update_idletasks()
        x = (win.winfo_screenwidth() // 2) - (win.winfo_width() // 2)
        y = (win.winfo_screenheight() // 2) - (win.winfo_height() // 2)
        win.geometry(f"+{x}+{y}")

        # Тип документа
        ttk.Label(win, text="Тип документа:").pack(padx=10, pady=(10, 2), anchor="w")
        doc_type_var = tk.StringVar(value=self.field_vars["offender_id_document_type"].get())
        doc_type_cb = ttk.Combobox(win, textvariable=doc_type_var, state="readonly", width=50)
        doc_type_cb["values"] = [
            "Паспорт гражданина РФ",
            "Иностранный паспорт",
            "Вид на жительство",
            "Иной документ"
        ]
        doc_type_cb.pack(padx=10, pady=(0, 10), fill="x")

        # Серия
        ttk.Label(win, text="Серия:").pack(padx=10, pady=(5, 2), anchor="w")
        series_var = tk.StringVar(value=self.field_vars["offender_id_document_series"].get())
        series_entry = ttk.Entry(win, textvariable=series_var, width=50)
        series_entry.pack(padx=10, pady=(0, 10), fill="x")

        # Номер
        ttk.Label(win, text="Номер:").pack(padx=10, pady=(5, 2), anchor="w")
        number_var = tk.StringVar(value=self.field_vars["offender_id_document_number"].get())
        number_entry = ttk.Entry(win, textvariable=number_var, width=50)
        number_entry.pack(padx=10, pady=(0, 10), fill="x")

        # Дата выдачи
        ttk.Label(win, text="Дата выдачи:").pack(padx=10, pady=(5, 2), anchor="w")
        issue_date_var = tk.StringVar(value=self.field_vars["offender_id_document_issue_date"].get())
        from widgets import DateEntry
        issue_date_entry = DateEntry(win, issue_date_var)
        issue_date_entry.pack(padx=10, pady=(0, 10), fill="x")

        # Кем выдан
        ttk.Label(win, text="Кем выдан:").pack(padx=10, pady=(5, 2), anchor="w")
        issued_by_var = tk.StringVar(value=self.field_vars["offender_id_document_issued_by"].get())
        issued_by_entry = ttk.Entry(win, textvariable=issued_by_var, width=50)
        issued_by_entry.pack(padx=10, pady=(0, 10), fill="x")

        def ok():
            # Сохраняем все поля
            self.field_vars["offender_id_document_type"].set(doc_type_var.get())
            self.field_vars["offender_id_document_series"].set(series_var.get())
            self.field_vars["offender_id_document_number"].set(number_var.get())
            self.field_vars["offender_id_document_issue_date"].set(issue_date_var.get())
            self.field_vars["offender_id_document_issued_by"].set(issued_by_var.get())

            # Формируем строку для основного поля
            doc_parts = []
            if doc_type_var.get():
                doc_parts.append(doc_type_var.get())
            if series_var.get():
                doc_parts.append(f"серия {series_var.get()}")
            if number_var.get():
                doc_parts.append(f"№ {number_var.get()}")
            if issue_date_var.get():
                doc_parts.append(f"выдан {issue_date_var.get()}")
            if issued_by_var.get():
                doc_parts.append(f"{issued_by_var.get()}")

            self.field_vars["offender_id_document"].set(", ".join(doc_parts))
            win.destroy()

        # Кнопки
        btns = ttk.Frame(win)
        btns.pack(fill="x", padx=10, pady=(10, 10))
        ttk.Button(btns, text="ОК", command=ok).pack(side="right", padx=(5, 0))
        ttk.Button(btns, text="Отмена", command=win.destroy).pack(side="right")

    def open_explanation_dialog(self, text_widget):
        ExplanationDialog(self, context_getter=self.gather_context, on_apply=lambda s: (text_widget.delete("1.0", "end"), text_widget.insert("1.0", s)))

    def open_explanation_templates_dialog(self):
        """Открывает диалог для работы с шаблонами объяснений"""
        import datetime
        import re

        win = tk.Toplevel(self)
        current_article = self.article_key.get()
        article_title = ARTICLE_CFG.get(current_article, {}).get("title", current_article)
        win.title(f"Объяснение правонарушителя — {article_title}")
        win.geometry("950x650")
        win.transient(self)
        win.grab_set()
        
        # Добавляем привязки клавиш для операций с буфером обмена
        add_clipboard_bindings(win)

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

        # ===== ОСНОВНАЯ ПАНЕЛЬ: split view (список шаблонов слева + редактор справа) =====
        main_paned = ttk.PanedWindow(win, orient="horizontal")
        main_paned.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # --- ЛЕВАЯ ПАНЕЛЬ: список шаблонов ---
        left_frame = ttk.Frame(main_paned, width=300)
        main_paned.add(left_frame, weight=1)

        ttk.Label(left_frame, text="Шаблоны:", font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=(0, 5))

        # Listbox для списка шаблонов
        templates_listbox = tk.Listbox(left_frame, height=20, activestyle="dotbox")
        templates_listbox.pack(fill="both", expand=True, side="left")

        templates_scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=templates_listbox.yview)
        templates_scrollbar.pack(side="right", fill="y")
        templates_listbox.configure(yscrollcommand=templates_scrollbar.set)

        # Кнопки управления шаблонами
        left_btn_frame = ttk.Frame(left_frame)
        left_btn_frame.pack(fill="x", pady=(5, 0))

        # --- ПРАВАЯ ПАНЕЛЬ: редактор текста ---
        right_frame = ttk.Frame(main_paned)
        main_paned.add(right_frame, weight=3)

        # Заголовок редактора + счётчик символов
        editor_header = ttk.Frame(right_frame)
        editor_header.pack(fill="x", pady=(0, 5))

        ttk.Label(editor_header, text="Редактор:", font=("TkDefaultFont", 10, "bold")).pack(side="left")
        char_count_label = ttk.Label(editor_header, text="Символов: 0", foreground="gray")
        char_count_label.pack(side="right")

        # Текстовое поле
        text_frame = ttk.Frame(right_frame)
        text_frame.pack(fill="both", expand=True)

        text_widget = tk.Text(text_frame, wrap="word", height=20, font=("Arial", 10))
        text_widget.pack(side="left", fill="both", expand=True)

        # Включаем стандартные операции копирования/вставки
        self._enable_text_operations(text_widget)

        text_scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=text_widget.yview)
        text_scrollbar.pack(side="right", fill="y")
        text_widget.configure(yscrollcommand=text_scrollbar.set)

        # Панель быстрой вставки
        quick_insert_frame = ttk.LabelFrame(right_frame, text="Быстрая вставка", padding=5)
        quick_insert_frame.pack(fill="x", pady=(5, 0))

        # ===== ФУНКЦИИ РАБОТЫ С ШАБЛОНАМИ =====
        templates_data = []  # список (id, name, article_key, content)

        def load_templates(filter_article=None):
            """Загрузка шаблонов с фильтром по статье"""
            nonlocal templates_data
            with conn() as c:
                if filter_article and filter_article != "Все статьи":
                    rows = c.execute(
                        "SELECT id, name, article_key, content FROM explanation_templates WHERE article_key=? OR article_key IS NULL ORDER BY name",
                        (filter_article,)
                    ).fetchall()
                else:
                    rows = c.execute(
                        "SELECT id, name, article_key, content FROM explanation_templates ORDER BY name"
                    ).fetchall()

            templates_data = [(r[0], r[1], r[2], r[3]) for r in rows]
            templates_listbox.delete(0, "end")

            for _, name, art, _ in templates_data:
                display_name = f"{name} [{art or 'Общий'}]" if art else name
                templates_listbox.insert("end", display_name)

        def on_template_select(event):
            """При выборе шаблона из списка загружаем его содержимое"""
            selection = templates_listbox.curselection()
            if not selection:
                return
            idx = selection[0]
            if idx >= len(templates_data):
                return

            _, _, _, content = templates_data[idx]
            text_widget.delete("1.0", "end")
            text_widget.insert("1.0", content)
            update_char_count()

        templates_listbox.bind("<<ListboxSelect>>", on_template_select)

        def on_article_filter_change(event):
            """При смене фильтра статьи перезагружаем список"""
            filter_val = article_filter_var.get()
            load_templates(filter_val)

        article_filter_cb.bind("<<ComboboxSelected>>", on_article_filter_change)

        def save_template():
            """Сохранить текущий текст как шаблон"""
            content = text_widget.get("1.0", "end-1c").strip()
            if not content:
                messagebox.showwarning("Пустой шаблон", "Текст шаблона не может быть пустым", parent=win)
                return

            name = simpledialog.askstring("Новый шаблон", "Введите название шаблона:", parent=win)
            if not name:
                return

            now = datetime.datetime.now().isoformat(timespec="seconds")
            art_key = current_article if current_article else None

            with conn() as c:
                existing = c.execute("SELECT id FROM explanation_templates WHERE name=?", (name,)).fetchone()
                if existing:
                    if not messagebox.askyesno("Перезаписать?", f"Шаблон '{name}' уже существует. Перезаписать?", parent=win):
                        return
                    c.execute("UPDATE explanation_templates SET content=?, updated_at=?, article_key=? WHERE name=?",
                             (content, now, art_key, name))
                    messagebox.showinfo("Сохранено", f"Шаблон '{name}' обновлен", parent=win)
                else:
                    c.execute("INSERT INTO explanation_templates(name, content, article_key, created_at, updated_at) VALUES(?,?,?,?,?)",
                             (name, content, art_key, now, now))
                    messagebox.showinfo("Сохранено", f"Шаблон '{name}' создан", parent=win)

            load_templates(article_filter_var.get())

        def delete_template():
            """Удалить выбранный шаблон"""
            selection = templates_listbox.curselection()
            if not selection:
                messagebox.showwarning("Ошибка", "Выберите шаблон для удаления", parent=win)
                return

            idx = selection[0]
            template_id, name, _, _ = templates_data[idx]

            if not messagebox.askyesno("Подтверждение", f"Удалить шаблон '{name}'?", parent=win):
                return

            with conn() as c:
                c.execute("DELETE FROM explanation_templates WHERE id=?", (template_id,))

            messagebox.showinfo("Удалено", f"Шаблон '{name}' удален", parent=win)
            load_templates(article_filter_var.get())
            text_widget.delete("1.0", "end")

        def duplicate_template():
            """Дублировать выбранный шаблон"""
            selection = templates_listbox.curselection()
            if not selection:
                messagebox.showwarning("Ошибка", "Выберите шаблон для дублирования", parent=win)
                return

            idx = selection[0]
            _, old_name, art_key, content = templates_data[idx]

            new_name = simpledialog.askstring("Дублировать шаблон",
                                              f"Введите название для копии шаблона '{old_name}':",
                                              initialvalue=f"{old_name} (копия)",
                                              parent=win)
            if not new_name:
                return

            now = datetime.datetime.now().isoformat(timespec="seconds")
            with conn() as c:
                c.execute("INSERT INTO explanation_templates(name, content, article_key, created_at, updated_at) VALUES(?,?,?,?,?)",
                         (new_name, content, art_key, now, now))

            messagebox.showinfo("Создано", f"Шаблон '{new_name}' создан", parent=win)
            load_templates(article_filter_var.get())

        def rename_template():
            """Переименовать выбранный шаблон"""
            selection = templates_listbox.curselection()
            if not selection:
                messagebox.showwarning("Ошибка", "Выберите шаблон для переименования", parent=win)
                return

            idx = selection[0]
            template_id, old_name, _, _ = templates_data[idx]

            new_name = simpledialog.askstring("Переименовать",
                                              "Введите новое название шаблона:",
                                              initialvalue=old_name,
                                              parent=win)
            if not new_name or new_name == old_name:
                return

            now = datetime.datetime.now().isoformat(timespec="seconds")
            with conn() as c:
                c.execute("UPDATE explanation_templates SET name=?, updated_at=? WHERE id=?",
                         (new_name, now, template_id))

            messagebox.showinfo("Переименовано", f"Шаблон переименован в '{new_name}'", parent=win)
            load_templates(article_filter_var.get())

        # Кнопки управления
        ttk.Button(left_btn_frame, text="Сохранить", command=save_template, width=15).pack(fill="x", pady=2)
        ttk.Button(left_btn_frame, text="Удалить", command=delete_template, width=15).pack(fill="x", pady=2)
        ttk.Button(left_btn_frame, text="Дублировать", command=duplicate_template, width=15).pack(fill="x", pady=2)
        ttk.Button(left_btn_frame, text="Переименовать", command=rename_template, width=15).pack(fill="x", pady=2)

        # ===== ЗАМЕНА ПЕРЕМЕННЫХ =====
        def replace_variables(text):
            """Заменяет переменные {{ФИО}}, {{Дата}} и т.д. на реальные значения"""
            # Получаем данные из текущего дела
            surname = self.field_vars.get("offender_surname", tk.StringVar()).get()
            name = self.field_vars.get("offender_name", tk.StringVar()).get()
            patronymic = self.field_vars.get("offender_patronymic", tk.StringVar()).get()
            fio = f"{surname} {name} {patronymic}".strip()

            violation_date = self.field_vars.get("violation_date", tk.StringVar()).get()
            protocol_date = self.field_vars.get("protocol_date", tk.StringVar()).get()
            offense_address = self.field_vars.get("offense_address", tk.StringVar()).get()

            replacements = {
                "ФИО": fio,
                "Фамилия": surname,
                "Имя": name,
                "Отчество": patronymic,
                "Дата_нарушения": violation_date,
                "Дата_протокола": protocol_date,
                "Адрес": offense_address,
                "Дата": datetime.datetime.now().strftime("%d.%m.%Y"),
                "Время": datetime.datetime.now().strftime("%H:%M"),
            }

            def replace_func(match):
                key = match.group(1)
                return replacements.get(key, match.group(0))

            return re.sub(r'\{\{\s*(\w+)\s*\}\}', replace_func, text)

        def insert_variable(var_name):
            """Вставить переменную в текст"""
            text_widget.insert("insert", f"{{{{{var_name}}}}}")
            text_widget.focus_set()

        def preview_with_variables():
            """Предпросмотр текста с заменёнными переменными"""
            content = text_widget.get("1.0", "end-1c")
            replaced = replace_variables(content)

            preview_win = tk.Toplevel(win)
            preview_win.title("Предпросмотр с данными")
            preview_win.geometry("600x400")
            preview_win.transient(win)

            preview_text = tk.Text(preview_win, wrap="word", font=("Arial", 10))
            preview_text.pack(fill="both", expand=True, padx=10, pady=10)
            preview_text.insert("1.0", replaced)
            preview_text.configure(state="disabled")

            ttk.Button(preview_win, text="Закрыть", command=preview_win.destroy).pack(pady=(0, 10))

        def update_char_count(event=None):
            """Обновить счётчик символов"""
            content = text_widget.get("1.0", "end-1c")
            char_count_label.config(text=f"Символов: {len(content)}")

        text_widget.bind("<KeyRelease>", update_char_count)

        # Кнопки быстрой вставки
        ttk.Button(quick_insert_frame, text="{{ФИО}}", command=lambda: insert_variable("ФИО")).pack(side="left", padx=2)
        ttk.Button(quick_insert_frame, text="{{Дата}}", command=lambda: insert_variable("Дата")).pack(side="left", padx=2)
        ttk.Button(quick_insert_frame, text="{{Адрес}}", command=lambda: insert_variable("Адрес")).pack(side="left", padx=2)
        ttk.Button(quick_insert_frame, text="Предпросмотр", command=preview_with_variables).pack(side="right", padx=2)

        # ===== НИЖНЯЯ ПАНЕЛЬ: кнопки ОК/Отмена =====
        bottom_frame = ttk.Frame(win)
        bottom_frame.pack(fill="x", padx=10, pady=(0, 10))

        def ok():
            content = text_widget.get("1.0", "end-1c").strip()
            # Заменяем переменные перед сохранением
            final_content = replace_variables(content)
            self.field_vars["offender_explanation"].set(final_content)
            win.destroy()

        ttk.Button(bottom_frame, text="ОК", command=ok, width=12).pack(side="right", padx=(5, 0))
        ttk.Button(bottom_frame, text="Отмена", command=win.destroy, width=12).pack(side="right")

        # ===== ИНИЦИАЛИЗАЦИЯ =====
        # Загружаем шаблоны с фильтром по текущей статье
        load_templates(current_article)

        # Загружаем текущее значение поля
        current_value = self.field_vars["offender_explanation"].get()
        if current_value:
            text_widget.insert("1.0", current_value)

        update_char_count()

    # ----- горячие клавиши -----\n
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
        
        # Добавляем привязки клавиш для операций с буфером обмена
        add_clipboard_bindings(win)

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

        # Кнопки управления шаблонами (под списком) - будут созданы после определения функций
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

        # Панель вставки полей (улучшенный UX)
        placeholder_frame = ttk.LabelFrame(right_frame, text="Вставить поле", padding=8)
        placeholder_frame.pack(fill="x", pady=(10, 0))

        # Словарь: техническое_название -> (человекопонятное_название, группа)
        field_labels = {
            # ═══ ПРОТОКОЛ И ПРОЦЕСС ═══
            "protocol_number": ("Номер протокола", "Протокол"),
            "violation_date": ("Дата правонарушения", "Даты"),
            "violation_time": ("Время правонарушения", "Даты"),
            "offense_address": ("Адрес правонарушения", "Адреса"),
            "delivery_date": ("Дата вручения", "Даты"),
            "delivery_time": ("Время вручения", "Даты"),
            "detention_date": ("Дата задержания", "Даты"),
            "detention_time": ("Время задержания", "Даты"),
            "protocol_date": ("Дата составления протокола", "Даты"),
            "protocol_time": ("Время составления протокола", "Даты"),
            "protocol_acquaintance_date": ("Дата ознакомления с протоколом", "Даты"),
            "protocol_acquaintance_time": ("Время ознакомления с протоколом", "Даты"),
            "hearing_date": ("Дата рассмотрения дела", "Даты"),
            "hearing_time": ("Время рассмотрения дела", "Даты"),
            "penalty_decision_date": ("Дата вынесения постановления", "Даты"),
            "penalty_decision_time": ("Время вынесения постановления", "Даты"),
            "penalty_amount": ("Размер штрафа", "Процесс"),

            # ═══ ЛИЧНЫЕ ДАННЫЕ ПРАВОНАРУШИТЕЛЯ ═══
            "offender_gender": ("Пол правонарушителя", "Личные данные"),
            "offender_marital_status": ("Семейное положение", "Личные данные"),
            "offender_surname": ("Фамилия правонарушителя", "Личные данные"),
            "offender_name": ("Имя правонарушителя", "Личные данные"),
            "offender_patronymic": ("Отчество правонарушителя", "Личные данные"),
            "offender_initials": ("Инициалы правонарушителя", "Личные данные"),
            "offender_birthdate": ("Дата рождения", "Личные данные"),
            "offender_birthplace": ("Место рождения", "Личные данные"),
            "offender_citizenship": ("Гражданство", "Личные данные"),
            "offender_children": ("Наличие детей", "Личные данные"),

            # ═══ ДОКУМЕНТЫ ═══
            "offender_id_document": ("Документ удостоверяющий личность (полное название)", "Документы"),
            "offender_id_document_type": ("Тип документа", "Документы"),
            "offender_id_document_series": ("Серия документа", "Документы"),
            "offender_id_document_number": ("Номер документа", "Документы"),
            "offender_id_document_issue_date": ("Дата выдачи документа", "Документы"),
            "offender_id_document_issued_by": ("Кем выдан документ", "Документы"),
            "patent_type": ("Тип патента/разрешения", "Документы"),
            "work_patent_status": ("Статус патента", "Документы"),

            # ═══ АДРЕСА И МЕСТА ═══
            "offender_registration": ("Место регистрации", "Адреса"),
            "offender_residence": ("Место фактического проживания", "Адреса"),
            "migration_registration_address": ("Адрес миграционной регистрации", "Адреса"),

            # ═══ РАБОТА И ТРУДОУСТРОЙСТВО ═══
            "offender_workplace": ("Место работы (официальное)", "Работа"),
            "offender_jobtitle": ("Должность (официальная)", "Работа"),
            "offender_caught_workplace": ("Место работы (где застали)", "Работа"),
            "offender_caught_job": ("Должность (где застали)", "Работа"),
            "offender_stated_job": ("Должность (со слов правонарушителя)", "Работа"),

            # ═══ МИГРАЦИЯ ═══
            "arrival_date": ("Дата прибытия в РФ", "Миграция"),
            "arrival_checkpoint": ("Пункт пропуска (прибытие)", "Миграция"),
            "migration_registration_status": ("Статус миграционного учета", "Миграция"),
            "migration_purpose": ("Цель пребывания в РФ", "Миграция"),
            "evasion_date": ("Дата уклонения от выезда", "Миграция"),

            # ═══ АДМИНИСТРАТИВНАЯ ИСТОРИЯ ═══
            "offender_admin_history": ("Административная история", "История"),
            "offender_criminal_history": ("Судимость", "История"),
            "previous_admin_liability_date": ("Дата предыдущего админ. наказания", "История"),

            # ═══ ОБСТОЯТЕЛЬСТВА ═══
            "mitigating_circumstances": ("Смягчающие обстоятельства", "Обстоятельства"),
            "aggravating_circumstances": ("Отягчающие обстоятельства", "Обстоятельства"),

            # ═══ ДОПОЛНИТЕЛЬНАЯ ИНФОРМАЦИЯ ═══
            "offender_explanation": ("Объяснение правонарушителя", "Дополнительно"),
            "fabula_text": ("Фабула правонарушения", "Дополнительно"),
            "attachments": ("Приложения к протоколу", "Дополнительно"),
            "other_info": ("Дополнительная информация", "Дополнительно"),

            # ═══ РУКОВОДИТЕЛИ (для шаблонов) ═══
            "chief_position": ("Должность начальника ОП", "Руководители"),
            "chief_rank": ("Звание начальника ОП", "Руководители"),
            "chief_surname": ("Фамилия начальника ОП", "Руководители"),
            "chief_initials": ("Инициалы начальника ОП", "Руководители"),
            "police_chief_position": ("Должность начальника полиции", "Руководители"),
            "police_chief_rank": ("Звание начальника полиции", "Руководители"),
            "police_chief_surname": ("Фамилия начальника полиции", "Руководители"),
            "police_chief_initials": ("Инициалы начальника полиции", "Руководители"),
            "detention_chief_position": ("Должность начальника ЦВСИГ", "Руководители"),
            "detention_chief_rank": ("Звание начальника ЦВСИГ", "Руководители"),
            "detention_chief_surname": ("Фамилия начальника ЦВСИГ", "Руководители"),
            "detention_chief_initials": ("Инициалы начальника ЦВСИГ", "Руководители"),
        }

        # Группируем поля
        grouped_fields = {}
        for field_name, (label, group) in field_labels.items():
            if group not in grouped_fields:
                grouped_fields[group] = []
            grouped_fields[group].append((field_name, label))

        # Создаём список для Combobox
        field_choices = []
        field_map = {}
        for group_name in ["Протокол", "Личные данные", "Работа", "Документы", "Адреса", "Даты", "Процесс", "Миграция", "История", "Обстоятельства", "Дополнительно", "Руководители"]:
            if group_name in grouped_fields:
                field_choices.append(f"━━━ {group_name} ━━━")
                for field_name, label in sorted(grouped_fields[group_name], key=lambda x: x[1]):
                    display_label = f"  {label}"
                    field_choices.append(display_label)
                    field_map[display_label] = field_name

        # UI: Combobox + Кнопка
        inner_frame = ttk.Frame(placeholder_frame)
        inner_frame.pack(fill="x")

        ttk.Label(inner_frame, text="Выберите поле:").pack(side="left", padx=(0, 8))

        field_var = tk.StringVar()
        field_combo = ttk.Combobox(inner_frame, textvariable=field_var, values=field_choices, state="readonly", width=40)
        field_combo.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def insert_selected_field():
            selected = field_var.get()
            if selected in field_map:
                field_name = field_map[selected]
                text_widget.insert(tk.INSERT, f"{{{{{field_name}}}}}")
                text_widget.focus()
                text_widget.event_generate("<KeyRelease>")

        insert_btn = ttk.Button(inner_frame, text="Вставить", command=insert_selected_field, width=12)
        insert_btn.pack(side="left")

        # ===== ФУНКЦИИ =====
        templates_data = []

        def substitute_placeholders(template_text):
            """Подставляет значения из текущего дела в шаблон"""
            result = template_text
            # Заменяем все {{field_name}} на значения из self.field_vars
            pattern = r'\{\{(\w+)\}\}'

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

            messagebox.showinfo("Успех", f"Шаблон \"{name}\" создан")
            load_templates(article_filter_var.get())

        def on_delete_template():
            """Удалить выбранный шаблон"""
            selection = templates_listbox.curselection()
            if not selection:
                return

            idx = selection[0]
            template_id, name, _, _ = templates_data[idx]

            if messagebox.askyesno("Подтверждение", f"Удалить шаблон \"{name}\"?"):
                with conn() as c:
                    c.execute("DELETE FROM fabula_templates WHERE id=?", (template_id,))
                messagebox.showinfo("Успех", "Шаблон удалён")
                load_templates(article_filter_var.get())

        def on_edit_template():
            """Изменить выбранный шаблон"""
            selection = templates_listbox.curselection()
            if not selection:
                messagebox.showwarning("Предупреждение", "Выберите шаблон для редактирования")
                return

            idx = selection[0]
            template_id, name, _, _ = templates_data[idx]

            # Получаем текущий текст из редактора
            new_content = text_widget.get("1.0", "end-1c").strip()
            if not new_content:
                messagebox.showwarning("Предупреждение", "Введите текст шаблона")
                return

            # Обновляем в базе данных
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with conn() as c:
                c.execute(
                    "UPDATE fabula_templates SET content=?, updated_at=? WHERE id=?",
                    (new_content, now, template_id)
                )

            messagebox.showinfo("Успех", f"Шаблон \"{name}\" обновлён")
            load_templates(article_filter_var.get())

        # ===== СОЗДАНИЕ КНОПОК УПРАВЛЕНИЯ =====
        ttk.Button(left_btn_frame, text="Создать", command=on_create_template).pack(fill="x", pady=2)
        ttk.Button(left_btn_frame, text="Изменить", command=on_edit_template).pack(fill="x", pady=2)
        ttk.Button(left_btn_frame, text="Удалить", command=on_delete_template).pack(fill="x", pady=2)

        # ===== ПРИВЯЗКИ СОБЫТИЙ =====
        templates_listbox.bind("<<ListboxSelect>>", on_template_select)
        article_filter_cb.bind("<<ComboboxSelected>>", lambda e: load_templates(article_filter_var.get()))
        text_widget.bind("<KeyRelease>", lambda e: update_preview())

        # Кнопки внизу
        bottom_frame = ttk.Frame(win)
        bottom_frame.pack(fill="x", padx=10, pady=(0, 10))

        # Правая часть - основные кнопки
        right_bottom_frame = ttk.Frame(bottom_frame)
        right_bottom_frame.pack(side="right")

        ttk.Button(right_bottom_frame, text="Применить", command=on_apply).pack(side="right", padx=2)
        ttk.Button(right_bottom_frame, text="Отмена", command=win.destroy).pack(side="right", padx=2)

        # Загружаем шаблоны
        load_templates(current_article)


    def _focus_protocol_number(self):
        """Ctrl+F - фокус на поле № протокола"""
        try:
            # Найти виджет protocol_number в текущей вкладке
            for widget in self.winfo_children():
                if hasattr(widget, 'focus_set'):
                    widget.focus_set()
                    break
        except:
            pass

    def _open_explanation_hotkey(self):
        """Ctrl+E - открыть диалог объяснения"""
        if "offender_explanation" in self._widgets:
            self.open_explanation_dialog(self._widgets["offender_explanation"])

    def _handle_copy(self, event):
        """Обработчик Ctrl+C - копирование"""
        try:
            # Получаем виджет с фокусом
            focused = self.focus_get()
            if focused:
                focused.event_generate("<<Copy>>")
        except:
            pass

    def _handle_paste(self, event):
        """Обработчик Ctrl+V - вставка"""
        try:
            # Получаем виджет с фокусом
            focused = self.focus_get()
            if focused:
                focused.event_generate("<<Paste>>")
        except:
            pass

    def _handle_cut(self, event):
        """Обработчик Ctrl+X - вырезание"""
        try:
            # Получаем виджет с фокусом
            focused = self.focus_get()
            if focused:
                focused.event_generate("<<Cut>>")
        except:
            pass

    def _handle_select_all(self, event):
        """Обработчик Ctrl+A - выделить весь текст"""
        try:
            focused = self.focus_get()
            if focused:
                if isinstance(focused, tk.Text):
                    focused.tag_add("sel", "1.0", "end")
                    focused.see("1.0")
                else:
                    # Для Entry виджетов
                    focused.select_range(0, "end")
        except Exception as e:
            print(f"Ошибка в _handle_select_all: {e}")
            pass

    def _handle_keypress(self, event):
        """Универсальный обработчик клавиш для поддержки русской раскладки"""
        try:
            # Получаем код клавиши
            keycode = event.keycode
            
            # Коды клавиш C, V, X, A одинаковы в любой раскладке
            if keycode == 67:  # C
                self._handle_copy(event)
            elif keycode == 86:  # V  
                self._handle_paste(event)
            elif keycode == 88:  # X
                self._handle_cut(event)
            elif keycode == 65:  # A
                self._handle_select_all(event)
        except:
            pass

    def _handle_ctrl_backspace(self, event):
        """Обработчик Ctrl+Backspace - удаление слова"""
        try:
            focused = self.focus_get()
            if focused:
                if isinstance(focused, tk.Text):
                    self._handle_ctrl_backspace_text(focused)
                else:
                    self._handle_ctrl_backspace_entry(focused)
        except:
            pass

    def _handle_ctrl_backspace_entry(self, entry_widget):
        """Ctrl+Backspace для Entry виджета - удаляет слово с пробелом"""
        try:
            current_text = entry_widget.get()
            cursor_pos = entry_widget.index(tk.INSERT)
            
            # Найти начало слова
            word_start = cursor_pos
            while word_start > 0 and current_text[word_start - 1] not in ' \t\n':
                word_start -= 1
            
            # Удалить пробелы перед словом
            while word_start > 0 and current_text[word_start - 1] in ' \t':
                word_start -= 1
            
            # Удалить слово
            if word_start < cursor_pos:
                new_text = current_text[:word_start] + current_text[cursor_pos:]
                entry_widget.delete(0, tk.END)
                entry_widget.insert(0, new_text)
                entry_widget.icursor(word_start)
        except:
            pass

    def _handle_ctrl_backspace_text(self, text_widget):
        """Ctrl+Backspace для Text виджета - удаляет слово с пробелом"""
        try:
            cursor_pos = text_widget.index(tk.INSERT)
            line_start = text_widget.index(f"{cursor_pos} linestart")
            text_before_cursor = text_widget.get(line_start, cursor_pos)
            
            # Найти начало слова
            word_start = len(text_before_cursor)
            while word_start > 0 and text_before_cursor[word_start - 1] not in ' \t\n':
                word_start -= 1
            
            # Удалить пробелы перед словом
            while word_start > 0 and text_before_cursor[word_start - 1] in ' \t':
                word_start -= 1
            
            if word_start < len(text_before_cursor):
                # Вычислить позицию начала слова
                word_start_pos = f"{cursor_pos} - {len(text_before_cursor) - word_start} chars"
                text_widget.delete(word_start_pos, cursor_pos)
        except:
            pass

    def show_help(self):
        """Показать подробную справку по программе"""
        FAQDialog(self)

    def show_about(self):
        """Показать диалог О программе"""
        about_text = f"""АвтоПротокол v. 1.2

Система автоматизации документооборота
для административных правонарушений

Возможности программы:
• Автоматическое формирование протоколов по статьям
  18.8-3.1, 18.8-5, 18.10-2 КоАП РФ
• Генерация постановлений о назначении наказания
• Формирование актов задержания, ходатайств,
  квитанций и других процессуальных документов
• Управление базой данных правонарушителей
• Хранение данных о сотрудниках и руководителях
• Автоматический расчёт УИН
• Склонение ФИО по падежам
• Поиск и фильтрация дел

Разработчик:
Репин Дмитрий Романович

Контакты:
Telegram: @iamholm
Email: cloudrepin@gmail.com

💡 Нажмите кнопку "Справка" для подробной инструкции!

© 2025 АвтоПротокол. Все права защищены."""

        about_win = tk.Toplevel(self)
        about_win.title("О программе")
        about_win.geometry("500x600")
        about_win.resizable(False, False)
        about_win.transient(self)
        
        # Добавляем привязки клавиш для операций с буфером обмена
        add_clipboard_bindings(about_win)

        # Центрируем окно
        self.update_idletasks()
        about_win.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() // 2) - (about_win.winfo_width() // 2)
        y = self.winfo_y() + (self.winfo_height() // 2) - (about_win.winfo_height() // 2)
        about_win.geometry(f"+{x}+{y}")
        about_win.grab_set()

        # Текст
        text_frame = ttk.Frame(about_win, padding=20)
        text_frame.pack(fill="both", expand=True)

        about_label = ttk.Label(text_frame, text=about_text, justify="left", font=("Segoe UI", 9))
        about_label.pack(pady=10)

        # Кнопки внизу
        btn_frame = ttk.Frame(about_win, padding=(20, 0, 20, 20))
        btn_frame.pack(fill="x")
        ttk.Button(btn_frame, text="Справка", command=lambda: (about_win.destroy(), self.show_help())).pack(side="left", padx=(0, 6))
        ttk.Button(btn_frame, text="Плейсхолдеры", command=lambda: (about_win.destroy(), self.show_placeholders())).pack(side="left")
        ttk.Button(btn_frame, text="Закрыть", command=about_win.destroy).pack(side="right")

    def show_placeholders(self):
        """Показать справочник плейсхолдеров для шаблонов"""
        ph_win = tk.Toplevel(self)
        ph_win.title("Справочник плейсхолдеров")
        ph_win.geometry("675x750")
        ph_win.transient(self)
        
        # Добавляем привязки клавиш для операций с буфером обмена
        add_clipboard_bindings(ph_win)

        # Центрируем окно
        self.update_idletasks()
        ph_win.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() // 2) - (ph_win.winfo_width() // 2)
        y = self.winfo_y() + (self.winfo_height() // 2) - (ph_win.winfo_height() // 2)
        ph_win.geometry(f"+{x}+{y}")
        ph_win.grab_set()

        # Главный фрейм с прокруткой
        main_frame = ttk.Frame(ph_win)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        canvas = tk.Canvas(main_frame, bg="white")
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Справочник плейсхолдеров по категориям
        placeholders = {
            "ПРОТОКОЛ И ПРОЦЕСС": {
                "protocol_number": "Номер протокола",
                "uin": "УИН (уникальный идентификатор начисления)",
                "violation_date": "Дата правонарушения (ДД.ММ.ГГГГ)",
                "violation_time": "Время правонарушения (ЧЧ:ММ)",
                "offense_address": "Адрес правонарушения",
                "delivery_date": "Дата доставления (ДД.ММ.ГГГГ)",
                "delivery_time": "Время доставления (ЧЧ:ММ)",
                "detention_date": "Дата задержания (ДД.ММ.ГГГГ)",
                "detention_time": "Время задержания (ЧЧ:ММ)",
                "protocol_date": "Дата составления протокола (ДД.ММ.ГГГГ)",
                "protocol_time": "Время составления протокола (ЧЧ:ММ)",
                "protocol_acquaintance_date": "Дата ознакомления с протоколом (ДД.ММ.ГГГГ)",
                "protocol_acquaintance_time": "Время ознакомления с протоколом (ЧЧ:ММ)",
                "hearing_date": "Дата рассмотрения дела (ДД.ММ.ГГГГ)",
                "hearing_time": "Время рассмотрения дела (ЧЧ:ММ)",
                "penalty_decision_date": "Дата постановления (ДД.ММ.ГГГГ)",
                "penalty_decision_time": "Время постановления (ЧЧ:ММ)",
                "penalty_amount": "Сумма штрафа (руб.)",
            },
            "ПРАВОНАРУШИТЕЛЬ": {
                "offender_surname": "Фамилия (именительный падеж)",
                "offender_name": "Имя (именительный падеж)",
                "offender_patronymic": "Отчество (именительный падеж)",
                "offender_initials": "Инициалы (И.О.)",
                "offender_surname_gen": "Фамилия (родительный падеж)",
                "offender_name_gen": "Имя (родительный падеж)",
                "offender_patronymic_gen": "Отчество (родительный падеж)",
                "offender_surname_dat": "Фамилия (дательный падеж)",
                "offender_name_dat": "Имя (дательный падеж)",
                "offender_patronymic_dat": "Отчество (дательный падеж)",
                "offender_gender": "Пол (мужской/женский)",
                "offender_marital_status": "Семейное положение",
                "offender_birthdate": "Дата рождения (ДД.ММ.ГГГГ)",
                "offender_birthplace": "Место рождения",
                "offender_id_document": "Документ удостоверяющий личность (полная строка)",
                "offender_citizenship": "Гражданство",
                "offender_registration": "Адрес регистрации",
                "offender_residence": "Адрес фактического проживания",
                "offender_workplace": "Место работы (официально)",
                "offender_children": "Детей на иждивении",
                "offender_admin_history": "Административная ответственность",
                "offender_criminal_history": "Уголовная ответственность",
            },
            "МИГРАЦИЯ": {
                "arrival_date": "Дата прибытия в РФ (ДД.ММ.ГГГГ)",
                "arrival_checkpoint": "КПП въезда в РФ",
                "migration_registration_status": "Статус миграционного учёта (встал/не встал)",
                "migration_registration_address": "Адрес постановки на миграционный учёт",
                "migration_purpose": "Цель визита (частная/работа/туризм/учёба/транзит)",
                "evasion_date": "Дата уклонения от выезда (для 18.8-3.1)",
                "previous_admin_liability_date": "Дата предыдущей адм. ответственности (для 18.8-5)",
                "patent_type": "Патент (курьер/дворник/нет патента)",
                "work_patent_status": "Патент на работу (оформил/не оформил)",
            },
            "ТРУДОВАЯ ДЕЯТЕЛЬНОСТЬ (18.10-2)": {
                "offender_caught_workplace": "Место где задержан (для 18.10-2)",
                "offender_caught_job": "Должность по факту задержания (для 18.10-2)",
                "offender_stated_job": "Должность со слов правонарушителя (для 18.10-2)",
            },
            "ДОПОЛНИТЕЛЬНО": {
                "attachments": "Приложения к делу",
                "other_info": "Иные сведения",
                "offender_explanation": "Объяснение правонарушителя",
                "mitigating_circumstances": "Смягчающие обстоятельства",
                "aggravating_circumstances": "Отягчающие обстоятельства",
            },
            "СОТРУДНИКИ": {
                "employee_position": "Должность составителя",
                "employee_rank": "Звание составителя",
                "employee_surname": "Фамилия составителя",
                "employee_initials": "Инициалы составителя (И.О.)",
                "police_department": "Подразделение составителя",
                "employee_department": "Отдел составителя",
            },
            "РУКОВОДИТЕЛИ": {
                "police_chief_position": "Должность начальника ОП",
                "police_chief_rank": "Звание начальника ОП",
                "police_chief_surname": "Фамилия начальника ОП",
                "police_chief_initials": "Инициалы начальника ОП (И.О.)",
                "op_unit": "Отдел начальника ОП",
                "chief_position": "Должность начальника УМВД",
                "chief_rank": "Звание начальника УМВД",
                "chief_surname": "Фамилия начальника УМВД",
                "chief_initials": "Инициалы начальника УМВД (И.О.)",
                "umvd_unit": "Отдел начальника УМВД",
                "detention_chief_position": "Должность начальника ЦВСИГ",
                "detention_chief_rank": "Звание начальника ЦВСИГ",
                "detention_chief_surname": "Фамилия начальника ЦВСИГ",
                "detention_chief_initials": "Инициалы начальника ЦВСИГ (И.О.)",
                "cvsig_unit": "Отдел начальника ЦВСИГ",
            },
            "СТАТЬЯ И МЕСТО": {
                "penalty_article_number": "Номер статьи КоАП (18.8 / 18.10)",
                "penalty_article_part": "Часть статьи (3.1 / 5 / 2)",
                "penalty_decision_place_org": "Организация места вынесения постановления",
                "penalty_decision_place_address": "Адрес места вынесения постановления",
            },
        }

        # Отображение справочника
        row = 0
        for category, items in placeholders.items():
            # Заголовок категории
            cat_label = ttk.Label(scrollable_frame, text=category, font=("Segoe UI", 10, "bold"))
            cat_label.grid(row=row, column=0, columnspan=2, sticky="w", padx=10, pady=(15, 5))
            row += 1

            # Плейсхолдеры в категории
            for placeholder, description in items.items():
                # Entry для плейсхолдера (можно выделить и скопировать)
                ph_entry = tk.Entry(scrollable_frame, width=40, font=("Courier New", 9),
                                   relief="flat", readonlybackground="white")
                ph_entry.insert(0, placeholder)
                ph_entry.configure(state="readonly")
                ph_entry.grid(row=row, column=0, sticky="w", padx=(20, 10), pady=2)

                # Включаем стандартное контекстное меню для копирования
                def make_context_menu(entry):
                    menu = tk.Menu(entry, tearoff=0)
                    menu.add_command(label="Копировать", command=lambda: entry.event_generate("<<Copy>>"))
                    menu.add_command(label="Выделить всё", command=lambda: entry.select_range(0, tk.END))
                    return menu

                context_menu = make_context_menu(ph_entry)
                ph_entry.bind("<Button-3>", lambda e, m=context_menu: m.post(e.x_root, e.y_root))

                # Выделение всего текста при клике
                ph_entry.bind("<Button-1>", lambda e, entry=ph_entry: entry.select_range(0, tk.END))

                desc_label = ttk.Label(scrollable_frame, text=description, font=("Segoe UI", 9))
                desc_label.grid(row=row, column=1, sticky="w", padx=(10, 10), pady=2)
                row += 1

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Кнопка закрытия
        btn_frame = ttk.Frame(ph_win, padding=(10, 0, 10, 10))
        btn_frame.pack(fill="x")
        ttk.Button(btn_frame, text="Закрыть", command=ph_win.destroy).pack(side="right")

    # ----- карточка -----
    def new_case(self):
        for v in self.field_vars.values():
            v.set("")
        self.case_id = None
        art = self.article_key.get()
        self.field_vars["penalty_article_number"].set(ARTICLE_CFG[art]["article_number"])
        self.field_vars["penalty_article_part"].set(ARTICLE_CFG[art]["article_part"])
        self.field_vars["mitigating_circumstances"].set("признал вину")
        self.field_vars["aggravating_circumstances"].set("не установлено")
        self._restore_people_selection(fallback_to_state=True)

        # Сбрасываем запомненное ФИО при создании новой карточки
        self._last_inflected_fio = {"surname": "", "name": "", "patronymic": ""}

    def gather_context(self):
        ctx = {k: v.get().strip() for k, v in self.field_vars.items()}
        if not ctx.get("offender_initials"):
            ctx["offender_initials"] = compute_initials(ctx.get("offender_name", ""), ctx.get("offender_patronymic", ""))
        art = self.article_key.get()
        ctx["penalty_article_number"] = ARTICLE_CFG[art]["article_number"]
        ctx["penalty_article_part"] = ARTICLE_CFG[art]["article_part"]
        # платёжные реквизиты + УИН из номера протокола
        ctx.update(PAYMENT)
        ctx["uin"] = self.field_vars["uin"].get() or calc_uin_from_protocol(ctx.get("protocol_number", ""))
        iso = parse_ddmmyyyy_to_iso(ctx.get("protocol_date"))
        ctx["protocol_date_iso"] = iso or ""
        self.field_vars["protocol_date_iso"].set(ctx["protocol_date_iso"])
        # подставим орган и адрес составления постановления в зависимости от решения
        org = ""
        addr = ""
        if self.decision_type.get() == "deportation":
            idx = self.cb_umvd.current()
            if idx is not None and idx >= 0 and getattr(self, "_mgr_umvd", None):
                row = self._mgr_umvd[idx]
                org = (row[1] or "")   # department
                addr = (row[7] or "")   # address
        else:
            idx = self.cb_op.current()
            if idx is not None and idx >= 0 and getattr(self, "_mgr_op", None):
                row = self._mgr_op[idx]
                org = (row[1] or "")   # department
                addr = (row[7] or "")   # address

        ctx["penalty_decision_place_org"] = org
        ctx["penalty_decision_place_address"] = addr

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
        ctx.update(sign_officer)

        # готовые строки ФИО по падежам (если есть)
        for suf in ["gen", "dat", "acc", "ins", "pre"]:
            key = f"offender_fio_{suf}"
            var = self.field_vars.get(key)
            if var:
                ctx[key] = var.get()

        # Алиас для совместимости с шаблонами (violation_address = offense_address)
        ctx["violation_address"] = ctx.get("offense_address", "")

        # Добавляем данные о стране и категории для 18.10 ч.2
        if self._selected_country_data:
            ctx["country_id"] = self._selected_country_data[0]
            ctx["work_permit_category"] = self._selected_country_data[2]
        else:
            # Пытаемся определить из гражданства через БД
            citizenship = ctx.get("offender_citizenship", "").strip()
            if citizenship:
                country_info = get_country_by_display(citizenship)
                if country_info:
                    ctx["country_id"] = country_info[0]
                    ctx["work_permit_category"] = country_info[2]


        
        # Добавляем фабулу правонарушения
        ctx["fabula_text"] = self.field_vars.get("fabula_text", tk.StringVar()).get()

        return ctx

    def save_case(self):
        proto_number = self.field_vars["protocol_number"].get().strip()
        with conn() as c:
            cur = c.cursor()

            if self.case_id:
                ex = cur.execute("SELECT id FROM cases WHERE id=?", (self.case_id,)).fetchone()
                if not ex:
                    self.case_id = None

            if not self.case_id and proto_number:
                ex = cur.execute("SELECT id FROM cases WHERE protocol_number=?", (proto_number,)).fetchone()
                if ex:
                    existing_id = ex[0]
                    if not messagebox.askyesno(
                        "Карточка уже существует",
                        "Дело с таким номером протокола уже сохранено. Обновить его текущими данными?\n\n"
                        "Выберите «Нет», чтобы открыть сохранённую карточку без перезаписи."
                    ):
                        self.load_case(existing_id, show_info=False)
                        messagebox.showinfo("Открыто", f"Загружена карточка ID {existing_id}. Сохранение отменено.")
                        return
                    self.case_id = existing_id

            ctx = self.gather_context()
            now = datetime.datetime.now().isoformat(timespec="seconds")

            vals_all = [dbify(ctx.get(f, "")) for f in ALL_FIELDS]

            if self.case_id:
                sets = ["article_key=?", "updated_at=?", "protocol_date=?", "decision_type=?"]
                vals = [self.article_key.get(), now, dbify(ctx.get("protocol_date", "")), self.decision_type.get()]
                for f in ALL_FIELDS:
                    sets.append(f'"{f}"=?')
                vals.extend(vals_all)
                vals.append(self.case_id)
                cur.execute(f'UPDATE cases SET {", ".join(sets)} WHERE id=?', vals)
            else:
                col_list = ["article_key", "created_at", "updated_at", "protocol_number", "protocol_date", "decision_type"] + ALL_FIELDS
                val_list = [self.article_key.get(), now, now,
                            dbify(ctx.get("protocol_number", "")), dbify(ctx.get("protocol_date", "")),
                            self.decision_type.get()] + vals_all
                ph = ",".join(["?"] * len(col_list))
                cur.execute(f'INSERT INTO cases({",".join(col_list)}) VALUES({ph})', val_list)
                self.case_id = cur.lastrowid  # <-- ВАЖНО: lastrowid берём у КУРСОРА

        # messagebox.showinfo("Сохранено", f"Карточка сохранена (ID: {self.case_id})")

    def load_case(self, case_id: int, show_info: bool = True):
        # на всякий случай создадим StringVar под новые поля, если их ещё не было
        from config import INFLECT_FIELDS
        for k in INFLECT_FIELDS:
            if k not in self.field_vars:
                self.field_vars[k] = tk.StringVar()

        with conn() as c:
            row = c.execute(f"""
                SELECT id, article_key, decision_type, protocol_number, protocol_date, {",".join(ALL_FIELDS)}
                FROM cases WHERE id=?
            """, (case_id,)).fetchone()
        if not row:
            messagebox.showerror("Ошибка", "Карточка не найдена.")
            return
        self.case_id = row[0]
        self.article_key.set(row[1])
        self.decision_type.set(row[2] or "self_leave")
        self.rebuild_tabs()
        self.field_vars["protocol_number"].set(row[3] or "")
        self.field_vars["protocol_date"].set(row[4] or "")
        for key, val in zip(ALL_FIELDS, row[5:]):
            self.field_vars[key].set(val or "")

        self.sync_all_from_vars()
        self._restore_people_selection(fallback_to_state=False)

        self._update_uin()

        # Запоминаем загруженное ФИО как уже просклоненное
        self._last_inflected_fio = {
            "surname": self.field_vars["offender_surname"].get().strip(),
            "name": self.field_vars["offender_name"].get().strip(),
            "patronymic": self.field_vars["offender_patronymic"].get().strip()
        }

        if show_info:
            messagebox.showinfo("Открыто", f"Загружена карточка ID {self.case_id}")

    # ----- валидация / подсветка -----
    def _pretty_label(self, key):
        m = {
            "protocol_number": "№ протокола", "protocol_date": "Дата составления протокола", "protocol_time": "Время составления протокола",
            "violation_date": "Дата нарушения", "violation_time": "Время нарушения",
            "offense_address": "Адрес правонарушения",
            "delivery_date": "Дата доставления", "delivery_time": "Время доставления",
            "detention_date": "Дата задержания", "detention_time": "Время задержания",
            "protocol_acquaintance_date": "Дата ознакомления", "protocol_acquaintance_time": "Время ознакомления",
            "hearing_date": "Дата рассмотрения", "hearing_time": "Время рассмотрения",
            "penalty_decision_date": "Дата постановления", "penalty_decision_time": "Время постановления",
            "penalty_amount": "Штраф (руб.)",
            "offender_gender": "Пол", "offender_marital_status": "Семейное положение",
            "offender_surname": "Фамилия", "offender_name": "Имя", "offender_patronymic": "Отчество", "offender_initials": "Инициалы (авто)",
            "offender_surname_gen": "Фамилия (род.п.)", "offender_surname_dat": "Фамилия (дат.п.)",
            "offender_name_gen": "Имя (род.п.)", "offender_patronymic_gen": "Отчество (род.п.)",
            "offender_birthdate": "Дата рождения", "offender_birthplace": "Место рождения",
            "offender_id_document": "Документ, удост. личность",
            "offender_id_document_type": "Тип документа", "offender_id_document_series": "Серия документа",
            "offender_id_document_number": "Номер документа", "offender_id_document_issue_date": "Дата выдачи документа",
            "offender_id_document_issued_by": "Кем выдан документ",
            "offender_registration": "Место регистрации", "offender_residence": "Место жительства", "offender_citizenship": "Гражданство",
            "offender_workplace": "Место работы (официально)", "offender_jobtitle": "Должность (официальная)", "offender_children": "Детей на иждивении",
            "offender_admin_history": "Адм. ответственность", "offender_criminal_history": "Угол. ответственность",
            "arrival_date": "Дата прибытия в РФ", "arrival_checkpoint": "КПП въезда",
            "migration_registration_status": "Мигр. учёт — статус", "migration_registration_address": "Адрес миграционного учёта",
            "migration_purpose": "Цель въезда (по мигр. карте)", "evasion_date": "Дата уклонения от выезда",
            "offender_caught_workplace": "На кого работал (ООО \"Лента\")", "offender_caught_job": "Фактически работал (официант/курьер)", "offender_stated_job": "Со слов — кем работает",
            "patent_type": "Патент (курьер/дворник/нет патента)", "work_patent_status": "Патент на работу",
            "attachments": "Приложения", "other_info": "Иные сведения", "offender_explanation": "Объяснение правонарушителя",
            "mitigating_circumstances": "Смягчающие", "aggravating_circumstances": "Отягчающие",
            "petition_attachments": "Приложение к ходатайству",
            "previous_admin_liability_date": "Дата пред. привлечения (≤1 год)",
        }
        return m.get(key, key)

    def _set_bg(self, w, color):
        try:
            if isinstance(w, tuple):
                for e in w[1]:
                    e.configure(background=color)
            elif isinstance(w, tk.Text):
                w.configure(background=color)
            else:
                w.configure(background=color)
        except:
            pass

    def validate_required_and_highlight(self):
        art = self.article_key.get()
        req = [r for r in required_fields_for_article(art) if r in ALL_FIELDS and r not in IGNORE_REQUIRED]
        missing = []
        for w in self._widgets.values():
            self._set_bg(w, "white")
        for k in req:
            val = (self.field_vars.get(k).get().strip() if k in self.field_vars else "")
            if not val:
                missing.append(k)
                self._set_bg(self._widgets.get(k), "#ffecec")
        return missing

    # ----- генерация документов (кнопки) -----
    def _out_dir_and_context(self):
        # перед рендером попросим подтвердить склонения (если нужно)
        if not self.ensure_inflections():
            return None, None

        self._autofill_initials()
        missing = self.validate_required_and_highlight()
        if missing:
            nice = "\n".join("- " + self._pretty_label(k) for k in missing)
            if not messagebox.askyesno("Пустые обязательные поля",
                                       f"Не заполнены:\n\n{nice}\n\nПродолжить формирование файлов?"):
                return None, None

        # Проверяем, изменилось ли ФИО в загруженной карточке
        if self.case_id is not None:
            current_fio = {
                "surname": self.field_vars["offender_surname"].get().strip(),
                "name": self.field_vars["offender_name"].get().strip(),
                "patronymic": self.field_vars["offender_patronymic"].get().strip()
            }
            # Если ФИО изменилось - создаём новую карточку
            if (self._last_inflected_fio.get("surname") != current_fio["surname"] or
                self._last_inflected_fio.get("name") != current_fio["name"] or
                self._last_inflected_fio.get("patronymic") != current_fio["patronymic"]):
                # Сбрасываем ID чтобы создалась новая запись
                old_id = self.case_id
                self.case_id = None
                self.save_case()
                messagebox.showinfo("Новая карточка",
                                  f"ФИО изменилось.\nСоздана новая карточка ID {self.case_id}\n(старая карточка ID {old_id} сохранена)")
            else:
                self.save_case()
        else:
            self.save_case()
        ctx = self.gather_context()
        fio = " ".join([
            ctx.get("offender_surname", ""),
            ctx.get("offender_name", ""),
            ctx.get("offender_patronymic", "")
        ]).strip()

        birth = ctx.get("offender_birthdate", "") or "дата_не_указана"
        article = ctx.get("penalty_article_number", "") + "-" + ctx.get("penalty_article_part", "")

        folder = sanitize_filename(f"{fio} {birth} {article}")
        out_dir = OUT_ROOT / folder
        out_dir.mkdir(parents=True, exist_ok=True)

        return out_dir, ctx

    def _render_files(self, files, out_dir, ctx, title="Готово"):
        ok, miss, errs = [], [], []
        for fn in files:
            src = BASE_DIR / fn
            if not src.exists():
                miss.append(fn)
                continue
            try:
                render_docx(src, ctx, out_dir / fn)
                ok.append(fn)
            except Exception as e:
                errs.append(f"{fn}: {e}")
        msg = f"Сформировано: {len(ok)}\n" + "\n".join(f"- {x}" for x in ok)
        if miss:
            msg += "\n\nОтсутствуют шаблоны:\n" + "\n".join(f"- {m}" for m in miss)
        if errs:
            msg += "\n\nОшибки:\n" + "\n".join(f"- {e}" for e in errs)
        messagebox.showinfo(title, msg)

    def _render_html_receipt(self, out_dir, ctx):
        """Генерирует HTML квитанцию из шаблона"""
        template_path = BASE_DIR / "КВИТАНЦИЯ.html"
        if not template_path.exists():
            return

        try:
            # Читаем шаблон
            with open(template_path, 'r', encoding='utf-8') as f:
                template_content = f.read()

            # Заменяем переменные в стиле Jinja2 ({{ var }})
            import re
            def replace_var(match):
                var_name = match.group(1).strip()
                return str(ctx.get(var_name, ''))

            rendered = re.sub(r'\{\{\s*(\w+)\s*\}\}', replace_var, template_content)

            # Сохраняем результат
            output_path = out_dir / "КВИТАНЦИЯ.html"
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(rendered)

        except Exception as e:
            print(f"Ошибка генерации квитанции: {e}")

    def build_package(self):
        # Проверка перед печатью пакета
        fields = {k: v.get() for k, v in self.field_vars.items()}
        can_print, error_msg = can_print_package(self.article_key.get(), fields)
        if not can_print:
            messagebox.showerror("Невозможно напечатать пакет", error_msg)
            return

        out_dir, ctx = self._out_dir_and_context()
        if not out_dir:
            return
        arts = ARTICLE_CFG[self.article_key.get()]["files"]

        # Получаем текущую статью для специфичных файлов
        current_article = self.article_key.get()

        # Маппинг для статьи 18.10-2 -> 18.10 (без -2) для рапортов
        raport_article = "18.10" if current_article == "18.10-2" else current_article

        # Формируем имена файлов в зависимости от статьи
        raport_file = f"РАПОРТ О ВЫЯВЛЕНИИ {raport_article}.docx"
        protocol_ap_file = f"ПРОТОКОЛ АП {current_article}.docx"

        # постановление в зависимости от решения
        if self.decision_type.get() == "self_leave":
            dec = next((f for f in arts if "САМОВЫЕЗД" in f), None)
            # Для самовыезда генерируем: протокол АП, постановление, рапорт, объяснение, расписка русский язык
            files = [protocol_ap_file] + ([dec] if dec else []) + [
                raport_file,
                "ОБЪЯСНЕНИЕ.docx",
                "РАСПИСКА РУССКИЙ ЯЗЫК.docx",
                "ПРОТОКОЛ АЗ.docx",
                "КВИТАНЦИЯ.docx",
                "ОБЛОЖКА.docx",
            ]
        else:
            # Для выдворения - весь пакет
            dec = next((f for f in arts if "ВЫДВОРЕНИЕ" in f), None)
            files = [protocol_ap_file] + ([dec] if dec else []) + [
                raport_file,
                "ОБЪЯСНЕНИЕ.docx",
                "ХОДАТАЙСТВО.docx",
                "РАСПИСКА.docx",
                "РАПОРТ ЦВСИГ.docx",
                "РАСПИСКА НАЧАЛЬНИК.docx",
                "РАСПИСКА РУССКИЙ ЯЗЫК.docx",
                "ПРОТОКОЛ АЗ.docx",
                "КВИТАНЦИЯ.docx",
                "ОБЛОЖКА.docx",
            ]

        # Генерация файлов с выводом списка сгенерированных документов
        ok, miss, errs = [], [], []
        for fn in files:
            src = BASE_DIR / fn
            if not src.exists():
                miss.append(fn)
                continue
            try:
                render_docx(src, ctx, out_dir / fn)
                ok.append(fn)
            except Exception as e:
                errs.append(f"{fn}: {e}")

        # Показываем результат
        msg = f"Сформировано: {len(ok)}\n" + "\n".join(f"- {x}" for x in ok)
        if miss:
            msg += "\n\nОтсутствуют шаблоны:\n" + "\n".join(f"- {m}" for m in miss)
        if errs:
            msg += "\n\nОшибки:\n" + "\n".join(f"- {e}" for e in errs)
        messagebox.showinfo("Пакет сформирован", msg)

        # Открываем папку с документами
        import os
        import subprocess
        if os.name == 'nt':  # Windows
            os.startfile(out_dir)
        elif os.name == 'posix':  # macOS/Linux
            subprocess.run(['open' if sys.platform == 'darwin' else 'xdg-open', out_dir])

    def build_protocol_only(self):
        out_dir, ctx = self._out_dir_and_context()
        if not out_dir:
            return
        arts = ARTICLE_CFG[self.article_key.get()]["files"]
        proto = next((f for f in arts if "ПРОТОКОЛ" in f), None)
        self._render_files([proto] if proto else [], out_dir, ctx, "Протокол сформирован")

    def build_decision_only(self):
        out_dir, ctx = self._out_dir_and_context()
        if not out_dir:
            return
        arts = ARTICLE_CFG[self.article_key.get()]["files"]
        if self.decision_type.get() == "self_leave":
            dec = next((f for f in arts if "САМОВЫЕЗД" in f), None)
        else:
            dec = next((f for f in arts if "ВЫДВОРЕНИЕ" in f), None)
        self._render_files([dec] if dec else [], out_dir, ctx, "Постановление сформировано")

    def build_common_only(self):
        out_dir, ctx = self._out_dir_and_context()
        if not out_dir:
            return
        self._render_files(COMMON_FILES, out_dir, ctx, "Прочие документы сформированы")


# ---- запуск ----
if __name__ == "__main__":
    # Инициализация базы данных
    init_db()

    # Проверка наличия шаблонов
    missing = []
    for k, cfg in ARTICLE_CFG.items():
        for f in cfg["files"]:
            if not (BASE_DIR / f).exists():
                missing.append(f)

    # Проверка специфичных для статьи файлов
    for article_key in ARTICLE_CFG.keys():
        # Маппинг для статьи 18.10-2 -> 18.10 (без -2) для рапортов
        raport_article = "18.10" if article_key == "18.10-2" else article_key

        raport_file = f"РАПОРТ О ВЫЯВЛЕНИИ {raport_article}.docx"
        protocol_ap_file = f"ПРОТОКОЛ АП {article_key}.docx"
        if not (BASE_DIR / raport_file).exists():
            missing.append(raport_file)
        if not (BASE_DIR / protocol_ap_file).exists():
            missing.append(protocol_ap_file)

    # Проверка общих файлов
    general_files = [
        "ОБЪЯСНЕНИЕ.docx",
        "ХОДАТАЙСТВО.docx",
        "РАСПИСКА.docx",
        "РАПОРТ ЦВСИГ.docx",
        "РАСПИСКА НАЧАЛЬНИК.docx",
        "РАСПИСКА РУССКИЙ ЯЗЫК.docx",
    ]
    for f in general_files:
        if not (BASE_DIR / f).exists():
            missing.append(f)

    if missing:
        print("ВНИМАНИЕ: не найдены шаблоны:\n - " + "\n".join(set(missing)))

    app = App()
    app.mainloop()
