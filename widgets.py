# widgets.py
# -*- coding: utf-8 -*-
"""
Кастомные виджеты для приложения
"""
import re
import datetime
import tkinter as tk
from tkinter import ttk


# ==================== ДАТА (ДД.ММ.ГГГГ) ====================

class DateEntry(ttk.Entry):
    """Маскированный ввод даты с автопрыжком через точки"""
    def __init__(self, master, textvariable: tk.StringVar = None, **kwargs):
        self.var = textvariable or tk.StringVar()
        super().__init__(master, textvariable=self.var, width=12, **kwargs)
        self._mask = "__.__.____"
        self._positions = [0, 1, 3, 4, 6, 7, 8, 9]  # позиции для цифр

        # Не перезаписываем значение если оно уже установлено
        current_val = self.var.get().strip()
        if not current_val or current_val == self._mask:
            self.var.set(self._mask)
        else:
            # Если есть значение, нормализуем его
            self.set_from_string(current_val)

        self.bind("<KeyPress>", self._on_key)
        self.bind("<BackSpace>", self._on_backspace)
        self.bind("<Delete>", self._on_delete)
        self.bind("<FocusIn>", lambda e: self.icursor(0))

    def _on_key(self, event):
        if event.char.isdigit():
            cursor = self.index("insert")
            text = self.var.get()
            # Найти следующую позицию для вставки цифры
            for pos in self._positions:
                if pos >= cursor and text[pos] == "_":
                    new_text = text[:pos] + event.char + text[pos+1:]
                    self.var.set(new_text)
                    # Перепрыгнуть через точки
                    next_pos = pos + 1
                    while next_pos < len(new_text) and new_text[next_pos] == ".":
                        next_pos += 1
                    self.icursor(next_pos)
                    # Автопереход на следующий виджет, если маска заполнена
                    if len([c for c in self.var.get() if c.isdigit()]) == 8:
                        self.tk_focusNext().focus_set()
                    return "break"
        return "break"

    def _on_backspace(self, event):
        cursor = self.index("insert")
        text = self.var.get()
        # Найти предыдущую цифровую позицию
        for i in range(len(self._positions) - 1, -1, -1):
            pos = self._positions[i]
            if pos < cursor and text[pos] != "_":
                new_text = text[:pos] + "_" + text[pos+1:]
                self.var.set(new_text)
                self.icursor(pos)
                return "break"
        return "break"

    def _on_delete(self, event):
        cursor = self.index("insert")
        text = self.var.get()
        # Стереть цифру на текущей или следующей позиции
        for pos in self._positions:
            if pos >= cursor and text[pos] != "_":
                new_text = text[:pos] + "_" + text[pos+1:]
                self.var.set(new_text)
                self.icursor(cursor)
                return "break"
        return "break"

    def get_date(self):
        """Возвращает datetime.date или None при некорректной дате"""
        text = self.var.get()
        if "_" in text:
            return None
        match = re.fullmatch(r"(\d{2})\.(\d{2})\.(\d{4})", text)
        if not match:
            return None
        try:
            d, m, y = int(match.group(1)), int(match.group(2)), int(match.group(3))
            return datetime.date(y, m, d)
        except (ValueError, OverflowError):
            return None

    def set_date(self, dt: datetime.date):
        """Устанавливает дату из datetime.date"""
        self.var.set(dt.strftime("%d.%m.%Y"))

    def set_from_string(self, date_str: str):
        """Устанавливает дату из строки (поддерживает dd.mm.yyyy и yyyy-mm-dd)"""
        if not date_str or not date_str.strip():
            self.clear()
            return

        date_str = date_str.strip()

        # Попытка парсить формат dd.mm.yyyy
        match = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{2,4})", date_str)
        if match:
            d, m, y = match.group(1).zfill(2), match.group(2).zfill(2), match.group(3).zfill(4)
            self.var.set(f"{d}.{m}.{y}")
            return

        # Попытка парсить ISO формат yyyy-mm-dd
        match = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", date_str)
        if match:
            y, m, d = match.group(1), match.group(2).zfill(2), match.group(3).zfill(2)
            self.var.set(f"{d}.{m}.{y}")
            return

        # Если формат неизвестен, очищаем
        self.clear()

    def clear(self):
        """Очищает поле"""
        self.var.set(self._mask)
        self.icursor(0)


# ==================== ВРЕМЯ (ЧЧ:ММ) ====================

