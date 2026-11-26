@echo off
cd /d "%~dp0"
set ASTRO_TELEMETRY_DISABLED=1
echo Live preview: http://127.0.0.1:4323/zh/
echo Keep this window open. Save source files to refresh the website automatically.
where node >nul 2>nul
if %errorlevel%==0 (
  node node_modules\astro\astro.js dev --host 127.0.0.1 --port 4323 --open /zh/
) else (
  if exist "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe" (
    "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe" node_modules\astro\astro.js dev --host 127.0.0.1 --port 4323 --open /zh/
  ) else (
    echo Node.js was not found. Please install Node.js 24.
  )
)
pause
