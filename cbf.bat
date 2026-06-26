@echo off
setlocal

REM Featherless launcher for the Coloring Book Prompt Generator.
REM Forces the OpenAI-compatible path at the Featherless endpoint and
REM passes every argument straight through to generator.py.
REM Example:
REM   cbf.bat --theme "cute jungle animals" --count 5 --complexity simple

set "SCRIPT_DIR=%~dp0"
set "PY_SCRIPT=%SCRIPT_DIR%generator.py"

set "OPENAI_BASE_URL=https://api.featherless.ai/v1"

REM Map FEATHERLESS_KEY / FEATHERLESS_API_KEY to OPENAI_API_KEY so the
REM OpenAI client authenticates against Featherless.
if not defined OPENAI_API_KEY (
  if defined FEATHERLESS_KEY set "OPENAI_API_KEY=%FEATHERLESS_KEY%"
)
if not defined OPENAI_API_KEY (
  if defined FEATHERLESS_API_KEY set "OPENAI_API_KEY=%FEATHERLESS_API_KEY%"
)

if not exist "%PY_SCRIPT%" (
  echo ERROR: "%PY_SCRIPT%" was not found.
  exit /b 1
)

python "%PY_SCRIPT%" %*
exit /b %ERRORLEVEL%
