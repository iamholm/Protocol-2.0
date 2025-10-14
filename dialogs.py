# dialogs.py
# -*- coding: utf-8 -*-
"""
Диалоговые окна приложения
"""
import tkinter as tk
from tkinter import ttk, messagebox
from config import CASES_FULL, CASES_VISIBLE
from database import conn
from utils import parse_ddmmyyyy_to_iso, normalize_person_field, suggest_fio_cases, _preserve_caps


# ==================== ПОИСК ДЕЛ ====================

class SearchDialog(tk.Toplevel):
    """Диалог поиска дел по различным критериям"""
    def __init__(self, master, on_open):
        super().__init__(master)
        self.on_open = on_open
        self.title("Поиск дел")
        self.geometry("820x420")
        self.transient(master)
        # Центрируем окно
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() // 2) - (self.winfo_width() // 2)
        y = master.winfo_y() + (master.winfo_height() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

        # Панель фильтров
        f = ttk.Frame(self, padding=8)
        f.pack(fill="x")
        self.v_surname = tk.StringVar()

        # Живая фильтрация по фамилии
        self.v_surname.trace_add("write", lambda *_: self.refresh())

        ttk.Label(f, text="Фамилия").grid(row=0, column=0, sticky="w", padx=(0, 6))
        surname_entry = ttk.Entry(f, textvariable=self.v_surname, width=30)
        surname_entry.grid(row=0, column=1, sticky="w", padx=6)
        surname_entry.focus_set()

        # Таблица результатов
        cols = ("id", "protocol_number", "protocol_date", "article_key", "offender", "updated_at")
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        self.tree.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        for k, w in [("id", 60), ("protocol_number", 130), ("protocol_date", 100),
                     ("article_key", 90), ("offender", 260), ("updated_at", 140)]:
            self.tree.heading(k, text=k if k != "offender" else "Правонарушитель")
            self.tree.column(k, width=w, anchor=("center" if k in {"id"} else "w"))
        self.tree.bind("<Double-1>", self._open)
        self.refresh()

    def _open(self, _):
        sel = self.tree.selection()
        if not sel:
            return
        case_id = int(self.tree.item(sel[0], "values")[0])
        self.on_open(case_id)
        self.destroy()

    def refresh(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        q = "SELECT id, protocol_number, protocol_date, article_key, offender_surname, offender_name, offender_patronymic, updated_at FROM cases ORDER BY updated_at DESC LIMIT 300"

        with conn() as c:
            for row in c.execute(q):
                _id, pnum, pdate, art, s, n, p, upd = row

                # Фильтрация на стороне Python (регистронезависимо для кириллицы)
                search_term = self.v_surname.get().strip()
                if search_term:
                    if not (s and s.lower().startswith(search_term.lower())):
                        continue

                fio = " ".join(x for x in [s, n, p] if x)
                self.tree.insert("", "end", values=(_id, pnum or "", pdate or "", art or "", fio, upd or ""))


# ==================== ДОКУМЕНТ, УДОСТОВЕРЯЮЩИЙ ЛИЧНОСТЬ ====================

class DocIDDialog(tk.Toplevel):
    """Диалог ввода данных документа, удостоверяющего личность"""
    TYPES = [
        "паспорт иностранного гражданина",
        "иностранный паспорт",
        "паспорт",
        "вид на жительство",
        "водительское удостоверение",
        "справка об установлении личности",
    ]

    def __init__(self, master, on_insert):
        super().__init__(master)
        self.on_insert = on_insert
        self.title("Документ, удостоверяющий личность")
        self.geometry("520x260")
        self.transient(master)
        self.vars = {k: tk.StringVar() for k in ["type", "series", "number", "issue_date", "issuer"]}
        self.vars["type"].set(self.TYPES[0])
        frm = ttk.Frame(self, padding=10)
        frm.pack(fill="both", expand=True)
        ttk.Label(frm, text="Вид документа").grid(row=0, column=0, sticky="w")
        ttk.Combobox(frm, textvariable=self.vars["type"], values=self.TYPES, state="readonly", width=34).grid(row=0, column=1, sticky="we", padx=6, pady=4)
        ttk.Label(frm, text="Серия").grid(row=1, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.vars["series"], width=20).grid(row=1, column=1, sticky="w", padx=6, pady=4)
        ttk.Label(frm, text="Номер").grid(row=2, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.vars["number"], width=20).grid(row=2, column=1, sticky="w", padx=6, pady=4)
        ttk.Label(frm, text="Дата выдачи (ДД.ММ.ГГГГ)").grid(row=3, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.vars["issue_date"], width=20).grid(row=3, column=1, sticky="w", padx=6, pady=4)
        ttk.Label(frm, text="Кем выдан").grid(row=4, column=0, sticky="w")
        ttk.Entry(frm, textvariable=self.vars["issuer"], width=40).grid(row=4, column=1, sticky="we", padx=6, pady=4)
        btns = ttk.Frame(frm)
        btns.grid(row=5, column=0, columnspan=2, pady=(10, 0))
        ttk.Button(btns, text="Вставить в поле", command=self.insert).pack(side="left", padx=6)
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="left")

        # Центрируем окно после создания всех виджетов
        master.update_idletasks()
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() // 2) - (self.winfo_width() // 2)
        y = master.winfo_y() + (master.winfo_height() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")
        self.grab_set()

    def insert(self):
        t = self.vars["type"].get().strip()
        s = self.vars["series"].get().strip()
        n = self.vars["number"].get().strip()
        d = self.vars["issue_date"].get().strip()
        i = self.vars["issuer"].get().strip()
        parts = [t]
        tail = []
        if s:
            tail.append("серия " + s)
        if n:
            tail.append("№ " + n)
        if i:
            tail.append("выдан " + i)
        if d:
            tail.append("дата выдачи " + d)
        if tail:
            parts.append(": " + ", ".join(tail))
        self.on_insert(" ".join(parts).strip())
        self.destroy()


# ==================== ОБЪЯСНЕНИЕ ПРАВОНАРУШИТЕЛЯ ====================

class ExplanationDialog(tk.Toplevel):
    """Диалог для генерации и редактирования объяснения правонарушителя"""
    def __init__(self, master, context_getter, on_apply):
        super().__init__(master)
        self.context_getter = context_getter
        self.on_apply = on_apply
        self.title("Объяснение правонарушителя")
        self.geometry("780x440")
        self.transient(master)
        # Центрируем окно
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() // 2) - (self.winfo_width() // 2)
        y = master.winfo_y() + (master.winfo_height() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")
        frm = ttk.Frame(self, padding=10)
        frm.pack(fill="both", expand=True)
        self.txt = tk.Text(frm, wrap="word")
        self.txt.pack(fill="both", expand=True)
        bar = ttk.Frame(frm)
        bar.pack(fill="x", pady=(10, 0))
        ttk.Button(bar, text="Сформировать (черновик)", command=self.generate).pack(side="left")
        ttk.Button(bar, text="Перенести в карточку", command=self.apply).pack(side="right")
        ttk.Button(bar, text="Закрыть", command=self.destroy).pack(side="right", padx=6)

    def generate(self):
        ctx = self.context_getter()
        fio = " ".join([ctx.get("offender_surname", ""), ctx.get("offender_name", ""), ctx.get("offender_patronymic", "")]).strip()
        born = ctx.get("offender_birthdate", "")
        place = ctx.get("offender_birthplace", "")
        text = (f"Я, {fio}, {('дата рождения ' + born) if born else ''}"
                f"{(', место рождения ' + place) if place else ''}, поясняю: "
                f"факт правонарушения мне понятен, с протоколом ознакомлен(а). "
                f"Замечания и дополнения изложены. От дачи показаний не отказываюсь.").strip()
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", text)

    def apply(self):
        self.on_apply(self.txt.get("1.0", "end-1c"))
        self.destroy()


# ==================== ПОДТВЕРЖДЕНИЕ СКЛОНЕНИЙ ФИО ====================

class InflectConfirmDialog(tk.Toplevel):
    """
    Подтверждение склонений ФИО в одном окне-таблице:
    слева падеж + вопрос, далее 3 колонки: Фамилия / Имя / Отчество.
    По умолчанию поля read-only; кнопкой «Редактировать» их можно править.
    """
    def __init__(self, master, base_fio: dict, current: dict, on_ok):
        super().__init__(master)
        self.title("Проверка склонений ФИО")
        self.geometry("820x320")
        self.transient(master)
        self.resizable(True, True)
        self.on_ok = on_ok
        self.vars = {}  # key -> StringVar
        self._editable = False
        self._base_fio = base_fio  # Сохраняем для использования в _accept

        # Шапка с исходными данными
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text=f"Фамилия: {base_fio['surname']}    Имя: {base_fio['name']}    Отчество: {base_fio['patr']}    Пол: {base_fio.get('gender','')}").pack(anchor="w")

        # Таблица
        body = ttk.Frame(self, padding=(8, 4))
        body.pack(fill="both", expand=True)
        grid = ttk.Frame(body)
        grid.pack(fill="both", expand=True)

        # Заголовок колонок
        ttk.Label(grid, text="Падеж / Вопрос").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=(0, 6))
        ttk.Label(grid, text="Фамилия").grid(row=0, column=1, sticky="w", padx=4, pady=(0, 6))
        ttk.Label(grid, text="Имя").grid(row=0, column=2, sticky="w", padx=4, pady=(0, 6))
        ttk.Label(grid, text="Отчество").grid(row=0, column=3, sticky="w", padx=4, pady=(0, 6))

        # Значения для всех падежей
        self._entries = []  # для смены state
        row = 1
        for gram, suf, title, question in CASES_VISIBLE:
            # подпись падежа
            ttk.Label(grid, text=f"{title} — {question}").grid(row=row, column=0, sticky="w", padx=(0, 8), pady=3)

            # 3 поля — фамилия / имя / отчество
            for col, part in enumerate(["surname", "name", "patronymic"], start=1):
                key = f"offender_{part}_{suf}"
                var = tk.StringVar()
                # берём сохранённое значение или автоподсказку
                base_src = base_fio["surname" if "surname" in key else ("name" if "name" in key else "patr")]
                val = (current.get(key) or "").strip()
                if val:
                    # подтянем регистр под исходную часть ФИО
                    val = _preserve_caps(base_src, val)
                var.set(val)
                self.vars[key] = var
                e = ttk.Entry(grid, textvariable=var, width=26)
                e.grid(row=row, column=col, sticky="we", padx=4, pady=3)
                self._entries.append((key, e, gram))
            row += 1

        # кнопки
        btns = ttk.Frame(self, padding=(8, 6))
        btns.pack(fill="x")
        self.btn_edit = ttk.Button(btns, text="Редактировать", command=self._toggle_edit)
        self.btn_edit.pack(side="left")
        ttk.Button(btns, text="Обновить из морфологии", command=lambda: self._auto_fill(base_fio)).pack(side="left", padx=6)
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="ОК", command=self._accept).pack(side="right", padx=6)

        # Изначально — заполняем автоматически, если пусто
        if not any(self.vars[k].get().strip() for k in self.vars if not k.endswith("_nom")):
            self._auto_fill(base_fio)

        # По умолчанию — read-only; именительный всегда read-only
        self._apply_entry_state(editable=False)

        # горячие клавиши
        self.bind("<Control-e>", lambda e: self._toggle_edit())
        self.bind("<Return>", lambda e: self._accept())

    def _apply_entry_state(self, editable: bool):
        self._editable = editable
        for key, e, gram in self._entries:
            state = "normal" if (editable and gram != "nomn") else "readonly"
            try:
                e.configure(state=state)
            except tk.TclError:
                pass
        self.btn_edit.configure(text=("Заблокировать" if editable else "Редактировать"))

    def _toggle_edit(self):
        self._apply_entry_state(not self._editable)

    def _auto_fill(self, base_fio):
        # автозаполнение всех падежей (кроме именительного) подсказками
        sugg = suggest_fio_cases(base_fio["surname"], base_fio["name"], base_fio["patr"], base_fio.get("gender"))
        for k, var in self.vars.items():
            if k.endswith("_nom"):
                continue
            if not var.get().strip():
                var.set(sugg.get(k, var.get()))

    def _accept(self):
        res = {k: v.get().strip() for k, v in self.vars.items()}

        # Автозаполняем скрытые падежи (творительный и предложный)
        # чтобы они всё равно попали в базу данных
        base_fio = {
            "surname": self.vars.get("offender_surname_nom", tk.StringVar()).get().strip(),
            "name": self.vars.get("offender_name_nom", tk.StringVar()).get().strip(),
            "patr": self.vars.get("offender_patronymic_nom", tk.StringVar()).get().strip(),
            "gender": ""  # пол уже в base_fio из __init__
        }
        # Используем родительский base_fio если он есть
        if hasattr(self, '_base_fio'):
            base_fio = self._base_fio

        sugg = suggest_fio_cases(base_fio.get("surname", ""), base_fio.get("name", ""),
                                 base_fio.get("patr", ""), base_fio.get("gender", ""))

        # Добавляем творительный и предложный падежи
        for suf in ["ins", "pre"]:
            for part in ["surname", "name", "patronymic"]:
                key = f"offender_{part}_{suf}"
                if key not in res or not res[key]:
                    res[key] = sugg.get(key, "")

        self.on_ok(res)
        self.destroy()


