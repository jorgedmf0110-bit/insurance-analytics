@echo off
cd /d "%~dp0"
py -3.12 -m venv .venv || goto fail
.venv\Scripts\python -m pip install -r requirements.txt || goto fail
.venv\Scripts\python -m unittest -v || goto fail
start "" reports
pause
exit /b
:fail
echo Check Python 3.12 and internet access, then retry.
pause
exit /b 1
