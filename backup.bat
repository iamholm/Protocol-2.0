@echo off
chcp 65001 >nul
echo 🚀 Запуск автоматического бэкапа АвтоПротокол...
cd /d "C:\Users\dimar\Desktop\PROTOCOL v. 1.1"
python backup_script.py
pause
