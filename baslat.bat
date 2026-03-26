@echo off
echo =====================================
echo  Coklu-Ajan Sistemi Dashboard
echo =====================================

cd /d "%~dp0"

call venv\Scripts\activate

set /p GEMINI_API_KEY=Gemini API anahtarini girin: 

echo.
echo Dashboard baslatiliyor...
echo Tarayici otomatik acilacak.
echo Kapatmak icin bu pencereyi kapatin.
echo.

python dashboard.py

pause
