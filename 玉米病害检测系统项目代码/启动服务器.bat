@echo off
echo Starting Corn Disease Detection System...
cd /d "%~dp0"
echo Current directory: %cd%
echo.
echo If the server doesn't start, please check:
echo 1. Python is installed
echo 2. weights/best.pt exists
echo 3. All dependencies are installed (pip install -r requirements.txt)
echo.
python app.py
pause
