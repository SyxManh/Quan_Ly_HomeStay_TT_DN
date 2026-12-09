@echo off
cd /d "%~dp0"
py -3 -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env copy .env.example .env
echo.
echo Da cai dat thu vien.
echo Hay sua DB_PASSWORD trong file .env, sau do import database\schema.sql bang MySQL Workbench.
pause
