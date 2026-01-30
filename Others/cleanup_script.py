# -*- coding: utf-8 -*-
"""
Скрипт очистки main_refactored.py от лишних элементов 18.10-2
"""
import re

def cleanup_main_refactored():
    with open('main_refactored.py', 'r', encoding='utf-8') as f:
        content = f.read()

    original_length = len(content)

    # 1. Удаляем лишние поля из UI для 18.10-2
    # Ищем и удаляем блок от "# Тип нарушения (выпадающий список)" до "# Старые поля (для совместимости)"
    pattern1 = r'            # Тип нарушения \(выпадающий список\).*?            # Старые поля \(для совместимости\)\n'
    content = re.sub(pattern1, '', content, flags=re.DOTALL)
    print("[OK] Удалены лишние поля UI (Тип нарушения, Тип визы, детали и т.д.)")

    # 2. Удаляем старые поля "Патент" и "Патент на работу"
    pattern2 = r'            put\("Патент \(курьер/дворник/нет патента\)", "patent_type".*?\n.*?rL \+= 1\n'
    content = re.sub(pattern2, '', content, flags=re.DOTALL)

    pattern3 = r'            put\("Патент на работу", "work_patent_status".*?\n.*?rL \+= 1\n'
    content = re.sub(pattern3, '', content, flags=re.DOTALL)
    print("[OK] Удалены старые поля Патент")

    # 3. Удаляем метод _on_preset_selected
    pattern4 = r'    def _on_preset_selected\(self, event=None\):.*?(?=\n    # ----- Пресеты для 18\.10 ч\.2 -----|\n    def [a-z_]+\(self)'
    content = re.sub(pattern4, '', content, flags=re.DOTALL)
    print("[OK] Удалён метод _on_preset_selected")

    # 4. Удаляем все методы пресетов (_preset_patent_absent и т.д.)
    pattern5 = r'    # ----- Пресеты для 18\.10 ч\.2 -----.*?(?=\n    def _addr_offense_dialog)'
    content = re.sub(pattern5, '', content, flags=re.DOTALL)
    print("[OK] Удалены все методы пресетов (_preset_*)")

    # 5. Удаляем предупреждение ЕАЭС из _on_citizenship_select
    pattern6 = r'            # Если статья 18\.10-2 и категория ЕАЭС - показываем предупреждение.*?            \)'
    content = re.sub(pattern6, '', content, flags=re.DOTALL)
    print("[OK] Удалено предупреждение ЕАЭС")

    # Сохраняем
    with open('main_refactored.py', 'w', encoding='utf-8') as f:
        f.write(content)

    new_length = len(content)
    removed = original_length - new_length
    print(f"\n[DONE] Очистка завершена. Удалено {removed} символов ({removed // 1024}KB)")
    return True

if __name__ == '__main__':
    cleanup_main_refactored()
