# utils.py
# -*- coding: utf-8 -*-
"""
Утилитарные функции: УИН, склонение ФИО, валидация, парсинг дат
"""
import re
import datetime
import zipfile
from pathlib import Path
from config import UIN_STATIC_HEAD, UIN_TAIL_DIGITS, CASES, ARTICLE_CFG, BASE_DIR, COMMON_FILES, ALL_FIELDS, IGNORE_REQUIRED

# ==================== МОРФОЛОГИЯ ====================

# Инициализация морфологического анализатора
try:
    import pymorphy3 as _pymorph
    MORPH = _pymorph.MorphAnalyzer()
except Exception:
    try:
        import pymorphy2 as _pymorph
        MORPH = _pymorph.MorphAnalyzer()
    except Exception:
        MORPH = None


def _gram_gender(g: str | None) -> set:
    """Преобразует пол в граммемы pymorphy"""
    if not g:
        return set()
    g = g.strip().lower()
    if g.startswith("м"):
        return {"masc"}
    if g.startswith("ж"):
        return {"femn"}
    return set()


def _pick_parse(word: str, prefer: str | None):
    """Выбирает лучший разбор слова с приоритетом на тип (Surn/Name/Patr)"""
    if MORPH is None:
        return None
    ps = MORPH.parse(word)
    if not ps:
        return None
    if prefer:
        for p in ps:
            if prefer in str(p.tag):  # Surn/Name/Patr
                return p
    return ps[0]


def _preserve_caps(src: str, dst: str) -> str:
    """Сохранить стиль регистра как в исходном слове"""
    if not dst:
        return dst
    if src.isupper():
        return dst.upper()
    if src[:1].isupper():
        return dst[:1].upper() + dst[1:]
    return dst


def _inflect_one(word: str, gram: str, gender: str | None, prefer: str | None):
    """Склонить одно слово и сохранить регистр исходного"""
    if not word or MORPH is None:
        return word
    # Грубая эвристика неизменяемых фамилий на гласную (иностранные)
    if word[0].isupper() and word[-1] in "оеиуюыэOEIUY":
        return word
    p = _pick_parse(word, prefer)
    if not p:
        return word
    grams = {gram, "sing"} | _gram_gender(gender)
    inf = p.inflect(grams)
    out = inf.word if inf else word
    return _preserve_caps(word, out)


def suggest_fio_cases(surname: str, name: str, patr: str, gender: str | None):
    """Автоподсказки Ф/И/О по падежам. Именительный берём как введено"""
    out = {}
    for gram, suf, _title in CASES:
        out[f"offender_surname_{suf}"] = _inflect_one(surname, gram, gender, "Surn") if gram != "nomn" else surname
        out[f"offender_name_{suf}"] = _inflect_one(name, gram, gender, "Name") if gram != "nomn" else name
        out[f"offender_patronymic_{suf}"] = _inflect_one(patr, gram, gender, "Patr") if gram != "nomn" else patr
    return out


# ==================== УИН (Уникальный идентификатор начисления) ====================

def _uin_check_digit_numeric(first19: str) -> str:
    """Контрольная цифра: веса 1..10 (циклом), mod 11; если 10 — повтор со сдвигом (3..10,1,2); если снова 10 — 0"""
    def mod11(shift: int) -> int:
        s = 0
        for i, ch in enumerate(first19):
            w = ((i + shift) % 10) + 1
            s += int(ch) * w
        return s % 11
    r = mod11(0)
    if r == 10:
        r = mod11(2)
        if r == 10:
            r = 0
    return str(r)


def calc_uin_from_protocol(protocol_number: str) -> str:
    """УИН = <голова> + <последние 6 цифр № протокола с нулями слева> + контрольная"""
    if not protocol_number:
        return ""
    digits = re.sub(r"\D", "", str(protocol_number))
    tail = digits[-UIN_TAIL_DIGITS:].rjust(UIN_TAIL_DIGITS, "0")
    first19 = UIN_STATIC_HEAD + tail
    return first19 + _uin_check_digit_numeric(first19)


# ==================== УТИЛИТЫ ПАРСИНГА ====================

def sanitize_filename(s: str) -> str:
    """Очищает имя файла от недопустимых символов"""
    s = (s or "").strip()
    s = re.sub(r"[\\/:\*\?\"<>\|]", "_", s)
    return re.sub(r"\s+", " ", s).strip() or "NONAME"


def parse_ddmmyyyy_to_iso(value: str | None) -> str | None:
    """Преобразует дату из формата ДД.ММ.ГГГГ в ISO (YYYY-MM-DD)"""
    if not value:
        return None
    match = re.fullmatch(r"(\d{2})\.(\d{2})\.(\d{4})", value.strip())
    if not match:
        return None
    return f"{match.group(3)}-{match.group(2)}-{match.group(1)}"


def normalize_person_field(value: str | None) -> str:
    """Нормализует поле с данными о человеке (удаляет лишние пробелы)"""
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def compute_initials(name, patronymic):
    """Вычисляет инициалы из имени и отчества"""
    n = (name or "").strip()
    p = (patronymic or "").strip()
    return f"{n[:1]+'.' if n else ''}{p[:1]+'.' if p else ''}"


def _gender_key(s: str) -> str:
    """Определяет ключ пола для выбора семейного положения"""
    s = (s or "").strip().lower()
    return "женский" if s.startswith("ж") else "мужской"


# ==================== ПОИСК ПЛЕЙСХОЛДЕРОВ В DOCX ====================

