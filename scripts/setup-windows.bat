@echo off
setlocal
cd /d "%~dp0.."
echo === Ethiopia Job Hub setup ===
where py >nul 2>nul || (echo Python 3.11+ is required & pause & exit /b 1)
where node >nul 2>nul || (echo Node.js 20+ is required & pause & exit /b 1)
cd backend
py -3 -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env copy .env.example .env
cd ..\frontend
call npm install
cd ..
echo Setup complete. Edit backend\.env and frontend\.env.local before running.
pause
