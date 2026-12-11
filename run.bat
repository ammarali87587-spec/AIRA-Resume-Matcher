@echo off
REM AIRA launcher for Windows (double-click). First run: creates venv, installs packages, trains the model.
cd /d "%~dp0"
if not exist venv (
  echo Creating virtual environment...
  python -m venv venv
  call venv\Scripts\activate
  python -m pip install --upgrade pip
  pip install -r requirements.txt
  if not exist data\AIRA_Match_Dataset.csv python scripts\generate_dataset.py
  python scripts\train_model.py
) else (
  call venv\Scripts\activate
)
echo Starting AIRA at http://127.0.0.1:5000
start "" http://127.0.0.1:5000
python app.py
pause
