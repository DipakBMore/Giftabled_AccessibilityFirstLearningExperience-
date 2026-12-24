@echo off
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
%PY% -c "import sys" >nul 2>&1 && goto :install

set "CHECK=import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)"
set "BASE=%LocalAppData%\Programs\Python\Python312\python.exe"
"%BASE%" -c "%CHECK%" >nul 2>&1 && goto :venv
set "BASE=python"
python -c "%CHECK%" >nul 2>&1 && goto :venv

echo Python was not found. Installing Python 3.12...
winget --version >nul 2>&1 || goto :nowinget
winget install -e --id Python.Python.3.12 --scope user
set "BASE=%LocalAppData%\Programs\Python\Python312\python.exe"
"%BASE%" -c "%CHECK%" >nul 2>&1 || goto :nowinget

:venv
echo Creating the project environment...
"%BASE%" -m venv --clear .venv || goto :fail

:install
echo Installing requirements. This can take several minutes...
%PY% -m pip install -r requirements.txt || goto :fail
%PY% -m alembic -c backend/alembic.ini upgrade head || goto :fail
start "LearnAble back end" cmd /k %PY% -m uvicorn backend.main:app
%PY% -m streamlit run frontend/app.py
pause
exit /b

:nowinget
echo Python could not be installed automatically.
echo Install Python 3.12 from https://www.python.org/downloads/
echo Tick "Add python.exe to PATH", then run this file again.
pause
exit /b 1

:fail
echo Setup failed. Copy the error shown above.
pause
exit /b 1
