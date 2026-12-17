@echo off
where py >nul 2>&1
if %ERRORLEVEL%==0 (
    py -3 "%~dp0tools\setup.py"
    exit /b %ERRORLEVEL%
)
python "%~dp0tools\setup.py"
exit /b %ERRORLEVEL%
