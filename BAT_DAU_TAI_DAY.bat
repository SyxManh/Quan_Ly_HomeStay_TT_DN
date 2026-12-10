@echo off
cd /d "%~dp0"
call chay_demo.bat %*
exit /b %errorlevel%
