@echo off
cd /d "%~dp0backend"

if not exist ".env" (
    copy .env.example .env
    echo Created .env from .env.example - please add your ANTHROPIC_API_KEY
    pause
    exit /b
)

if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat
echo Installing dependencies...
pip install -r requirements.txt

echo Starting backend on http://localhost:8000
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
