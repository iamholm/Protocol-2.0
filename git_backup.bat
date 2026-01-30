@echo off
chcp 65001 >nul
echo 🔄 Git бэкап АвтоПротокол...
cd /d "C:\Users\dimar\Desktop\PROTOCOL v. 1.1"

echo 📝 Добавление изменений в Git...
git add .

echo 💾 Создание коммита...
git commit -m "Автоматический бэкап %date% %time%"

echo 🚀 Отправка в удаленный репозиторий...
git push origin main

echo ✅ Git бэкап завершен!
pause
