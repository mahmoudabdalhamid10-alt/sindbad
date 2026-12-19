@echo off
chcp 65001 >nul
setlocal
title Sindbad - local demo

rem =====================================================================
rem  Sindbad local run / تشغيل سندباد على الجهاز
rem  Double-click this file only. It works from any folder and any drive.
rem  Keep the black window open while the demo runs: it IS the server.
rem =====================================================================

cd /d "%~dp0"
set "HERE=%~dp0"
if "%HERE:~-1%"=="\" set "HERE=%HERE:~0,-1%"

echo.
echo  ===============================================================
echo    سندباد  -  تشغيل محلي على الجهاز
echo    Sindbad  -  local run on this computer
echo  ===============================================================
echo.

rem ---- 1) Python 3.10 or newer? -------------------------------------
set "PY="
py -3 -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  python -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  echo  [!] بايثون مش متثبت على الجهاز - لازم بايثون 3.10 أو أحدث.
  echo      Python 3.10+ is required and was not found.
  echo.
  echo      نزّله من:  https://www.python.org/downloads/
  echo      شغّل ملف التثبيت وعلّم على: Add python.exe to PATH
  echo      وبعدين اقفل النافذة دي وافتح الملف ده تاني.
  echo.
  echo      Opening the Python download page ...
  start "" "https://www.python.org/downloads/"
  echo.
  pause
  exit /b 1
)

rem ---- 2) a private Python environment inside this folder -------------
if not exist "%HERE%\venv\Scripts\python.exe" (
  echo  [1/4] عمل بيئة بايثون جوه الفولدر ^(أول مرة بس^) ...
  %PY% -m venv "%HERE%\venv"
  if errorlevel 1 (
    echo.
    echo  [!] فشل عمل البيئة. ^(venv creation failed^)
    echo      اتأكد إن بايثون متثبت صح وجرب تاني.
    pause
    exit /b 1
  )
)
set "VPY=%HERE%\venv\Scripts\python.exe"

rem ---- 3) packages: needed once, this is the only internet step ------
echo  [2/4] التأكد من المكتبات المطلوبة ...
"%VPY%" -c "import fastapi,uvicorn,pydantic,numpy" >nul 2>nul
if errorlevel 1 (
  echo        أول مرة بس: بينزّل المكتبات من النت ^(دقيقة تقريبا^).
  echo        First run only: downloading packages, this needs internet.
  "%VPY%" -m pip install --disable-pip-version-check "fastapi>=0.110" "uvicorn>=0.27" "pydantic[email]>=2.6" "numpy>=1.26,<3"
  if errorlevel 1 (
    echo.
    echo  [!] تنزيل المكتبات فشل. اتأكد إن النت شغال وجرب تاني.
    echo      pip install failed. Check the internet and run this file again.
    pause
    exit /b 1
  )
)

rem ---- 4) local mode: bundled SQLite file, no Neon, no keys ----------
set "DATABASE_URL="
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

echo  [3/4] تجهيز قاعدة البيانات المحلية ...
echo  [4/4] تشغيل السيرفر وفتح المتصفح ...
echo.
echo  ***************************************************************
echo    سيب النافذة دي مفتوحة طول المناقشة - متقفلهاش.
echo    Keep this window open for the whole discussion - it is the server.
echo    للإيقاف: اقفل النافذة، أو اضغط Ctrl+C.
echo    To stop: close this window, or press Ctrl+C.
echo  ***************************************************************
echo.

"%VPY%" "%HERE%\local_runner.py"
if errorlevel 1 (
  echo.
  echo  [!] السيرفر وقف بمشكلة - شوف الرسالة اللي فوق.
  echo      The server stopped with an error - read the message above.
  pause
)

endlocal