class TimeEntry(ttk.Entry):
    """Маскированный ввод времени с автопрыжком через двоеточие"""
    def __init__(self, master, textvariable: tk.StringVar = None, **kwargs):
        self.var = textvariable or tk.StringVar()
        super().__init__(master, textvariable=self.var, width=7, **kwargs)
        self._mask = "__:__"
        self._positions = [0, 1, 3, 4]  # позиции для цифр

        # Не перезаписываем значение если оно уже установлено
        current_val = self.var.get().strip()
        if not current_val or current_val == self._mask:
            self.var.set(self._mask)
        else:
            # Если есть значение, нормализуем его
            self.set_from_string(current_val)

        self.bind("<KeyPress>", self._on_key)
        self.bind("<BackSpace>", self._on_backspace)
        self.bind("<Delete>", self._on_delete)
        self.bind("<FocusIn>", lambda e: self.icursor(0))

    def _on_key(self, event):
        if event.char.isdigit():
            cursor = self.index("insert")
            text = self.var.get()
            # Найти следующую позицию для вставки цифры
            for pos in self._positions:
                if pos >= cursor and text[pos] == "_":
                    new_text = text[:pos] + event.char + text[pos+1:]
                    self.var.set(new_text)
                    # Перепрыгнуть через двоеточие
                    next_pos = pos + 1
                    while next_pos < len(new_text) and new_text[next_pos] == ":":
                        next_pos += 1
                    self.icursor(next_pos)
                    # Автопереход на следующий виджет, если маска заполнена
                    if len([c for c in self.var.get() if c.isdigit()]) == 4:
                        self.tk_focusNext().focus_set()
                    return "break"
        return "break"

    def _on_backspace(self, event):
        cursor = self.index("insert")
        text = self.var.get()
        # Найти предыдущую цифровую позицию
        for i in range(len(self._positions) - 1, -1, -1):
            pos = self._positions[i]
            if pos < cursor and text[pos] != "_":
                new_text = text[:pos] + "_" + text[pos+1:]
                self.var.set(new_text)
                self.icursor(pos)
                return "break"
        return "break"

    def _on_delete(self, event):
        cursor = self.index("insert")
        text = self.var.get()
        # Стереть цифру на текущей или следующей позиции
        for pos in self._positions:
            if pos >= cursor and text[pos] != "_":
                new_text = text[:pos] + "_" + text[pos+1:]
                self.var.set(new_text)
                self.icursor(cursor)
                return "break"
        return "break"

    def get_time_str(self):
        """Возвращает строку 'HH:MM' или None при некорректном времени"""
        text = self.var.get()
        if "_" in text:
            return None
        match = re.fullmatch(r"(\d{2}):(\d{2})", text)
        if not match:
            return None
        h, m = int(match.group(1)), int(match.group(2))
        if h > 23 or m > 59:
            return None
        return text

    def set_time(self, h: int, m: int):
        """Устанавливает время из часов и минут"""
        self.var.set(f"{h:02d}:{m:02d}")

    def set_from_string(self, time_str: str):
        """Устанавливает время из строки формата hh:mm"""
        if not time_str or not time_str.strip():
            self.clear()
            return

        time_str = time_str.strip()
        match = re.fullmatch(r"(\d{1,2}):(\d{1,2})", time_str)
        if match:
            h, m = match.group(1).zfill(2), match.group(2).zfill(2)
            self.var.set(f"{h}:{m}")
        else:
            self.clear()

    def clear(self):
        """Очищает поле"""
        self.var.set(self._mask)
        self.icursor(0)


# ==================== ВСПОМОГАТЕЛЬНЫЕ ВИДЖЕТЫ ====================

