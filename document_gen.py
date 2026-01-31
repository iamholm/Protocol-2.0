# document_gen.py
# -*- coding: utf-8 -*-
"""
Модуль для рендеринга документов Word из шаблонов с использованием Jinja2
"""
import re
from pathlib import Path
from docxtpl import DocxTemplate, InlineImage
from jinja2 import Environment, Undefined
from docx.shared import Mm
import qrcode
from io import BytesIO

# Попытка подключить pymorphy3, затем pymorphy2
try:
    import pymorphy3 as _pymorph
    _MORPH = _pymorph.MorphAnalyzer()
except Exception:
    try:
        import pymorphy2 as _pymorph
        _MORPH = _pymorph.MorphAnalyzer()
    except Exception:
        _MORPH = None


# ==================== МЯГКОЕ ПОВЕДЕНИЕ ДЛЯ ПУСТЫХ ПЛЕЙСХОЛДЕРОВ ====================

class SoftUndef(Undefined):
    """Не выбрасывает ошибку при пустых плейсхолдерах, возвращает пустую строку"""
    def _fail_with_undefined_error(self, *args, **kwargs):
        return ""


# ==================== УТИЛИТЫ РЕГИСТРА ====================

def capfirst(s) -> str:
    """Первая буква заглавная"""
    if s is None:
        return ""
    s = str(s)
    return (s[:1].upper() + s[1:]) if s else ""


def lowfirst(s) -> str:
    """Первая буква строчная"""
    if s is None:
        return ""
    s = str(s)
    return (s[:1].lower() + s[1:]) if s else ""


def _keep_caps(src: str, inflected: str) -> str:
    """Сохраняет регистр исходного слова в склонённом"""
    if not inflected:
        return inflected
    if src.isupper():
        return inflected.upper()
    if src[:1].isupper():
        return inflected[:1].upper() + inflected[1:]
    return inflected


# ==================== МОРФОЛОГИЯ ====================

_CASE_MAP = {
    "nom": "nomn", "nomn": "nomn",
    "gen": "gent", "gent": "gent",
    "dat": "datv", "datv": "datv",
    "acc": "accs", "accs": "accs",
    "ins": "ablt", "ablt": "ablt",
    "pre": "loct", "loct": "loct",
}

_VOWELS_INDECL = set("оеиуюыэOEIUY")  # простая эвристика для неизменяемых фамилий/заимствований


def _g_from_gender(g: str | None) -> set:
    """Преобразует пол в граммемы"""
    g = (g or "").strip().lower()
    if g.startswith("м"):
        return {"masc"}
    if g.startswith("ж"):
        return {"femn"}
    return set()


def _choose_parse(word: str, prefer: str | None = None):
    """Выбрать лучший разбор; если есть prefer ('Surn'/'Name'/'Patr') — берём его"""
    if _MORPH is None:
        return None, None
    parses = _MORPH.parse(word)
    if not parses:
        return None, None
    if prefer:
        for p in parses:
            tag = str(p.tag)
            if prefer in tag:  # 'Surn' / 'Name' / 'Patr'
                return p, tag
    # иначе — первый (с наибольшей вероятностью)
    p = parses[0]
    return p, str(p.tag)


def _inflect_one(word: str, gram: str, gender: str | None = None, prefer: str | None = None, force_sing=True):
    """Склонить одно слово с приоритетом prefer (напр., фамилия)"""
    if not word or _MORPH is None:
        return word
    # простая эвристика неизменяемости (иностранные фамилии «на гласную»)
    if word[-1] in _VOWELS_INDECL and word[0].isupper():
        return word
    p, tag = _choose_parse(word, prefer=prefer)
    if not p:
        return word
    grams = {_CASE_MAP.get(gram, gram)}
    if force_sing:
        grams.add("sing")
    grams |= _g_from_gender(gender)
    inf = p.inflect(grams)
    if not inf:
        return word
    return _keep_caps(word, inf.word)


# ==================== ФИЛЬТРЫ ДЛЯ ПРОИЗВОЛЬНОГО РУССКОГО ТЕКСТА ====================

