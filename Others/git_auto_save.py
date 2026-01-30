#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Автоматическое сохранение в Git каждые N минут
Запускается в фоне и делает коммиты изменений
"""

import os
import subprocess
import time
import threading
from datetime import datetime

class GitAutoSave:
    def __init__(self, project_path, interval_minutes=5):
        self.project_path = project_path
        self.interval_seconds = interval_minutes * 60
        self.running = False
        
    def git_command(self, command):
        """Выполняет git команду"""
        try:
            result = subprocess.run(
                command, 
                cwd=self.project_path, 
                shell=True, 
                capture_output=True, 
                text=True,
                encoding='utf-8'
            )
            return result.returncode == 0, result.stdout, result.stderr
        except Exception as e:
            return False, "", str(e)
    
    def check_changes(self):
        """Проверяет есть ли изменения"""
        success, stdout, stderr = self.git_command("git status --porcelain")
        if success:
            return len(stdout.strip()) > 0
        return False
    
    def auto_commit(self):
        """Делает автоматический коммит"""
        if not self.check_changes():
            return False
            
        # Добавляем все изменения
        success, _, _ = self.git_command("git add .")
        if not success:
            return False
            
        # Создаем коммит с временной меткой
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        commit_message = f"Auto-save: {timestamp}"
        
        success, _, _ = self.git_command(f'git commit -m "{commit_message}"')
        if success:
            print(f"✅ Автосохранение: {timestamp}")
            return True
        else:
            print(f"❌ Ошибка автосохранения: {timestamp}")
            return False
    
    def start_auto_save(self):
        """Запускает автоматическое сохранение"""
        self.running = True
        print(f"🚀 Автосохранение запущено (каждые {self.interval_seconds//60} мин)")
        
        while self.running:
            try:
                self.auto_commit()
                time.sleep(self.interval_seconds)
            except KeyboardInterrupt:
                print("\n⏹️  Автосохранение остановлено")
                break
            except Exception as e:
                print(f"❌ Ошибка автосохранения: {e}")
                time.sleep(60)  # Ждем минуту при ошибке
    
    def stop_auto_save(self):
        """Останавливает автоматическое сохранение"""
        self.running = False

def main():
    project_path = r"C:\Users\dimar\Desktop\PROTOCOL v. 1.1"
    
    # Проверяем что это git репозиторий
    if not os.path.exists(os.path.join(project_path, ".git")):
        print("Инициализируем Git репозиторий...")
        auto_save = GitAutoSave(project_path)
        success, _, _ = auto_save.git_command("git init")
        if success:
            print("✅ Git репозиторий создан")
        else:
            print("❌ Ошибка создания Git репозитория")
            return
    
    # Запускаем автосохранение
    auto_save = GitAutoSave(project_path, interval_minutes=2)  # Каждые 2 минуты
    
    try:
        auto_save.start_auto_save()
    except KeyboardInterrupt:
        print("\n👋 Автосохранение остановлено пользователем")

if __name__ == "__main__":
    main()