# ==================== FAQ И СПРАВКА ====================

class FAQDialog(tk.Toplevel):
    """Диалог с подробной справкой по работе с программой"""
    def __init__(self, master):
        super().__init__(master)
        self.title("Справка по работе с программой")
        self.geometry("1000x700")
        self.transient(master)

        # Центрируем окно
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() // 2) - (self.winfo_width() // 2)
        y = master.winfo_y() + (master.winfo_height() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

        # Создаем вкладки для разных разделов справки
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # Вкладка 1: Начало работы
        tab1 = ttk.Frame(notebook)
        notebook.add(tab1, text="Начало работы")
        self._create_getting_started_tab(tab1)

        # Вкладка 2: Горячие клавиши
        tab2 = ttk.Frame(notebook)
        notebook.add(tab2, text="Горячие клавиши")
        self._create_hotkeys_tab(tab2)

        # Вкладка 3: Работа с делами
        tab3 = ttk.Frame(notebook)
        notebook.add(tab3, text="Работа с делами")
        self._create_cases_tab(tab3)

        # Вкладка 4: Сотрудники
        tab4 = ttk.Frame(notebook)
        notebook.add(tab4, text="Сотрудники")
        self._create_employees_tab(tab4)

        # Вкладка 5: Генерация документов
        tab5 = ttk.Frame(notebook)
        notebook.add(tab5, text="Документы")
        self._create_documents_tab(tab5)

        # Вкладка 6: Частые вопросы
        tab6 = ttk.Frame(notebook)
        notebook.add(tab6, text="Частые вопросы")
        self._create_faq_tab(tab6)

        # Кнопка закрытия
        ttk.Button(self, text="Закрыть", command=self.destroy).pack(pady=10)

    def _create_text_widget(self, parent):
        """Создает текстовый виджет с прокруткой"""
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        scrollbar = ttk.Scrollbar(frame)
        scrollbar.pack(side="right", fill="y")

        text = tk.Text(frame, wrap="word", yscrollcommand=scrollbar.set, font=("Segoe UI", 10))
        text.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=text.yview)

        return text

    def _create_getting_started_tab(self, parent):
        text = self._create_text_widget(parent)
        content = """
НАЧАЛО РАБОТЫ С ПРОГРАММОЙ


ЧТО ДЕЛАЕТ ЭТА ПРОГРАММА?

АвтоПротокол - это система автоматизации создания документов по административным
правонарушениям. Программа помогает:

  • Заполнять карточки дел с данными правонарушителя
  • Автоматически склонять ФИО во всех падежах
  • Генерировать полный пакет документов одним нажатием
  • Создавать квитанции со штрих-кодами для оплаты штрафов
  • Вести базу данных сотрудников и руководителей
  • Быстро находить и загружать старые дела


ПЕРВЫЕ ШАГИ

1. ДОБАВЬТЕ СОТРУДНИКОВ
   Меню → Сотрудники → вкладки "Составители", "Начальник ОП", "Начальник УМВД"
   Заполните данные хотя бы одного составителя и руководителей.

2. СОЗДАЙТЕ НОВОЕ ДЕЛО
   Нажмите "Новое дело" (или Ctrl+N)
   Все поля очистятся для ввода новых данных.

3. ЗАПОЛНИТЕ ОСНОВНЫЕ ДАННЫЕ
   • Номер протокола (обязательно!)
   • Дата и время составления
   • Статья КоАП (выберите из списка)
   • ФИО правонарушителя

4. ПРОВЕРЬТЕ СКЛОНЕНИЯ ФИО
   После заполнения ФИО нажмите "Печать пакета"
   Программа покажет окно с автоматическими склонениями
   Проверьте правильность и нажмите ОК

5. СГЕНЕРИРУЙТЕ ДОКУМЕНТЫ
   После подтверждения склонений программа создаст все документы
   Они сохранятся в папке с номером протокола


ПОЛЕЗНЫЕ СОВЕТЫ

  • Используйте Ctrl+S для быстрого сохранения
  • Нажмите Ctrl+F для поиска старых дел
  • Серые подсказки справа от полей показывают примеры данных
  • Красная звёздочка (*) означает обязательное поле
  • УИН рассчитывается автоматически из номера протокола
"""
        text.insert("1.0", content)
        text.config(state="disabled")

    def _create_hotkeys_tab(self, parent):
        text = self._create_text_widget(parent)
        content = """
ГОРЯЧИЕ КЛАВИШИ


ОСНОВНЫЕ КОМАНДЫ

  F1        —  Открыть эту справку
                Всегда доступна для быстрого доступа к помощи

  Ctrl + N  —  Создать новое дело
                Очищает все поля и готовит программу к вводу нового дела

  Ctrl + S  —  Сохранить текущее дело
                Записывает все данные в базу данных

  Ctrl + F  —  Найти дело
                Открывает окно поиска по фамилии правонарушителя

  Ctrl + P  —  Печать пакета документов
                Генерирует все документы для текущего дела

  Ctrl + E  —  Объяснение правонарушителя
                Открывает редактор объяснений с автозаполнением


НАВИГАЦИЯ ПО ПОЛЯМ

  Enter     —  Переход к следующему полю
                Работает во всех текстовых полях для быстрого ввода

  Tab       —  Стандартный переход между элементами

  Shift+Tab —  Переход к предыдущему элементу


В ДИАЛОГОВЫХ ОКНАХ

  Enter     —  Подтвердить / ОК
                (в окне склонений ФИО, поиска дел и др.)

  Escape    —  Закрыть / Отмена

  Ctrl + E  —  Редактировать склонения
                (только в окне подтверждения склонений ФИО)


СОВЕТ: Используйте горячие клавиши для ускорения работы!
       После небольшой практики вы сможете создавать дела в 2-3 раза быстрее.
"""
        text.insert("1.0", content)
        text.config(state="disabled")

    def _create_cases_tab(self, parent):
        text = self._create_text_widget(parent)
        content = """
РАБОТА С ДЕЛАМИ


СОЗДАНИЕ НОВОГО ДЕЛА

1. Нажмите "Новое дело" или Ctrl+N
2. Заполните обязательные поля (помечены красной звёздочкой *)
3. Нажмите Ctrl+S для сохранения


ПОИСК СУЩЕСТВУЮЩИХ ДЕЛ

1. Нажмите "Найти дело" или Ctrl+F
2. Начните вводить фамилию в поле поиска
3. Список дел фильтруется автоматически по мере ввода
4. Дважды кликните на нужное дело для загрузки


КОПИРОВАНИЕ ДАННЫХ

  • Кнопка "Копировать в объяснение" переносит ФИО и другие данные
  • При копировании сотрудников автоматически добавляется номер к фамилии


ИЗМЕНЕНИЕ ФИО В СУЩЕСТВУЮЩЕМ ДЕЛЕ

ВАЖНО: Если вы загрузили дело и изменили ФИО правонарушителя:

  • Программа заметит изменение при генерации документов
  • Старые склонения будут удалены
  • Вам предложат ввести новые склонения
  • Программа создаст НОВОЕ дело (старое останется без изменений)

  Это сделано для безопасности: старые дела всегда сохраняются!


АВТОСОХРАНЕНИЕ

Программа НЕ сохраняет автоматически. Обязательно нажимайте Ctrl+S!
При переключении между делами несохранённые данные будут потеряны.


ОБЯЗАТЕЛЬНЫЕ ПОЛЯ ДЛЯ РАЗНЫХ СТАТЕЙ

Набор обязательных полей зависит от выбранной статьи КоАП:

  18.8-3.1  —  Самовольное оставление места пребывания
  18.8-5    —  Нарушение миграционного учёта
  18.10     —  Нарушение правил привлечения к труду
  18.15-1   —  Административное выдворение

Программа подскажет, если что-то не заполнено.
"""
        text.insert("1.0", content)
        text.config(state="disabled")

    def _create_employees_tab(self, parent):
        text = self._create_text_widget(parent)
        content = """
УПРАВЛЕНИЕ СОТРУДНИКАМИ


ТИПЫ ПЕРСОНАЛА

В программе хранятся 4 категории:

1. СОСТАВИТЕЛИ ПРОТОКОЛА
   Сотрудники, которые заполняют и подписывают протоколы

2. НАЧАЛЬНИК ОТДЕЛА ПОЛИЦИИ (ОП)
   Подписывает определения и постановления

3. НАЧАЛЬНИК УМВД
   Утверждает решения по делам

4. НАЧАЛЬНИК ЦВСИГ
   Для дел, связанных с выдворением


ДОБАВЛЕНИЕ СОТРУДНИКА

1. Меню → Сотрудники
2. Выберите нужную вкладку (Составители / Начальник ОП / и т.д.)
3. Нажмите "Добавить"
4. Заполните поля:
   • Подразделение (УМВД России по ... району)
   • Отдел (номер отдела полиции)
   • Должность (например: "Ст. УУП ГУУП 15 отдела полиции")
   • Звание (например: "майор полиции")
   • Фамилия
   • Инициалы в формате "И.О." (например: "Д.Р.")

   СПРАВА от каждого поля показаны примеры для ввода

5. Нажмите "Сохранить"


РЕДАКТИРОВАНИЕ

1. Выберите запись в списке
2. Нажмите "Изменить"
3. Внесите изменения
4. Нажмите "Сохранить"


КОПИРОВАНИЕ СОТРУДНИКА

Если нужно добавить похожего сотрудника (из того же отдела):

1. Выберите существующую запись
2. Нажмите "Копировать"
3. К фамилии автоматически добавится номер (Иванов → Иванов 2)
4. Откроется окно редактирования - исправьте данные
5. Сохраните

СОВЕТ: Нумерация работает умно: Иванов → Иванов 2 → Иванов 3 и т.д.


УДАЛЕНИЕ

ВАЖНО: Нельзя удалить сотрудника, если он привязан к существующим делам!

Если нужно удалить:
1. Сначала переназначьте все дела на другого сотрудника
2. Потом удаляйте старую запись


ОБНОВЛЕНИЕ СПИСКОВ

После изменений в справочнике сотрудников нажмите "Обновить"
или просто закройте окно - списки обновятся автоматически.
"""
        text.insert("1.0", content)
        text.config(state="disabled")

    def _create_documents_tab(self, parent):
        text = self._create_text_widget(parent)
        content = """
ГЕНЕРАЦИЯ ДОКУМЕНТОВ


КАКИЕ ДОКУМЕНТЫ СОЗДАЮТСЯ?

Программа автоматически генерирует полный пакет документов:

1. ПРОТОКОЛ об административном правонарушении
2. ОБЪЯСНЕНИЕ правонарушителя
3. КВИТАНЦИЯ на оплату штрафа (со штрих-кодом!)
4. ПОСТАНОВЛЕНИЕ о назначении наказания
5. ХОДАТАЙСТВО (если требуется)
6. ОПРЕДЕЛЕНИЯ (в зависимости от статьи)
7. РАПОРТЫ ЦВСИГ (для дел о выдворении)
8. РАСПИСКИ для подписей

Набор документов зависит от выбранной статьи КоАП.


КАК СГЕНЕРИРОВАТЬ ДОКУМЕНТЫ?

1. Заполните все обязательные поля (помечены *)
2. Нажмите "Печать пакета" или Ctrl+P
3. Проверьте склонения ФИО в появившемся окне:

   В окне показаны 4 падежа:
      • Именительный (кто?)     —  Иванов Иван Иванович
      • Родительный (кого?)     —  Иванова Ивана Ивановича
      • Дательный (кому?)       —  Иванову Ивану Ивановичу
      • Винительный (кого?)     —  Иванова Ивана Ивановича

   Творительный и предложный падежи генерируются автоматически

   Если склонение неправильное:
      • Нажмите "Редактировать" или Ctrl+E
      • Исправьте нужные поля
      • Нажмите "Заблокировать" для защиты от случайных изменений

   Кнопка "Обновить из морфологии" пересоздаст все склонения

4. Нажмите "ОК" - документы создадутся в папке output/


ГДЕ ХРАНЯТСЯ ДОКУМЕНТЫ?

Все документы сохраняются в папке:
  output/[номер_протокола]/

Например: output/18.8-3.1_001234/

Внутри папки:
  • ПРОТОКОЛ АП 18.8-3.1.docx
  • КВИТАНЦИЯ.docx
  • ПОСТАНОВЛЕНИЕ 18.8-3.1 САМОВЫЕЗД.docx
  • И другие документы в зависимости от статьи


КВИТАНЦИЯ СО ШТРИХ-КОДОМ

Программа автоматически генерирует QR-код для оплаты по стандарту
Банка России (ГОСТ Р 56042-2014).

Правонарушитель может отсканировать код в банковском приложении
и оплатить штраф без ручного ввода реквизитов!

В QR-коде зашиты:
  • Реквизиты получателя (ГУ МВД России)
  • Сумма штрафа
  • Назначение платежа
  • УИН (уникальный идентификатор)
  • Данные плательщика


ВАЖНЫЕ МОМЕНТЫ

• УИН рассчитывается автоматически из номера протокола
• Если изменить номер протокола - УИН обновится сам
• При изменении ФИО в старом деле создаётся НОВОЕ дело
• Шаблоны документов находятся в папке templates/
• Не изменяйте плейсхолдеры в шаблонах ({{поле_данных}})!


СПРАВКА ПО ПЛЕЙСХОЛДЕРАМ

Кнопка "Плейсхолдеры" показывает полный список полей,
которые можно использовать в шаблонах документов.
"""
        text.insert("1.0", content)
        text.config(state="disabled")

    def _create_faq_tab(self, parent):
        text = self._create_text_widget(parent)
        content = """
ЧАСТЫЕ ВОПРОСЫ


Программа перестала запускаться

   В программе установлен срок действия для защиты от устаревания.
   Обратитесь к разработчику для получения новой версии:

   Репин Дмитрий Романович
   Telegram: @iamholm
   Email: cloudrepin@gmail.com


Склонения ФИО определились неправильно

   1. При появлении окна склонений нажмите "Редактировать" (Ctrl+E)
   2. Исправьте неправильные формы вручную
   3. Нажмите "Заблокировать" чтобы случайно не изменить
   4. Нажмите "ОК"

   Программа запомнит исправленные склонения для этого человека.


Не могу удалить сотрудника

   Это защита от случайного удаления!

   Сотрудника нельзя удалить, если он привязан к существующим делам.
   Сначала откройте дела и назначьте другого сотрудника, потом удаляйте.


Изменил ФИО в деле, но создалось новое дело

   Это правильное поведение программы!

   Когда вы меняете ФИО в существующем деле, программа НЕ перезаписывает
   старое дело, а создаёт новое. Так вы не потеряете старые данные.


Какие поля обязательны для заполнения?

   Обязательные поля помечены красной звёздочкой (*)

   Набор полей зависит от статьи КоАП:
   • 18.8-3.1 — нужны данные о миграционной регистрации
   • 18.10 — нужны данные о патенте на работу
   • 18.15-1 — нужны данные для выдворения

   Если забыли что-то заполнить, программа подскажет при печати.


УИН рассчитывается неправильно

   УИН вычисляется автоматически на основе номера протокола.

   Если номер протокола изменился - УИН обновится сам.
   Не нужно вводить УИН вручную!


Документы не создаются / выдаёт ошибку

   Проверьте:
   1. Заполнены ли все обязательные поля (красная звёздочка *)
   2. Выбран ли сотрудник-составитель
   3. Выбран ли начальник ОП
   4. Правильный ли формат даты (ДД.ММ.ГГГГ)

   Если ошибка повторяется - обратитесь к разработчику.


Как скопировать данные из старого дела?

   1. Найдите старое дело (Ctrl+F)
   2. Дважды кликните - оно загрузится
   3. Нажмите "Новое дело" (Ctrl+N)
   4. Вручную перенесите нужные данные


Можно ли работать с программой на нескольких компьютерах?

   Да, но нужно копировать всю папку программы целиком!

   База данных находится в файле protocol.db - её тоже нужно копировать.


Где хранятся шаблоны документов?

   В папке templates/ внутри папки программы.

   ВАЖНО: НЕ изменяйте плейсхолдеры вида {{поле_данных}}!
   Можно менять текст вокруг них, форматирование, стили.


Как добавить своё поле в документы?

   Это требует изменения кода программы.
   Обратитесь к разработчику - он поможет бесплатно!



ТЕХНИЧЕСКАЯ ПОДДЕРЖКА

Если вы не нашли ответ на свой вопрос:

Репин Дмитрий Романович
Telegram: @iamholm
Email: cloudrepin@gmail.com

Ответ в течение 24 часов!
"""
        text.insert("1.0", content)
        text.config(state="disabled")