def _ru_inflect_text(text: str, gram: str) -> str:
    """Склоняет произвольный русский текст (фразы) по падежу"""
    if not text or _MORPH is None:
        return text or ""
    tokens = re.findall(r"[А-Яа-яЁёA-Za-z0-9-]+|[^\w\s]|[\s]+", str(text))
    out = []
    for tok in tokens:
        if re.fullmatch(r"[А-Яа-яЁё-]+", tok):
            parts = tok.split("-")
            new_parts = []
            for part in parts:
                # если похоже на имя собственное (первая заглавная) — пробуем предпочесть Name/Surn
                prefer = "Surn" if part[0].isupper() else None
                new_parts.append(_inflect_one(part, gram, gender=None, prefer=prefer, force_sing=False))
            out.append("-".join(new_parts))
        else:
            out.append(tok)
    return "".join(out)


# ==================== ФИЛЬТРЫ ДЛЯ ФИО ====================

def ru_surn(s, case="gent", gender=None):
    """Склонение фамилии"""
    return _inflect_one(str(s or ""), case, gender=gender, prefer="Surn", force_sing=True)


def ru_name(s, case="gent", gender=None):
    """Склонение имени"""
    return _inflect_one(str(s or ""), case, gender=gender, prefer="Name", force_sing=True)


def ru_patr(s, case="gent", gender=None):
    """Склонение отчества"""
    return _inflect_one(str(s or ""), case, gender=gender, prefer="Patr", force_sing=True)


# Глобальные функции для полного ФИО: {{ fio_gen(surname, name, patronymic, gender) }}
def _fio_case(sur, nam, pat, case="gent", gender=None):
    """Склоняет полное ФИО по падежу"""
    parts = []
    if sur:
        parts.append(ru_surn(sur, case, gender))
    if nam:
        parts.append(ru_name(nam, case, gender))
    if pat:
        parts.append(ru_patr(pat, case, gender))
    return " ".join(parts).strip()


# ==================== КОРОТКИЕ ФИЛЬТРЫ ПАДЕЖЕЙ ДЛЯ ОБЫЧНЫХ ФРАЗ ====================

def ru_nom(s):
    return _ru_inflect_text(s, "nomn")


def ru_gen(s):
    return _ru_inflect_text(s, "gent")


def ru_dat(s):
    return _ru_inflect_text(s, "datv")


def ru_acc(s):
    return _ru_inflect_text(s, "accs")


def ru_ins(s):
    return _ru_inflect_text(s, "ablt")


def ru_pre(s):
    return _ru_inflect_text(s, "loct")


# ==================== ФИЛЬТР ГЕНДЕРНОЙ АДАПТАЦИИ ====================

def gender(value: str, gender_value: str | None = None) -> str:
    """
    Jinja2 фильтр для выбора гендерной формы слова.

    Args:
        value: Строка в формате "мужская_форма|женская_форма"
        gender_value: Пол из offender_gender ("мужской" или "женский")

    Returns:
        Соответствующая форма слова

    Examples:
        {{ "его|её"|gender(offender_gender) }}  → "её" если пол женский
        {{ "был|была"|gender(offender_gender) }} → "была" если пол женский
        {{ "задержан|задержана"|gender(offender_gender) }} → "задержана" если пол женский
    """
    # Разбиваем по разделителю
    parts = value.split("|")

    # Если нет разделителя или неправильный формат - возвращаем как есть
    if len(parts) != 2:
        return value

    male_form, female_form = parts

    # Определяем пол
    if not gender_value:
        return male_form  # По умолчанию мужской род

    gender_clean = gender_value.strip().lower()

    # Если женский пол - возвращаем женскую форму
    if gender_clean.startswith("ж"):  # "женский"
        return female_form
    else:
        return male_form


# ==================== ГЕНЕРАЦИЯ QR-КОДА ====================

