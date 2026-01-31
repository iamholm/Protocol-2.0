# config.py
# -*- coding: utf-8 -*-
"""
Конфигурация приложения: константы, пути, настройки статей
"""
import sys
from pathlib import Path

# ==================== БАЗОВЫЕ НАСТРОЙКИ ====================

APP_TITLE = "АвтоПротокол v. 2.0"

# Показывать плашку подтверждения склонений всегда (True) или только если формы отсутствуют (False)
ALWAYS_CONFIRM_INFLECTIONS = False

# ==================== ПУТИ ====================

def app_root() -> Path:
    """Определяет корневую директорию приложения"""
    # PyInstaller: onefile -> _MEIPASS (временная папка), onedir -> папка с exe
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent if not hasattr(sys, "_MEIPASS") else Path(sys._MEIPASS)
    # Запуск из исходников
    return Path(__file__).resolve().parent

APP_ROOT = app_root()

# Шаблоны находятся в папке templates рядом с exe
if getattr(sys, "frozen", False):
    # В собранной версии templates рядом с exe
    BASE_DIR = Path(sys.executable).parent / "templates"
else:
    # При разработке templates в корне проекта
    BASE_DIR = APP_ROOT / "templates"

# Выходные файлы — ВСЕГДА рядом с EXE (и в onedir, и в onefile)
OUT_ROOT = Path(sys.executable).parent / "output" if getattr(sys, "frozen", False) else (APP_ROOT / "output")

# База данных рядом с exe
DB_PATH = Path(sys.executable).parent / "protocol.db" if getattr(sys, "frozen", False) else (APP_ROOT / "protocol.db")

# ==================== ПЛАТЁЖНЫЕ РЕКВИЗИТЫ ====================

PAYMENT = {
    "payment_kpp": "784201001",
    "payment_inn": "7830002600",
    "payment_oktmo": "40334000",
    "payment_account": "03100643000000017200",
    "payment_bik": "014030106",
    "payment_corr": "40102810945370000005",
    "payment_kbk": "18811601181019000140",
}

# ==================== УИН (Уникальный идентификатор начисления) ====================

UIN_STATIC_HEAD = "1888037825005"  # 13-значная "голова"
UIN_TAIL_DIGITS = 6                # берём последние 6 цифр из номера протокола

# ==================== КОНФИГУРАЦИЯ СТАТЕЙ ====================

ARTICLE_CFG = {
    "18.8-3.1": {
        "title": "18.8 ч.3.1 — уклонение от выезда",
        "article_number": "18.8",
        "article_part": "3.1",
        "files": [
            "ПОСТАНОВЛЕНИЕ 18.8-3.1 САМОВЫЕЗД.docx",
            "ПОСТАНОВЛЕНИЕ 18.8-3.1 ВЫДВОРЕНИЕ.docx",
        ],
        "visible_extra": {"migration_purpose", "evasion_date", "patent_type", "work_patent_status"},
    },
    "18.8-5": {
        "title": "18.8 ч.5 — повторность",
        "article_number": "18.8",
        "article_part": "5",
        "files": [
            "ПОСТАНОВЛЕНИЕ 18.8-5 САМОВЫЕЗД.docx",
            "ПОСТАНОВЛЕНИЕ 18.8-5 ВЫДВОРЕНИЕ.docx",
        ],
        "visible_extra": {"previous_admin_liability_date", "patent_type", "work_patent_status"},
    },
    "18.10-2": {
        "title": "18.10 ч.2 — незаконная трудовая деятельность",
        "article_number": "18.10",
        "article_part": "2",
        "files": [
            "ПОСТАНОВЛЕНИЕ 18.10 САМОВЫЕЗД.docx",
            "ПОСТАНОВЛЕНИЕ 18.10 ВЫДВОРЕНИЕ.docx",
        ],
        "visible_extra": {
            "offender_caught_workplace", "offender_caught_job", "offender_stated_job",
            "patent_type", "work_patent_status"
        },
    },
}

# Общие файлы (справки, ходатайства и т.д.)
# УСТАРЕЛО: Теперь рапорты и протоколы АП специфичны для каждой статьи
# Например: "РАПОРТ О ВЫЯВЛЕНИИ 18.8-3.1.docx", "ПРОТОКОЛ АП 18.8-3.1.docx"
COMMON_FILES = [
    "ОБЪЯСНЕНИЕ.docx",
    "ХОДАТАЙСТВО.docx",
    "РАСПИСКА.docx",
    "РАПОРТ ЦВСИГ.docx",
    "РАСПИСКА НАЧАЛЬНИК.docx",
    "РАСПИСКА РУССКИЙ ЯЗЫК.docx",
]

# ==================== ГРУППЫ ПОЛЕЙ ====================

