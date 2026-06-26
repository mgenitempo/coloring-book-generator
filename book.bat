@echo off
setlocal
REM Coloring-book prompt-package generator launcher.
REM Usage:  book --style velvet-reverse --theme "A Day at the Carnival" [--count 12]
REM Writes one markdown file to .\books\<theme>.md

cd /d "%~dp0"

REM Point at Featherless and map the key (works from any terminal that has it).
set "OPENAI_BASE_URL=https://api.featherless.ai/v1"
if not defined OPENAI_API_KEY if defined FEATHERLESS_KEY set "OPENAI_API_KEY=%FEATHERLESS_KEY%"
if not defined OPENAI_API_KEY if defined FEATHERLESS_API_KEY set "OPENAI_API_KEY=%FEATHERLESS_API_KEY%"

if "%~1"=="" (
  echo Usage: book --style ^<name^> --theme "Your Theme" [--count 12]
  echo Available styles: velvet-reverse, cozy
  exit /b 1
)

python bookgen.py %*
exit /b %ERRORLEVEL%