# ==================== УПРАВЛЕНИЕ СОТРУДНИКАМИ ====================

class EmpEdit(tk.Toplevel):
    """Диалог редактирования сотрудника (составителя протокола)"""
    def __init__(self, master, emp_id, on_save):
        super().__init__(master)
        self.emp_id = emp_id
        self.on_save = on_save
        self.title("Составитель протокола")
        self.geometry("920x300")
        self.transient(master)
        self.vars = {k: tk.StringVar() for k in ["police_department", "department", "position", "rank", "surname", "initials"]}
        frm = ttk.Frame(self, padding=10)
        frm.pack(fill="both", expand=True)
        row = 0
        # Примеры для подсказок
        hints = {
            "police_department": "УМВД России по Калининскому району г. СПб",
            "department": "15 отдел полиции",
            "position": "Ст. УУП ГУУП 15 отдела полиции",
            "rank": "майор полиции",
            "surname": "Репин",
            "initials": "Д.Р."
        }
        for lbl, key in [("Подразделение", "police_department"), ("Отдел", "department"), ("Должность", "position"),
                         ("Звание", "rank"), ("Фамилия", "surname"), ("Инициалы (И.О.)", "initials")]:
            ttk.Label(frm, text=lbl).grid(row=row, column=0, sticky="w", padx=(0, 6))
            ttk.Entry(frm, textvariable=self.vars[key], width=60).grid(row=row, column=1, sticky="we", padx=6, pady=4)
            hint = ttk.Label(frm, text=hints[key], foreground="gray")
            hint.grid(row=row, column=2, sticky="w", padx=(6, 0))
            row += 1
        ttk.Button(frm, text="Сохранить", command=self.save).grid(row=row, column=0, pady=(10, 0))
        ttk.Button(frm, text="Отмена", command=self.destroy).grid(row=row, column=1, pady=(10, 0))

        # Центрируем окно относительно главного окна
        master.update_idletasks()
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() // 2) - (self.winfo_width() // 2)
        y = master.winfo_y() + (master.winfo_height() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

        if emp_id:
            with conn() as c:
                row = c.execute("SELECT police_department, department, position, rank, surname, initials FROM employees WHERE id=?", (emp_id,)).fetchone()
            if row:
                for (k, v) in zip(self.vars.keys(), row):
                    self.vars[k].set(v or "")

    def save(self):
        d = {k: normalize_person_field(v.get()) for k, v in self.vars.items()}

        # Валидация обязательных полей
        if not d["police_department"].strip():
            messagebox.showwarning("Проверка", "Поле 'Подразделение' обязательно для заполнения.")
            return
        if not d["position"].strip():
            messagebox.showwarning("Проверка", "Поле 'Должность' обязательно для заполнения.")
            return
        if not d["rank"].strip():
            messagebox.showwarning("Проверка", "Поле 'Звание' обязательно для заполнения.")
            return
        if not d["surname"].strip():
            messagebox.showwarning("Проверка", "Поле 'Фамилия' обязательно для заполнения.")
            return
        if not d["initials"].strip():
            messagebox.showwarning("Проверка", "Поле 'Инициалы' обязательно для заполнения.")
            return
        with conn() as c:
            # Проверка дублей - игнорируем текущую запись при редактировании
            if self.emp_id:
                ex = c.execute("""SELECT id FROM employees WHERE surname=? AND initials=? AND position=? AND rank=? AND police_department=? AND id!=?""",
                               (d["surname"], d["initials"], d["position"], d["rank"], d["police_department"], self.emp_id)).fetchone()
            else:
                ex = c.execute("""SELECT id FROM employees WHERE surname=? AND initials=? AND position=? AND rank=? AND police_department=?""",
                               (d["surname"], d["initials"], d["position"], d["rank"], d["police_department"])).fetchone()

            if ex:
                if not messagebox.askyesno("Возможный дубль", "Такая запись уже есть. Всё равно сохранить?"):
                    return

            import datetime
            now = datetime.datetime.now().isoformat(timespec="seconds")

            if self.emp_id:
                c.execute("""UPDATE employees SET police_department=?, department=?, position=?, rank=?, surname=?, initials=?, updated_at=? WHERE id=?""",
                          (d["police_department"], d["department"], d["position"], d["rank"], d["surname"], d["initials"], now, self.emp_id))
            else:
                c.execute("""INSERT INTO employees(police_department, department, position, rank, surname, initials, created_at, updated_at) VALUES(?,?,?,?,?,?,?,?)""",
                          (d["police_department"], d["department"], d["position"], d["rank"], d["surname"], d["initials"], now, now))
        if self.on_save:
            self.on_save()
        self.destroy()


class MgrEdit(tk.Toplevel):
    """Диалог редактирования руководителя (ОП/УМВД/ЦВСИГ)"""
    def __init__(self, master, mgr_id, role_fixed, on_save):
        super().__init__(master)
        self.mgr_id = mgr_id
        self.role_fixed = role_fixed
        self.on_save = on_save
        title = {"op": "Начальник отдела полиции", "umvd": "Начальник УМВД", "cvsig": "Начальник ЦВСИГ"}.get(role_fixed, "Руководитель")
        self.title(title)
        self.geometry("920x360")
        self.transient(master)
        self.vars = {k: tk.StringVar() for k in ["role", "department", "unit", "position", "rank", "surname", "initials", "address"]}
        self.vars["role"].set(role_fixed or "op")
        frm = ttk.Frame(self, padding=10)
        frm.pack(fill="both", expand=True)

        # Примеры для подсказок в зависимости от роли
        hints_by_role = {
            "op": {
                "department": "УМВД России по Калининскому району г. СПб",
                "unit": "15 отдел полиции",
                "position": "Начальник 15 отдела полиции",
                "rank": "полковник полиции",
                "surname": "Агарков",
                "initials": "А.Н.",
                "address": "г. Санкт-Петербург, ул. Лужская, д. 9"
            },
            "umvd": {
                "department": "УМВД России по Калининскому району г. СПб",
                "unit": "",
                "position": "Начальник",
                "rank": "полковник полиции",
                "surname": "Селюгин",
                "initials": "А.С.",
                "address": "г. Санкт-Петербург, ул. Минеральная, д. 3"
            },
            "cvsig": {
                "department": "ЦВСИГ ГУ МВД России по г. СПб и ЛО",
                "unit": "",
                "position": "Начальник ЦВСИГ",
                "rank": "полковник полиции",
                "surname": "Петров",
                "initials": "П.П.",
                "address": "г. Санкт-Петербург"
            }
        }
        hints = hints_by_role.get(role_fixed, hints_by_role["op"])

        row = 0
        for lbl, key in [("Подразделение", "department"), ("Отдел", "unit"), ("Адрес подразделения", "address"),
                         ("Должность", "position"), ("Звание", "rank"), ("Фамилия", "surname"), ("Инициалы (И.О.)", "initials")]:
            ttk.Label(frm, text=lbl).grid(row=row, column=0, sticky="w", padx=(0, 6))
            ttk.Entry(frm, textvariable=self.vars[key], width=60).grid(row=row, column=1, sticky="we", padx=6, pady=4)
            hint = ttk.Label(frm, text=hints.get(key, ""), foreground="gray")
            hint.grid(row=row, column=2, sticky="w", padx=(6, 0))
            row += 1
        ttk.Button(frm, text="Сохранить", command=self.save).grid(row=row, column=0, pady=(10, 0))
        ttk.Button(frm, text="Отмена", command=self.destroy).grid(row=row, column=1, pady=(10, 0))

        # Центрируем окно относительно главного окна
        master.update_idletasks()
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() // 2) - (self.winfo_width() // 2)
        y = master.winfo_y() + (master.winfo_height() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

        if mgr_id:
            with conn() as c:
                row = c.execute("SELECT role, department, unit, position, rank, surname, initials, address FROM managers WHERE id=?", (mgr_id,)).fetchone()
            if row:
                self.vars["role"].set(row[0])
                self.vars["department"].set(row[1] or "")
                self.vars["unit"].set(row[2] or "")
                self.vars["position"].set(row[3] or "")
                self.vars["rank"].set(row[4] or "")
                self.vars["surname"].set(row[5] or "")
                self.vars["initials"].set(row[6] or "")
                self.vars["address"].set(row[7] or "")

    def save(self):
        d = {k: normalize_person_field(v.get()) for k, v in self.vars.items()}

        # Валидация обязательных полей
        if not d["position"].strip():
            messagebox.showwarning("Проверка", "Поле 'Должность' обязательно для заполнения.")
            return
        if not d["rank"].strip():
            messagebox.showwarning("Проверка", "Поле 'Звание' обязательно для заполнения.")
            return
        if not d["surname"].strip():
            messagebox.showwarning("Проверка", "Поле 'Фамилия' обязательно для заполнения.")
            return
        if not d["initials"].strip():
            messagebox.showwarning("Проверка", "Поле 'Инициалы' обязательно для заполнения.")
            return
        with conn() as c:
            # Проверка дублей - игнорируем текущую запись при редактировании
            if self.mgr_id:
                ex = c.execute("""SELECT id FROM managers WHERE role=? AND surname=? AND initials=? AND position=? AND rank=? AND IFNULL(department,'')=IFNULL(?,'') AND id!=?""",
                               (self.vars["role"].get(), d["surname"], d["initials"], d["position"], d["rank"], d["department"], self.mgr_id)).fetchone()
            else:
                ex = c.execute("""SELECT id FROM managers WHERE role=? AND surname=? AND initials=? AND position=? AND rank=? AND IFNULL(department,'')=IFNULL(?,'')""",
                               (self.vars["role"].get(), d["surname"], d["initials"], d["position"], d["rank"], d["department"])).fetchone()

            if ex:
                if not messagebox.askyesno("Возможный дубль", "Похоже, такая запись уже есть. Всё равно сохранить?"):
                    return

            import datetime
            now = datetime.datetime.now().isoformat(timespec="seconds")

            if self.mgr_id:
                c.execute("""UPDATE managers
                             SET role=?, department=?, unit=?, position=?, rank=?, surname=?, initials=?, address=?, updated_at=?
                             WHERE id=?""",
                          (self.vars["role"].get(), d["department"], d["unit"], d["position"], d["rank"], d["surname"], d["initials"], d["address"], now, self.mgr_id))
            else:
                c.execute("""INSERT INTO managers(role, department, unit, position, rank, surname, initials, address, created_at, updated_at)
                             VALUES(?,?,?,?,?,?,?,?,?,?)""",
                          (self.vars["role"].get(), d["department"], d["unit"], d["position"], d["rank"], d["surname"], d["initials"], d["address"], now, now))
        if self.on_save:
            self.on_save()
        self.destroy()


class PersonsDialog(tk.Toplevel):
    """Диалог управления сотрудниками и руководителями"""
    def __init__(self, master, on_changed):
        super().__init__(master)
        self.on_changed = on_changed
        self.title("Сотрудники")
        self.geometry("920x520")
        self.transient(master)
        # Центрируем окно
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() // 2) - (self.winfo_width() // 2)
        y = master.winfo_y() + (master.winfo_height() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        self.emp_tab = ttk.Frame(nb)
        nb.add(self.emp_tab, text="Составители")
        self.emp_tree = self._build_list_tab(self.emp_tab, on_add=lambda: EmpEdit(self, None, self.refresh_emp),
                                              on_edit=lambda: self._edit_emp(), on_del=lambda: self._del_emp(),
                                              on_refresh=self.refresh_emp, on_copy=lambda: self._copy_emp())
        self.op_tab = ttk.Frame(nb)
        nb.add(self.op_tab, text="Начальник ОП")
        self.op_tree = self._build_list_tab(self.op_tab, on_add=lambda: MgrEdit(self, None, "op", self.refresh_op),
                                             on_edit=lambda: self._edit_mgr(self.op_tree), on_del=lambda: self._del_mgr(self.op_tree),
                                             on_refresh=self.refresh_op, on_copy=lambda: self._copy_mgr(self.op_tree, "op"))
        self.umvd_tab = ttk.Frame(nb)
        nb.add(self.umvd_tab, text="Начальник УМВД")
        self.umvd_tree = self._build_list_tab(self.umvd_tab, on_add=lambda: MgrEdit(self, None, "umvd", self.refresh_umvd),
                                               on_edit=lambda: self._edit_mgr(self.umvd_tree), on_del=lambda: self._del_mgr(self.umvd_tree),
                                               on_refresh=self.refresh_umvd, on_copy=lambda: self._copy_mgr(self.umvd_tree, "umvd"))
        self.cvsig_tab = ttk.Frame(nb)
        nb.add(self.cvsig_tab, text="Начальник ЦВСИГ")
        self.cvsig_tree = self._build_list_tab(self.cvsig_tab, on_add=lambda: MgrEdit(self, None, "cvsig", self.refresh_cvsig),
                                                on_edit=lambda: self._edit_mgr(self.cvsig_tree), on_del=lambda: self._del_mgr(self.cvsig_tree),
                                                on_refresh=self.refresh_cvsig, on_copy=lambda: self._copy_mgr(self.cvsig_tree, "cvsig"))
        self.refresh_emp()
        self.refresh_op()
        self.refresh_umvd()
        self.refresh_cvsig()

    def _build_list_tab(self, parent, on_add, on_edit, on_del, on_refresh, on_copy=None):
        top = ttk.Frame(parent, padding=6)
        top.pack(fill="x")
        ttk.Button(top, text="Добавить", command=on_add).pack(side="left")
        ttk.Button(top, text="Изменить", command=on_edit).pack(side="left", padx=6)
        if on_copy:
            ttk.Button(top, text="Копировать", command=on_copy).pack(side="left", padx=(0, 6))
        ttk.Button(top, text="Удалить", command=on_del).pack(side="left")
        ttk.Button(top, text="Обновить", command=on_refresh).pack(side="right")
        cols = ("id", "department", "position", "rank", "surname", "initials", "updated")
        tree = ttk.Treeview(parent, columns=cols, show="headings")
        tree.pack(fill="both", expand=True, padx=6, pady=6)
        heads = [("id", "ID", 60), ("department", "Подразделение", 200), ("position", "Должность", 180),
                 ("rank", "Звание", 120), ("surname", "Фамилия", 130), ("initials", "И.О.", 70), ("updated", "Изменено", 150)]
        for k, title, w in heads:
            tree.heading(k, text=title)
            tree.column(k, width=w, anchor=("center" if k == "id" else "w"))
        return tree

    def _sel_id(self, tree):
        sel = tree.selection()
        return int(tree.item(sel[0], "values")[0]) if sel else None

    def refresh_emp(self):
        for i in self.emp_tree.get_children():
            self.emp_tree.delete(i)
        with conn() as c:
            for row in c.execute("SELECT id, police_department, position, rank, surname, initials, updated_at FROM employees ORDER BY surname"):
                # Форматируем дату для отображения
                updated = row[6] if row[6] else ""
                if updated and len(updated) >= 16:
                    updated = updated[:16].replace("T", " ")  # "2025-01-07T15:30" -> "2025-01-07 15:30"
                display_row = row[:6] + (updated,)
                self.emp_tree.insert("", "end", values=display_row)
        if self.on_changed:
            self.on_changed()

    def _edit_emp(self):
        i = self._sel_id(self.emp_tree)
        if not i:
            messagebox.showwarning("Внимание", "Выбери сотрудника.")
            return
        EmpEdit(self, i, self.refresh_emp)

    def _copy_emp(self):
        i = self._sel_id(self.emp_tree)
        if not i:
            messagebox.showwarning("Внимание", "Выбери сотрудника для копирования.")
            return

        with conn() as c:
            cur = c.cursor()
            row = cur.execute("SELECT police_department, department, position, rank, surname, initials FROM employees WHERE id=?", (i,)).fetchone()
            if not row:
                return

            police_dept, dept, pos, rank, surname, initials = row

            # Находим следующий свободный номер для фамилии
            base_surname = surname
            # Убираем существующий номер, если есть
            import re
            match = re.match(r'^(.+?)\s*(\d+)$', surname)
            if match:
                base_surname = match.group(1)

            # Ищем максимальный номер для данной фамилии
            pattern = base_surname + "%"
            existing = cur.execute("SELECT surname FROM employees WHERE surname LIKE ? ORDER BY surname", (pattern,)).fetchall()

            max_num = 1
            for (s,) in existing:
                match = re.match(rf'^{re.escape(base_surname)}\s*(\d+)$', s)
                if match:
                    num = int(match.group(1))
                    if num >= max_num:
                        max_num = num + 1
                elif s == base_surname:
                    max_num = max(max_num, 2)

            new_surname = f"{base_surname} {max_num}"

            # Вставляем копию
            import datetime
            now = datetime.datetime.now().isoformat(timespec="seconds")
            cur.execute("""INSERT INTO employees(police_department, department, position, rank, surname, initials, created_at, updated_at)
                         VALUES(?,?,?,?,?,?,?,?)""",
                      (police_dept, dept, pos, rank, new_surname, initials, now, now))
            new_id = cur.lastrowid

        self.refresh_emp()
        # Открываем диалог редактирования для новой копии
        EmpEdit(self, new_id, self.refresh_emp)

    def _del_emp(self):
        i = self._sel_id(self.emp_tree)
        if not i:
            messagebox.showwarning("Внимание", "Выбери сотрудника.")
            return
        if not messagebox.askyesno("Подтвердите", "Удалить сотрудника?"):
            return
        with conn() as c:
            used = c.execute("SELECT COUNT(1) FROM cases WHERE employee_id=?", (i,)).fetchone()[0]
            if used:
                messagebox.showwarning("Нельзя удалить", "Сотрудник привязан к существующим делам. Сначала обновите карточки.")
                return
            c.execute("DELETE FROM employees WHERE id=?", (i,))
        self.refresh_emp()

    def refresh_op(self):
        for i in self.op_tree.get_children():
            self.op_tree.delete(i)
        with conn() as c:
            for row in c.execute("SELECT id, department, position, rank, surname, initials, updated_at FROM managers WHERE role='op' ORDER BY surname"):
                updated = row[6] if row[6] else ""
                if updated and len(updated) >= 16:
                    updated = updated[:16].replace("T", " ")
                display_row = row[:6] + (updated,)
                self.op_tree.insert("", "end", values=display_row)
        if self.on_changed:
            self.on_changed()

    def refresh_umvd(self):
        for i in self.umvd_tree.get_children():
            self.umvd_tree.delete(i)
        with conn() as c:
            for row in c.execute("SELECT id, department, position, rank, surname, initials, updated_at FROM managers WHERE role='umvd' ORDER BY surname"):
                updated = row[6] if row[6] else ""
                if updated and len(updated) >= 16:
                    updated = updated[:16].replace("T", " ")
                display_row = row[:6] + (updated,)
                self.umvd_tree.insert("", "end", values=display_row)
        if self.on_changed:
            self.on_changed()

    def refresh_cvsig(self):
        for i in self.cvsig_tree.get_children():
            self.cvsig_tree.delete(i)
        with conn() as c:
            for row in c.execute("SELECT id, department, position, rank, surname, initials, updated_at FROM managers WHERE role='cvsig' ORDER BY surname"):
                updated = row[6] if row[6] else ""
                if updated and len(updated) >= 16:
                    updated = updated[:16].replace("T", " ")
                display_row = row[:6] + (updated,)
                self.cvsig_tree.insert("", "end", values=display_row)
        if self.on_changed:
            self.on_changed()

    def _edit_mgr(self, tree):
        i = self._sel_id(tree)
        if not i:
            messagebox.showwarning("Внимание", "Выбери запись.")
            return
        role = "op" if tree is self.op_tree else "umvd" if tree is self.umvd_tree else "cvsig"
        MgrEdit(self, i, role, getattr(self, f"refresh_{role}"))

    def _copy_mgr(self, tree, role):
        i = self._sel_id(tree)
        if not i:
            messagebox.showwarning("Внимание", "Выбери запись для копирования.")
            return

        with conn() as c:
            cur = c.cursor()
            row = cur.execute("SELECT role, department, unit, position, rank, surname, initials, address FROM managers WHERE id=?", (i,)).fetchone()
            if not row:
                return

            role_db, dept, unit, pos, rank, surname, initials, addr = row

            # Находим следующий свободный номер для фамилии
            base_surname = surname
            import re
            match = re.match(r'^(.+?)\s*(\d+)$', surname)
            if match:
                base_surname = match.group(1)

            # Ищем максимальный номер для данной фамилии среди записей этой роли
            pattern = base_surname + "%"
            existing = cur.execute("SELECT surname FROM managers WHERE role=? AND surname LIKE ? ORDER BY surname", (role_db, pattern)).fetchall()

            max_num = 1
            for (s,) in existing:
                match = re.match(rf'^{re.escape(base_surname)}\s*(\d+)$', s)
                if match:
                    num = int(match.group(1))
                    if num >= max_num:
                        max_num = num + 1
                elif s == base_surname:
                    max_num = max(max_num, 2)

            new_surname = f"{base_surname} {max_num}"

            # Вставляем копию
            import datetime
            now = datetime.datetime.now().isoformat(timespec="seconds")
            cur.execute("""INSERT INTO managers(role, department, unit, position, rank, surname, initials, address, created_at, updated_at)
                         VALUES(?,?,?,?,?,?,?,?,?,?)""",
                      (role_db, dept, unit, pos, rank, new_surname, initials, addr, now, now))
            new_id = cur.lastrowid

        getattr(self, f"refresh_{role}")()
        # Открываем диалог редактирования для новой копии
        MgrEdit(self, new_id, role, getattr(self, f"refresh_{role}"))

    def _del_mgr(self, tree):
        i = self._sel_id(tree)
        if not i:
            messagebox.showwarning("Внимание", "Выбери запись.")
            return
        if not messagebox.askyesno("Подтвердите", "Удалить запись?"):
            return
        role = "op" if tree is self.op_tree else "umvd" if tree is self.umvd_tree else "cvsig"
        column = {"op": "manager_op_id", "umvd": "manager_umvd_id", "cvsig": "manager_cvsig_id"}[role]
        with conn() as c:
            used = c.execute(f"SELECT COUNT(1) FROM cases WHERE {column}=?", (i,)).fetchone()[0]
            if used:
                messagebox.showwarning("Нельзя удалить", "Эта запись используется в карточках. Сначала обновите дела.")
                return
            c.execute("DELETE FROM managers WHERE id=?", (i,))
        role = "op" if tree is self.op_tree else "umvd" if tree is self.umvd_tree else "cvsig"
        getattr(self, f"refresh_{role}")()


# ==================== УТИЛИТА ДЛЯ БУФЕРА ОБМЕНА ====================

def add_clipboard_bindings(window):
    """
    Добавляет привязки для работы с буфером обмена (Ctrl+C/V/X) для всех текстовых виджетов в окне
    Tkinter по умолчанию поддерживает эти операции, эта функция добавляет контекстное меню
    """
    import tkinter as tk

    def add_context_menu(widget):
        """Добавляет контекстное меню с операциями буфера обмена"""
        menu = tk.Menu(widget, tearoff=0)
        menu.add_command(label="Копировать", command=lambda: widget.event_generate("<<Copy>>"))
        menu.add_command(label="Вырезать", command=lambda: widget.event_generate("<<Cut>>"))
        menu.add_command(label="Вставить", command=lambda: widget.event_generate("<<Paste>>"))
        menu.add_separator()
        menu.add_command(label="Выделить всё", command=lambda: widget.tag_add("sel", "1.0", "end") if isinstance(widget, tk.Text) else widget.select_range(0, tk.END))

        def show_menu(event):
            try:
                menu.tk_popup(event.x_root, event.y_root)
            finally:
                menu.grab_release()

        widget.bind("<Button-3>", show_menu)

    # Рекурсивно обходим все виджеты и добавляем контекстное меню для Text
    def process_widget(w):
        if isinstance(w, tk.Text):
            add_context_menu(w)
        for child in w.winfo_children():
            process_widget(child)

    process_widget(window)