def discover_placeholders_in_docx(path: Path) -> set:
    """
    Находит все плейсхолдеры {{ field_name }} в docx-файле.

    Новая реализация: собирает весь текст документа (что автоматически
    склеивает разбитые Word'ом XML-элементы), затем находит все плейсхолдеры
    через regex. Поддерживает фильтры Jinja2 (например {{var|lowfirst}}).

    Проблема старого подхода: Word разбивает текст {{variable}} на несколько
    <w:t> элементов, что приводило к пропуску большинства плейсхолдеров.
    """
    from docx import Document

    names = set()
    try:
        doc = Document(str(path))

        # Собираем весь текст из всех параграфов
        # paragraph.text автоматически склеивает разбитые XML элементы
        full_text = '\n'.join([paragraph.text for paragraph in doc.paragraphs])

        # Ищем плейсхолдеры в формате {{variable}} или {{variable|filter}}
        # Regex: {{ + пробелы + имя переменной + опционально |filter + пробелы + }}
        pattern = r'\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*(?:\|[a-zA-Z_][a-zA-Z0-9_]*)?)\s*\}\}'

        for match in re.finditer(pattern, full_text):
            placeholder = match.group(1)
            # Убираем фильтр, оставляем только имя переменной
            if '|' in placeholder:
                placeholder = placeholder.split('|')[0]
            names.add(placeholder)

    except Exception:
        pass

    return names


def required_fields_for_article(article_key: str) -> set:
    """Возвращает список обязательных полей для статьи (на основе плейсхолдеров в шаблонах)"""
    cfg = ARTICLE_CFG[article_key]
    files = [BASE_DIR / fn for fn in cfg["files"]] + [BASE_DIR / fn for fn in COMMON_FILES]
    req = set()
    for f in files:
        if f.exists():
            req |= discover_placeholders_in_docx(f)
    req.discard("penalty_article_number")
    req.discard("penalty_article_part")
    return req


# ==================== ВАЛИДАЦИЯ ====================

def can_print_package(article_key: str, fields: dict) -> tuple[bool, str]:
    """
    Проверяет возможность печати пакета для данной статьи.
    Возвращает (True, "") или (False, "сообщение об ошибке")
    """
    if article_key == "18.8-5":
        # Требуется дата предыдущего привлечения
        prev_date_str = fields.get("previous_admin_liability_date", "").strip()
        if not prev_date_str or "_" in prev_date_str:
            return False, "Для 18.8 ч.5 (повторность) требуется заполнить 'Дата пред. привлечения (≤1 год)'"

        # Проверить, что разница с датой нарушения ≤ 365 дней
        viol_date_str = fields.get("violation_date", "").strip()
        if viol_date_str and "_" not in viol_date_str:
            try:
                prev_date = datetime.datetime.strptime(prev_date_str, "%d.%m.%Y").date()
                viol_date = datetime.datetime.strptime(viol_date_str, "%d.%m.%Y").date()
                delta = (viol_date - prev_date).days
                if delta > 365:
                    return False, f"Дата предыдущего привлечения старше 1 года ({delta} дней). Повторность не применима."
            except (ValueError, OverflowError):
                pass  # Некорректные даты - не блокируем, но предупредим

    elif article_key == "18.8-3.1":
        # Обязательны: цель въезда, мигр. учёт, дата уклонения или дата прибытия
        purpose = fields.get("migration_purpose", "").strip()
        mig_status = fields.get("migration_registration_status", "").strip()
        evasion = fields.get("evasion_date", "").strip()
        arrival = fields.get("arrival_date", "").strip()

        missing = []
        if not purpose:
            missing.append("Цель въезда (по мигр. карте)")
        if not mig_status:
            missing.append("Мигр. учёт — статус")
        if (not evasion or "_" in evasion) and (not arrival or "_" in arrival):
            missing.append("Дата уклонения от выезда или Дата прибытия в РФ")

        if missing:
            return False, "Для 18.8 ч.3.1 не хватает данных:\n" + "\n".join(f"- {x}" for x in missing)

    elif article_key == "18.10-2":
        # Предупреждение если патент оформлен и работа совпадает с видом
        patent_status = fields.get("work_patent_status", "").strip()
        if patent_status == "оформил":
            # Это просто предупреждение, не блокируем
            pass

    return True, ""


# ==================== ВСПОМОГАТЕЛЬНЫЕ ====================

def copy_to_explanation(fields: dict, explanation_widget):
    """Дописывает в объяснение информацию о застигнутой работе"""
    caught_job = fields.get("offender_caught_job", "").strip()
    stated_job = fields.get("offender_stated_job", "").strip()

    lines = []
    if caught_job:
        lines.append(f"Застигнут работающим: {caught_job}.")
    if stated_job:
        lines.append(f"Со слов указал, что работает: {stated_job}.")

    if lines:
        current = explanation_widget.get("1.0", "end-1c")
        if current.strip():
            current += "\n"
        current += "\n".join(lines)
        explanation_widget.delete("1.0", "end")
        explanation_widget.insert("1.0", current)


def resolve_sign_officer(decision_type: str, op_data: dict, umvd_data: dict) -> dict:
    """
    Возвращает единого подписанта для постановления.
    op_data/umvd_data: {position, rank, surname, initials}
    """
    if decision_type == "self_leave":
        # Самовыезд - подписывает начальник ОП
        return {
            "sign_position": op_data.get("position", ""),
            "sign_rank": op_data.get("rank", ""),
            "sign_surname": op_data.get("surname", ""),
            "sign_initials": op_data.get("initials", "")
        }
    else:
        # Выдворение - подписывает начальник УМВД
        return {
            "sign_position": umvd_data.get("position", ""),
            "sign_rank": umvd_data.get("rank", ""),
            "sign_surname": umvd_data.get("surname", ""),
            "sign_initials": umvd_data.get("initials", "")
        }
