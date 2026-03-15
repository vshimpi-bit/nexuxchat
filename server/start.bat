@echo off
echo [NexusChat] Creating Python virtual environment...
python -m venv venv
call venv\Scripts\activate

echo [NexusChat] Installing Python dependencies...
pip install -r requirements.txt

echo [NexusChat] Starting FastAPI server...
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
