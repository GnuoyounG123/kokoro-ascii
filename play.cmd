@echo off
setlocal
if defined KOKORO_PY (
  "%KOKORO_PY%" -B "%~dp0player.py" %*
) else (
  py -3 --version >nul 2>&1
  if errorlevel 1 (
    python -B "%~dp0player.py" %*
  ) else (
    py -3 -B "%~dp0player.py" %*
  )
)
if errorlevel 1 (
  echo Use Windows Terminal with Python 3.10 or newer.
  pause
  exit /b 1
)
