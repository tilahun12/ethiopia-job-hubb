@echo off
setlocal
cd /d "%~dp0.."
start "Ethiopia Job Hub API" cmd /k "cd /d backend && .venv\Scripts\activate && uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
timeout /t 3 >nul
start "Ethiopia Job Hub Web" cmd /k "cd /d frontend && npm run dev"
echo API: http://localhost:8000/docs
echo Web: http://localhost:3000