# Поля протокола (даты, номера, адреса)
FIELDS_PROTOCOL = [
    "protocol_number",
    "violation_date", "violation_time",
    "offense_address",
    "delivery_date", "delivery_time",
    "detention_date", "detention_time",
    "protocol_date", "protocol_time",
    "protocol_acquaintance_date", "protocol_acquaintance_time",
    "hearing_date", "hearing_time",
    "penalty_decision_date", "penalty_decision_time",
    "penalty_amount",
]

# Поля правонарушителя
FIELDS_OFFENDER = [
    "offender_gender", "offender_marital_status",
    "offender_surname", "offender_name", "offender_patronymic", "offender_initials",
    "offender_birthdate", "offender_birthplace",
    "offender_id_document", "offender_id_document_type", "offender_id_document_series",
    "offender_id_document_number", "offender_id_document_issue_date", "offender_id_document_issued_by",
    "offender_registration", "offender_residence", "offender_citizenship",
    "offender_workplace", "offender_jobtitle", "offender_children",
    "offender_admin_history", "offender_criminal_history",
    "arrival_date", "arrival_checkpoint", "migration_registration_status", "migration_registration_address",
    "migration_purpose", "evasion_date",
    "offender_caught_workplace", "offender_caught_job", "offender_stated_job",
    "patent_type", "work_patent_status",
    "attachments", "other_info", "offender_explanation", "fabula_text",
    "mitigating_circumstances", "aggravating_circumstances",
    "previous_admin_liability_date",
    # руководители (получаем из справочников)
    "chief_position", "chief_rank", "chief_surname", "chief_initials",
    "police_chief_position", "police_chief_rank", "police_chief_surname", "police_chief_initials",
    "detention_chief_position", "detention_chief_rank", "detention_chief_surname", "detention_chief_initials",
]

# Скрытые поля (в БД/контексте есть, в UI нет)
HIDDEN_FIELDS = {
    "employee_position", "police_department", "employee_department", "employee_rank", "employee_surname", "employee_initials",
    "op_unit", "umvd_unit", "cvsig_unit",
    "penalty_article_point", "penalty_article_part", "penalty_article_number",
    "penalty_decision_place_address", "penalty_decision_place_org",
    "uin", "employee_id", "manager_op_id", "manager_umvd_id", "manager_cvsig_id",
    # платёжные (в шаблонах могут не использоваться, но пробрасываем)
    "payment_kpp", "payment_inn", "payment_oktmo", "payment_account", "payment_bik", "payment_corr", "payment_kbk",
    "protocol_date_iso",
}

# Склонения ФИО
INFLECT_SUFFIXES = ["gen", "dat", "acc", "ins", "pre"]
INFLECT_PARTS = ["surname", "name", "patronymic"]
INFLECT_FIELDS = [f"offender_{p}_{s}" for p in INFLECT_PARTS for s in INFLECT_SUFFIXES]

# Все поля
ALL_FIELDS = []
for f in FIELDS_PROTOCOL + FIELDS_OFFENDER + list(HIDDEN_FIELDS):
    if f not in ALL_FIELDS:
        ALL_FIELDS.append(f)

# Добавляем поля склонений
for k in INFLECT_FIELDS:
    if k not in ALL_FIELDS:
        ALL_FIELDS.append(k)

# Игнорируем требование обязательности для скрытых полей
IGNORE_REQUIRED = set(HIDDEN_FIELDS)

# ==================== ПАДЕЖИ ====================

# Падежи для диалога подтверждения: (morph_tag, short_suffix, title, prompt)
CASES_FULL = [
    ("nomn", "nom", "Именительный", "Кто? Что?"),
    ("gent", "gen", "Родительный", "Кого? Чего?"),
    ("datv", "dat", "Дательный", "Кому? Чему?"),
    ("accs", "acc", "Винительный", "Кого? Что?"),
    ("ablt", "ins", "Творительный", "Кем? Чем?"),
    ("loct", "pre", "Предложный", "О ком? О чём?"),
]

# Падежи для отображения в диалоге (остальные скрыты, но в БД сохраняются)
CASES_VISIBLE = [
    ("nomn", "nom", "Именительный", "Кто? Что?"),
    ("gent", "gen", "Родительный", "Кого? Чего?"),
    ("datv", "dat", "Дательный", "Кому? Чему?"),
    ("accs", "acc", "Винительный", "Кого? Что?"),
]

CASES = [
    ("gent", "gen", "Родительный"),
    ("datv", "dat", "Дательный"),
    ("accs", "acc", "Винительный"),
    ("ablt", "ins", "Творительный"),
    ("loct", "pre", "Предложный")
]

# ==================== СЕМЕЙНОЕ ПОЛОЖЕНИЕ ====================

MARITAL_BY_GENDER = {
    "мужской": ["женат", "не женат", "разведён", "вдовец", "холост"],
    "женский": ["замужем", "не замужем", "разведена", "вдова", "незамужняя"],
}