class DateSplit(ttk.Frame):
    """Разбитый виджет ввода даты (день.месяц.год) - УСТАРЕВШИЙ, используйте DateEntry"""
    def __init__(self, master, textvariable: tk.StringVar):
        super().__init__(master)
        self.var = textvariable
        v2 = (self.register(lambda s: s.isdigit() and len(s) <= 2), "%P")
        v4 = (self.register(lambda s: s.isdigit() and len(s) <= 4), "%P")
        self.e_d = ttk.Entry(self, width=3, validate="key", validatecommand=v2)
        self.e_m = ttk.Entry(self, width=3, validate="key", validatecommand=v2)
        self.e_y = ttk.Entry(self, width=5, validate="key", validatecommand=v4)
        self.e_d.pack(side="left")
        ttk.Label(self, text=".").pack(side="left", padx=(2, 2))
        self.e_m.pack(side="left")
        ttk.Label(self, text=".").pack(side="left", padx=(2, 2))
        self.e_y.pack(side="left")
        self.e_d.bind("<KeyRelease>", lambda e: self._jump(self.e_d, 2, self.e_m))
        self.e_m.bind("<KeyRelease>", lambda e: self._jump(self.e_m, 2, self.e_y))
        self.e_y.bind("<FocusOut>", lambda e: self._sync_var())
        for e in (self.e_d, self.e_m, self.e_y):
            e.bind("<FocusIn>", lambda ev: self._split_from_var())
        self._split_from_var()

    def _jump(self, entry, maxlen, nextw):
        if len(entry.get()) >= maxlen:
            nextw.focus_set()

    def _split_from_var(self):
        s = (self.var.get() or "").strip()
        # Пытаемся парсить формат dd.mm.yyyy
        m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{2,4})", s)
        if m:
            self.e_d.delete(0, "end")
            self.e_d.insert(0, m.group(1))
            self.e_m.delete(0, "end")
            self.e_m.insert(0, m.group(2))
            self.e_y.delete(0, "end")
            self.e_y.insert(0, m.group(3))
            return
        # Пытаемся парсить ISO формат yyyy-mm-dd (из старых записей БД)
        m2 = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
        if m2:
            self.e_d.delete(0, "end")
            self.e_d.insert(0, m2.group(3))
            self.e_m.delete(0, "end")
            self.e_m.insert(0, m2.group(2))
            self.e_y.delete(0, "end")
            self.e_y.insert(0, m2.group(1))
            # Преобразуем в правильный формат для переменной
            self._sync_var()

    def _sync_var(self):
        d, m, y = self.e_d.get().zfill(2), self.e_m.get().zfill(2), self.e_y.get()
        self.var.set(f"{d}.{m}.{y.zfill(4)}" if d.strip() and m.strip() and y.strip() else "")

    def children_entries(self):
        return [self.e_d, self.e_m, self.e_y]


class TimeSplit(ttk.Frame):
    """Разбитый виджет ввода времени (часы:минуты) - УСТАРЕВШИЙ, используйте TimeEntry"""
    def __init__(self, master, textvariable: tk.StringVar):
        super().__init__(master)
        self.var = textvariable
        v2 = (self.register(lambda s: s.isdigit() and len(s) <= 2), "%P")
        self.e_h = ttk.Entry(self, width=3, validate="key", validatecommand=v2)
        self.e_m = ttk.Entry(self, width=3, validate="key", validatecommand=v2)
        self.e_h.pack(side="left")
        ttk.Label(self, text=":").pack(side="left", padx=(2, 2))
        self.e_m.pack(side="left")
        self.e_h.bind("<KeyRelease>", lambda e: self._jump(self.e_h, 2, self.e_m))
        self.e_m.bind("<FocusOut>", lambda e: self._sync_var())
        for e in (self.e_h, self.e_m):
            e.bind("<FocusIn>", lambda ev: self._split_from_var())
        self._split_from_var()

    def _jump(self, entry, maxlen, nextw):
        if len(entry.get()) >= maxlen:
            nextw.focus_set()

    def _split_from_var(self):
        s = (self.var.get() or "").strip()
        m = re.fullmatch(r"(\d{1,2}):(\d{1,2})", s)
        if m:
            self.e_h.delete(0, "end")
            self.e_h.insert(0, m.group(1))
            self.e_m.delete(0, "end")
            self.e_m.insert(0, m.group(2))

    def _sync_var(self):
        h, m = self.e_h.get().zfill(2), self.e_m.get().zfill(2)
        self.var.set(f"{h}:{m}" if h.strip() and m.strip() else "")

    def children_entries(self):
        return [self.e_h, self.e_m]


class InlineActionEntry(ttk.Frame):
    """
    [ Entry ][ … ] — кнопка внутри поля справа.
    - кнопка не берёт фокус (Tab/Enter идут дальше)
    - Entry растягивается, кнопка прижата к правому краю
    """
    def __init__(self, master, textvariable, entry_width=48, btn_text="…", cmd=None):
        super().__init__(master)
        self.var = textvariable

        # Разметка: 0 — entry (растягивается), 1 — кнопка (фикс)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)

        self.entry = ttk.Entry(self, textvariable=self.var, width=entry_width)
        self.entry.grid(row=0, column=0, sticky="we")

        # Кнопка справа, узкая, без фокуса
        self.btn = ttk.Button(self, text=btn_text, width=3, command=cmd, takefocus=0)
        self.btn.grid(row=0, column=1, sticky="e", padx=(4, 0))

    def focus_set(self):
        self.entry.focus_set()

    def get_entry_widget(self):
        return self.entry


