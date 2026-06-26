@echo off
setlocal
cd /d "%~dp0"

REM Featherless endpoint + key (a normal terminal/double-click inherits the key).
set "OPENAI_BASE_URL=https://api.featherless.ai/v1"
if not defined OPENAI_API_KEY if defined FEATHERLESS_KEY set "OPENAI_API_KEY=%FEATHERLESS_KEY%"
if not defined OPENAI_API_KEY if defined FEATHERLESS_API_KEY set "OPENAI_API_KEY=%FEATHERLESS_API_KEY%"

echo ==========================================
echo    Coloring Book Prompt Generator
echo ==========================================
echo.
set "THEME="
set /p "THEME=Theme (e.g. A Day at the Carnival): "
if "%THEME%"=="" (echo No theme entered. & echo. & pause & exit /b 1)

set "STYLE=velvet-reverse"
set /p "STYLE=Style - velvet-reverse or cozy [Enter = velvet-reverse]: "
if "%STYLE%"=="" set "STYLE=velvet-reverse"

set "COUNT=12"
set /p "COUNT=Number of pages [Enter = 12]: "
if "%COUNT%"=="" set "COUNT=12"

echo.
echo Generating "%THEME%"  (%STYLE%, %COUNT% pages)...
echo.
python bookgen.py --style "%STYLE%" --theme "%THEME%" --count %COUNT%
echo.
echo Open the new file in the "books" folder.
echo.
pause
