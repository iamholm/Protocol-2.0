"""
Скрипт для автоматической замены гендерно-зависимых слов в Word шаблонах.
Заменяет слова на формат с фильтром |gender(offender_gender).
"""

from docx import Document
from pathlib import Path
import re
import shutil
from datetime import datetime


# Словарь замен: pattern -> replacement
# Используем \b для границ слов где нужно
REPLACEMENTS = {
    # Местоимения
    r'\bего\b': r'{{ "его|её"|gender(offender_gender) }}',
    r'\bему\b': r'{{ "ему|ей"|gender(offender_gender) }}',
    r'\bим\b': r'{{ "им|ею"|gender(offender_gender) }}',
    r'\bей\b': r'{{ "ему|ей"|gender(offender_gender) }}',

    # Глаголы прошедшего времени
    r'\bбыл\b': r'{{ "был|была"|gender(offender_gender) }}',
    r'\bсовершил\b': r'{{ "совершил|совершила"|gender(offender_gender) }}',
    r'\bнарушил\b': r'{{ "нарушил|нарушила"|gender(offender_gender) }}',
    r'\bпокинул\b': r'{{ "покинул|покинула"|gender(offender_gender) }}',
    r'\bуклонился\b': r'{{ "уклонился|уклонилась"|gender(offender_gender) }}',
    r'\bвъехал\b': r'{{ "въехал|въехала"|gender(offender_gender) }}',
    r'\bпризнал\b': r'{{ "признал|признала"|gender(offender_gender) }}',
    r'\bраскаялся\b': r'{{ "раскаялся|раскаялась"|gender(offender_gender) }}',
    r'\bподтвердил\b': r'{{ "подтвердил|подтвердила"|gender(offender_gender) }}',
    r'\bвыполнил\b': r'{{ "выполнил|выполнила"|gender(offender_gender) }}',
    r'\bуказал\b': r'{{ "указал|указала"|gender(offender_gender) }}',

    # Причастия
    r'привлечен\b': r'{{ "привлечен|привлечена"|gender(offender_gender) }}',
    r'задержан\b(?!ного|ный)': r'{{ "задержан|задержана"|gender(offender_gender) }}',
    r'доставлен\b': r'{{ "доставлен|доставлена"|gender(offender_gender) }}',

    # Прилагательные
    r'задержанного\b': r'{{ "задержанного|задержанной"|gender(offender_gender) }}',
    r'задержанный\b': r'{{ "задержанный|задержанная"|gender(offender_gender) }}',
    r'\bвиновным\b': r'{{ "виновным|виновной"|gender(offender_gender) }}',

    # Существительные (родительный падеж)
    r'\bуроженца\b': r'{{ "уроженца|уроженки"|gender(offender_gender) }}',
    r'\bгражданина\b': r'{{ "гражданина|гражданки"|gender(offender_gender) }}',

    # Существительные (творительный падеж)
    r'\bгражданином\b': r'{{ "гражданином|гражданкой"|gender(offender_gender) }}',
}


def replace_in_paragraph(paragraph):
    """
    Заменяет текст в параграфе сохраняя форматирование.

    Стратегия:
    1. Собираем весь текст из runs
    2. Применяем замены
    3. Если текст изменился - очищаем runs и создаем новый с исходным форматированием
    """
    # Собираем полный текст параграфа
    full_text = paragraph.text

    # Применяем все замены
    new_text = full_text
    changes_made = False

    for pattern, replacement in REPLACEMENTS.items():
        old_text = new_text
        new_text = re.sub(pattern, replacement, new_text)
        if new_text != old_text:
            changes_made = True

    # Если были изменения - обновляем параграф
    if changes_made and paragraph.runs:
        # Сохраняем форматирование первого run
        first_run = paragraph.runs[0]

        # Очищаем все runs
        for run in paragraph.runs:
            run.text = ''

        # Создаем новый run с новым текстом и старым форматированием
        first_run.text = new_text

        return True

    return False