def generate_payment_qr(ctx: dict, tpl) -> InlineImage:
    """
    Генерирует QR-код для платежа по штрафу

    Args:
        ctx: Контекст с данными карточки
        tpl: DocxTemplate объект для создания InlineImage

    Returns:
        InlineImage с QR-кодом
    """
    # Формируем строку для QR-кода согласно ГОСТ Р 56042-2014
    qr_data = (
        "ST00012|"
        "Name=УФК по г. Санкт-Петербургу (ГУ МВД России по г. Санкт-Петербургу и Ленинградской области)|"
        "PersonalAcc=03100643000000017200|"
        "BankName=Северо-Западное ГУ Банка России//УФК по г. Санкт-Петербургу г. Санкт-Петербург|"
        "BIC=014030106|"
        "CorrespAcc=40102810945370000005|"
        f"Sum={ctx.get('penalty_amount', '0')}00|"  # Сумма в копейках
        f"Purpose=Административный штраф {ctx.get('op_unit', '')}|"
        "PayeeINN=7830002600|"
        "PayerINN=00000000000|"
        "DrawerStatus=00|"
        "KPP=784201001|"
        "CBC=18811601181019000140|"
        "OKTMO=40334000|"
        f"LastName={ctx.get('offender_surname', '')}|"
        f"FirstName={ctx.get('offender_name', '')}|"
        f"MiddleName={ctx.get('offender_patronymic', '')}|"
        f"PayerAddress={ctx.get('offender_residence', '')}|"
        f"uin={ctx.get('uin', '')}"
    )

    # Создаём QR-код
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=1,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)

    # Генерируем изображение
    img = qr.make_image(fill_color="black", back_color="white")

    # Сохраняем в BytesIO
    img_io = BytesIO()
    img.save(img_io, format='PNG')
    img_io.seek(0)

    # Создаём InlineImage для вставки в документ
    return InlineImage(tpl, img_io, width=Mm(40))


# ==================== РЕНДЕРИНГ DOCX ====================

def render_docx(tpl_path: Path, ctx: dict, out_path: Path):
    """
    Рендерит Word-документ из шаблона с подстановкой данных

    Args:
        tpl_path: Путь к шаблону .docx
        ctx: Контекст данных (словарь)
        out_path: Путь для сохранения результата
    """
    # Создаём Jinja2 Environment с кастомными фильтрами
    env = Environment(undefined=SoftUndef, autoescape=False)

    # Регистрируем фильтры для регистра
    env.filters["capfirst"] = capfirst
    env.filters["lowfirst"] = lowfirst

    # Регистрируем фильтры для склонения фраз
    env.filters["ru_nom"] = ru_nom
    env.filters["ru_gen"] = ru_gen
    env.filters["ru_dat"] = ru_dat
    env.filters["ru_acc"] = ru_acc
    env.filters["ru_ins"] = ru_ins
    env.filters["ru_pre"] = ru_pre

    # Регистрируем фильтр для гендерной адаптации
    env.filters["gender"] = gender

    # Регистрируем фильтры для ФИО
    env.filters["ru_surn"] = ru_surn
    env.filters["ru_name"] = ru_name
    env.filters["ru_patr"] = ru_patr

    # Регистрируем глобальные функции для полного ФИО
    env.globals.update({
        "fio_nom": lambda s, n, p, g=None: _fio_case(s, n, p, "nomn", g),
        "fio_gen": lambda s, n, p, g=None: _fio_case(s, n, p, "gent", g),
        "fio_dat": lambda s, n, p, g=None: _fio_case(s, n, p, "datv", g),
        "fio_acc": lambda s, n, p, g=None: _fio_case(s, n, p, "accs", g),
        "fio_ins": lambda s, n, p, g=None: _fio_case(s, n, p, "ablt", g),
        "fio_pre": lambda s, n, p, g=None: _fio_case(s, n, p, "loct", g),
    })

    # Рендерим документ
    tpl = DocxTemplate(str(tpl_path))

    # Добавляем QR-код для квитанции
    if 'КВИТАНЦИЯ' in str(tpl_path).upper() or 'КВИТАНЦИЯ' in str(out_path).upper():
        try:
            ctx['QR'] = generate_payment_qr(ctx, tpl)
        except Exception as e:
            ctx['QR'] = ""
            print(f"Ошибка генерации QR-кода: {e}")

    tpl.render(ctx, jinja_env=env)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tpl.save(str(out_path))
