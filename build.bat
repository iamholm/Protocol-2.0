@echo off
chcp 65001 >nul
echo ================================================
echo Сборка АвтоПротокол в EXE
echo ================================================
echo.

echo [1/4] Удаление старых сборок...
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"
echo Готово!
echo.

echo [2/4] Сборка с PyInstaller...
pyinstaller --clean "АвтоПротокол.spec"
if errorlevel 1 (
    echo.
    echo ОШИБКА: Сборка не удалась!
    echo Проверьте, что PyInstaller установлен: pip install pyinstaller
    pause
    exit /b 1
)
echo Готово!
echo.

echo [3/5] Копирование шаблонов в dist...
xcopy /E /I /Y "templates" "dist\АвтоПротокол\templates"
echo Готово!
echo.

echo [4/5] Копирование базы данных...
copy /Y "protocol.db" "dist\АвтоПротокол\protocol.db"
echo Готово!
echo.

echo [5/5] Создание папки output...
if not exist "dist\АвтоПротокол\output" mkdir "dist\АвтоПротокол\output"
echo Готово!
echo.

echo ================================================
echo СБОРКА ЗАВЕРШЕНА!
echo ================================================
echo.
echo Программа находится в: dist\АвтоПротокол\
echo.
echo Структура:
echo   АвтоПротокол.exe      - главный файл
echo   templates\            - шаблоны документов (можно редактировать)
echo   output\               - папка для готовых документов
echo   protocol.db           - база данных
echo   _internal\            - библиотеки Python
echo.
pause
