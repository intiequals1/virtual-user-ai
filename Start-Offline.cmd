@echo off
setlocal
cd /d "%~dp0"
set "ARCH=%PROCESSOR_ARCHITEW6432%"
if not defined ARCH set "ARCH=%PROCESSOR_ARCHITECTURE%"
if /i "%ARCH%"=="AMD64" set "ARCH=x86_64"
if /i "%ARCH%"=="ARM64" set "ARCH=arm64"
if /i "%ARCH%"=="x86" set "ARCH=x86"
if not exist "offline-data\logs" (
  mkdir "offline-data\logs"
  if errorlevel 1 exit /b 1
)
>>"offline-data\logs\bootstrap.log" echo %DATE% %TIME% os=Windows architecture=%ARCH% launcher=offline
for %%D in ("offline-data\knowledge" "offline-data\models" "offline-data\temporary" "offline-pack\windows-%ARCH%\python" "offline-pack\windows-%ARCH%\llama" "offline-pack\models" "offline-pack\python-packages") do (
  if not exist %%D (
    mkdir %%D
    if errorlevel 1 exit /b 1
    >>"offline-data\logs\bootstrap.log" echo created="%CD%\%%~D"
  )
)
set "PY=%CD%\offline-pack\windows-%ARCH%\python\python.exe"
if exist "%PY%" goto bundled
rem Do not execute a Windows Store alias. Only a discovered real interpreter.
set "REAL_PY="
for /f "delims=" %%P in ('where python.exe 2^>nul ^| findstr /v /i /c:"WindowsApps"') do if not defined REAL_PY set "REAL_PY=%%P"
if not defined REAL_PY goto missing
"%REAL_PY%" -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>nul
if errorlevel 1 goto missing
"%REAL_PY%" -B offline\install.py %*
goto end
:bundled
"%PY%" -B offline\install.py %*
goto end
:missing
>>"offline-data\logs\bootstrap.log" echo Python 3.9+ fehlt
echo Python 3.9+ fehlt. Offline-Python unter offline-pack\windows-%ARCH%\python\python.exe bereitstellen.
echo Keine Downloads oder Systeminstallation ausgefuehrt.
pause
exit /b 1
:end
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
