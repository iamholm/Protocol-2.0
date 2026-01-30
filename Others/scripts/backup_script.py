#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Автоматический бэкап проекта АвтоПротокол
Создает архив с датой и временем
"""

import os
import shutil
import zipfile
from datetime import datetime
import sys

def create_backup():
    """Создает бэкап проекта"""
    
    # Путь к проекту
    project_path = r"C:\Users\dimar\Desktop\PROTOCOL v. 1.1"
    
    # Папка для бэкапов
    backup_folder = r"C:\Users\dimar\Desktop\PROTOCOL_Backups"
    
    # Создаем папку для бэкапов если не существует
    if not os.path.exists(backup_folder):
        os.makedirs(backup_folder)
        print(f"Создана папка для бэкапов: {backup_folder}")
    
    # Имя архива с датой и временем
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"АвтоПротокол_Backup_{timestamp}.zip"
    backup_path = os.path.join(backup_folder, backup_name)
    
    # Файлы и папки для исключения из бэкапа
    exclude_dirs = {
        '__pycache__',
        'build',  # Папка компиляции
        'dist',   # Папка готового приложения
        'PROTOCOL_Backups'  # Сами бэкапы (чтобы не копировать самих себя)
    }
    
    exclude_files = {
        '*.pyc',
        '*.pyo',
        'nul'  # Специальный файл Windows
    }
    
    print(f"Создание бэкапа: {backup_name}")
    
    try:
        with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(project_path):
                # Исключаем ненужные папки
                dirs[:] = [d for d in dirs if d not in exclude_dirs]
                
                for file in files:
                    # Проверяем расширение файла и исключаем специальные файлы
                    if any(file.endswith(ext.replace('*', '')) for ext in exclude_files):
                        continue
                    if file in exclude_files:
                        continue
                    
                    file_path = os.path.join(root, file)
                    arc_path = os.path.relpath(file_path, project_path)
                    
                    try:
                        zipf.write(file_path, arc_path)
                        print(f"  {arc_path}")
                    except Exception as e:
                        print(f"  Ошибка с файлом {arc_path}: {e}")
        
        # Размер архива
        size_mb = os.path.getsize(backup_path) / (1024 * 1024)
        print(f"Бэкап создан: {backup_path}")
        print(f"Размер: {size_mb:.2f} MB")
        
        # Удаляем старые бэкапы (оставляем последние 10)
        cleanup_old_backups(backup_folder)
        
        return backup_path
        
    except Exception as e:
        print(f"Ошибка создания бэкапа: {e}")
        return None

def cleanup_old_backups(backup_folder, keep_count=10):
    """Удаляет старые бэкапы, оставляя только последние"""
    try:
        backup_files = []
        for file in os.listdir(backup_folder):
            if file.startswith("АвтоПротокол_Backup_") and file.endswith(".zip"):
                file_path = os.path.join(backup_folder, file)
                backup_files.append((file_path, os.path.getmtime(file_path)))
        
        # Сортируем по дате создания (новые в конце)
        backup_files.sort(key=lambda x: x[1])
        
        # Удаляем старые бэкапы
        if len(backup_files) > keep_count:
            files_to_delete = backup_files[:-keep_count]
            for file_path, _ in files_to_delete:
                os.remove(file_path)
                print(f"Удален старый бэкап: {os.path.basename(file_path)}")
                
    except Exception as e:
        print(f"Ошибка очистки старых бэкапов: {e}")

if __name__ == "__main__":
    print("Запуск автоматического бэкапа...")
    backup_path = create_backup()
    
    if backup_path:
        print(f"\nБэкап успешно создан!")
        print(f"Расположение: {backup_path}")
    else:
        print("\nОшибка создания бэкапа!")
        sys.exit(1)
