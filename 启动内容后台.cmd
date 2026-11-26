@echo off
cd /d "%~dp0"
set CMS_PORT=4332
set PYTHONUTF8=1
echo Open http://127.0.0.1:4332/ after the server starts.
if exist "D:\Miconda\python.exe" (
  "D:\Miconda\python.exe" -u cms\server.py
) else (
  python -u cms\server.py
)
pause