def update_template(docx_path, backup=True):
    """
    Обновляет Word шаблон, заменяя гендерные слова.

    Args:
        docx_path: Путь к .docx файлу
        backup: Создавать ли резервную копию

    Returns:
        Количество измененных параграфов
    """
    docx_path = Path(docx_path)

    # Создаем резервную копию
    if backup:
        backup_path = docx_path.with_suffix('.docx.backup_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
        shutil.copy2(docx_path, backup_path)
        print(f"  Резервная копия: {backup_path.name}")

    # Открываем документ
    doc = Document(str(docx_path))

    # Счетчик измененных параграфов
    changed_count = 0

    # Проходим по всем параграфам
    for paragraph in doc.paragraphs:
        if replace_in_paragraph(paragraph):
            changed_count += 1

    # Сохраняем документ
    doc.save(str(docx_path))

    return changed_count


def main():
    """Основная функция - обновляет все шаблоны."""

    templates_dir = Path('templates')

    # Список шаблонов для обновления (из анализа)
    templates_to_update = [
        # ПОСТАНОВЛЕНИЯ (приоритет 1)
        'ПОСТАНОВЛЕНИЕ 18.8-5 ВЫДВОРЕНИЕ.docx',
        'ПОСТАНОВЛЕНИЕ 18.8-3.1 ВЫДВОРЕНИЕ.docx',
        'ПОСТАНОВЛЕНИЕ 18.10 ВЫДВОРЕНИЕ.docx',
        'ПОСТАНОВЛЕНИЕ 18.8-5 САМОВЫЕЗД.docx',
        'ПОСТАНОВЛЕНИЕ 18.8-3.1 САМОВЫЕЗД.docx',
        'ПОСТАНОВЛЕНИЕ 18.10 САМОВЫЕЗД.docx',

        # ПРОТОКОЛЫ (приоритет 2)
        'ПРОТОКОЛ АЗ.docx',
        'ПРОТОКОЛ АП 18.8-5.docx',
        'ПРОТОКОЛ АП 18.8-3.1.docx',
        'ПРОТОКОЛ АП 18.10-2.docx',

        # ДРУГИЕ (приоритет 3)
        'КВИТАНЦИЯ.docx',
        'ХОДАТАЙСТВО.docx',
        'РАСПИСКА ПОДПИСАНТ.docx',
        'РАСПИСКА ПРЕДСЕДАТЕЛЬ.docx',
        'ОБЪЯСНЕНИЕ.docx',
    ]

    print("=" * 60)
    print("АВТОМАТИЧЕСКОЕ ОБНОВЛЕНИЕ ШАБЛОНОВ ДЛЯ ГЕНДЕРНОЙ АДАПТАЦИИ")
    print("=" * 60)
    print()

    total_changed = 0
    successful = 0
    failed = 0

    for template_name in templates_to_update:
        template_path = templates_dir / template_name

        if not template_path.exists():
            print(f"[!] ПРОПУЩЕН: {template_name} (файл не найден)")
            failed += 1
            continue

        print(f"[*] Обрабатываю: {template_name}")

        try:
            changed = update_template(template_path, backup=True)
            total_changed += changed
            successful += 1

            if changed > 0:
                print(f"  [+] Изменено параграфов: {changed}")
            else:
                print(f"  [i] Гендерные слова не найдены")

        except Exception as e:
            print(f"  [-] ОШИБКА: {e}")
            failed += 1

        print()

    # Итоги
    print("=" * 60)
    print("ИТОГИ:")
    print(f"  Успешно обновлено: {successful} файлов")
    print(f"  Ошибок: {failed}")
    print(f"  Всего изменено параграфов: {total_changed}")
    print("=" * 60)

    if successful > 0:
        print()
        print("[+] Обновление завершено!")
        print("[+] Резервные копии созданы с расширением .backup_YYYYMMDD_HHMMSS")
        print()
        print("Следующий шаг: Проверьте один из шаблонов в Word,")
        print("чтобы убедиться что форматирование сохранилось.")


if __name__ == '__main__':
    main()