# ==================== УТИЛИТЫ ====================

def set_now(date_widget: DateEntry, time_widget: TimeEntry = None):
    """Устанавливает текущие дату и время"""
    now = datetime.datetime.now()
    date_widget.set_date(now.date())
    if time_widget:
        time_widget.set_time(now.hour, now.minute)


def set_datetime_from(date_widget: DateEntry, time_widget: TimeEntry, dt: datetime.datetime):
    """Устанавливает дату и время из datetime объекта"""
    date_widget.set_date(dt.date())
    time_widget.set_time(dt.hour, dt.minute)


def get_datetime_from(date_widget: DateEntry, time_widget: TimeEntry) -> datetime.datetime | None:
    """Получает datetime объект из виджетов даты и времени"""
    date_obj = date_widget.get_date()
    time_str = time_widget.get_time_str()
    if not date_obj or not time_str:
        return None
    h, m = map(int, time_str.split(':'))
    return datetime.datetime.combine(date_obj, datetime.time(h, m))


def _focus_next(event):
    """Переход на следующий виджет по Enter"""
    event.widget.tk_focusNext().focus_set()
    return "break"


def enable_return_navigation(root_widget):
    """Включает навигацию по Enter/KP_Enter для всех Entry/Combobox/Text"""
    for cls in (ttk.Entry, ttk.Combobox, tk.Text):
        root_widget.bind_class(cls.__name__, "<Return>", _focus_next)
        root_widget.bind_class(cls.__name__, "<KP_Enter>", _focus_next)


# ==================== ENTRY С PLACEHOLDER ====================

class PlaceholderEntry(tk.Entry):
    """Entry с серым текстом-подсказкой (placeholder), который исчезает при вводе"""
    def __init__(self, master, textvariable: tk.StringVar = None, placeholder: str = "", **kwargs):
        self.var = textvariable or tk.StringVar()
        # Используем tk.Entry вместо ttk.Entry для поддержки foreground
        super().__init__(master, textvariable=self.var, **kwargs)

        self.placeholder = placeholder
        self.placeholder_color = 'grey'
        self.default_fg_color = 'black'

        self.var.trace_add('write', self._check_placeholder)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)

        # Показываем placeholder при инициализации
        self._show_placeholder()

    def _show_placeholder(self):
        """Показывает серый placeholder"""
        if not self.var.get():
            self.config(foreground=self.placeholder_color)
            self.var.set(self.placeholder)

    def _hide_placeholder(self):
        """Скрывает placeholder"""
        if self.var.get() == self.placeholder:
            self.config(foreground=self.default_fg_color)
            self.var.set('')

    def _on_focus_in(self, event):
        """При получении фокуса - убираем placeholder"""
        self._hide_placeholder()

    def _on_focus_out(self, event):
        """При потере фокуса - показываем placeholder если поле пустое"""
        self._show_placeholder()

    def _check_placeholder(self, *args):
        """Проверка: если поле не пустое и не placeholder - нормальный цвет"""
        current_value = self.var.get()
        if current_value and current_value != self.placeholder:
            self.config(foreground=self.default_fg_color)

    def get_actual_value(self):
        """Возвращает реальное значение (без placeholder)"""
        current = self.var.get()
        return '' if current == self.placeholder else current


# ==================== AUTOCOMPLETE ENTRY ====================

class AutocompleteEntry(ttk.Entry):
    """
    Entry с автодополнением из списка
    Показывает выпадающий список при вводе, поддерживает поиск по подстроке
    """
    def __init__(self, master, textvariable: tk.StringVar = None, search_func=None, on_select=None, **kwargs):
        """
        Args:
            search_func: функция поиска search_func(query) -> [(id, display_text, ...)]
            on_select: callback при выборе on_select(selected_row)
        """
        self.var = textvariable or tk.StringVar()
        super().__init__(master, textvariable=self.var, **kwargs)

        self.search_func = search_func
        self.on_select = on_select
        self.lb = None  # Listbox для результатов
        self.lb_window = None  # Toplevel окно
        self._selected_data = None  # Сохранённые данные выбранного элемента
        self._results_data = []  # Список результатов поиска

        # Привязки
        self.bind('<KeyRelease>', self._on_key_release)
        self.bind('<FocusOut>', self._on_focus_out)
        self.bind('<Down>', self._on_arrow_down)
        self.bind('<Up>', self._on_arrow_up)
        self.bind('<Return>', self._on_return)
        self.bind('<Escape>', self._on_escape)

    def _on_key_release(self, event):
        """Обработка ввода - показываем список подсказок"""
        if event.keysym in ('Down', 'Up', 'Return', 'Escape', 'Tab'):
            return

        query = self.var.get().strip()
        if not query or len(query) < 1:
            self._hide_list()
            return

        if not self.search_func:
            return

        # Выполняем поиск
        results = self.search_func(query)
        if not results:
            self._hide_list()
            return

        # Показываем список
        self._show_list(results)

    def _show_list(self, results):
        """Показывает выпадающий список с результатами"""
        if not self.lb_window:
            # Создаём окно
            self.lb_window = tk.Toplevel(self)
            self.lb_window.wm_overrideredirect(True)
            self.lb_window.wm_attributes('-topmost', True)

            # Создаём Listbox
            self.lb = tk.Listbox(self.lb_window, height=10, relief='solid', borderwidth=1)
            self.lb.pack(fill='both', expand=True)

            # Привязки для Listbox
            self.lb.bind('<Button-1>', self._on_list_click)
            self.lb.bind('<Double-Button-1>', self._on_list_select)
            self.lb.bind('<Return>', self._on_list_select)
            self.lb.bind('<KeyPress-Return>', self._on_list_select)

        # Заполняем список
        self.lb.delete(0, 'end')
        self._results_data = results
        for row in results:
            # row = (id, name_display, work_permit_category, iso_code, name_short)
            display = row[1]  # name_display
            self.lb.insert('end', display)

        # Позиционируем окно
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        w = self.winfo_width()
        self.lb_window.geometry(f'{w}x200+{x}+{y}')

        # Выбираем первый элемент
        if self.lb.size() > 0:
            self.lb.selection_set(0)
            self.lb.activate(0)

    def _on_focus_out(self, event):
        """Обработка потери фокуса - скрываем список с задержкой"""
        # Даём время для клика по списку
        self.after(150, self._hide_list)

    def _hide_list(self, event=None):
        """Скрывает список"""
        if self.lb_window:
            self.lb_window.destroy()
            self.lb_window = None
            self.lb = None

    def _on_arrow_down(self, event):
        """Стрелка вниз - перемещение по списку"""
        if not self.lb:
            return

        current = self.lb.curselection()
        if current:
            idx = current[0]
            if idx < self.lb.size() - 1:
                self.lb.selection_clear(idx)
                self.lb.selection_set(idx + 1)
                self.lb.activate(idx + 1)
                self.lb.see(idx + 1)
        return 'break'

    def _on_arrow_up(self, event):
        """Стрелка вверх - перемещение по списку"""
        if not self.lb:
            return

        current = self.lb.curselection()
        if current:
            idx = current[0]
            if idx > 0:
                self.lb.selection_clear(idx)
                self.lb.selection_set(idx - 1)
                self.lb.activate(idx - 1)
                self.lb.see(idx - 1)
        return 'break'

    def _on_return(self, event):
        """Enter - выбор из списка"""
        if self.lb and self.lb.size() > 0:
            # Если список открыт, выбираем первый элемент или выделенный
            if self.lb.curselection():
                # Есть выделенный элемент - выбираем его
                self._on_list_select(None)
            else:
                # Нет выделенного элемента - выбираем первый
                self.lb.selection_set(0)
                self.lb.activate(0)
                self._on_list_select(None)
            return 'break'
        # Если список скрыт - стандартное поведение (переход на следующее поле)
        return None

    def _on_escape(self, event):
        """Escape - закрыть список"""
        self._hide_list()
        return 'break'

    def _on_list_click(self, event):
        """Клик по элементу списка"""
        # Немедленно обрабатываем выбор
        self._on_list_select(None)

    def _on_list_select(self, event):
        """Выбор элемента из списка"""
        if not self.lb or not self.lb.curselection():
            return

        idx = self.lb.curselection()[0]
        selected_row = self._results_data[idx]

        # Устанавливаем значение в поле
        display_name = selected_row[1]
        self.var.set(display_name)

        # Сохраняем данные
        self._selected_data = selected_row

        # Вызываем callback
        if self.on_select:
            self.on_select(selected_row)

        # Скрываем список
        self._hide_list()

        # Переходим на следующее поле
        self.tk_focusNext().focus_set()

    def get_selected_data(self):
        """Возвращает данные выбранного элемента или None"""
        return self._selected_data
