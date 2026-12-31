@echo off
rem Abre el simulador en una ventana propia de Chrome o de Edge y le pide a Windows la tarjeta grafica potente.
rem No instala nada. Los tiempos y los ajustes se guardan en un perfil aparte: %LOCALAPPDATA%\Pirque GP
setlocal EnableExtensions DisableDelayedExpansion
title Pirque GP - Simulador FPV
echo.
echo   Abriendo el simulador. Esta ventana se cierra sola...
set "HTML=%~dp0Pirque GP.html"
if not exist "%HTML%" goto falta

set "NAV="
for %%N in (
  "%ProgramFiles%\Google\Chrome\Application\chrome.exe"
  "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
  "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
) do if not defined NAV if exist "%%~N" set "NAV=%%~N"
if not defined NAV call :registro chrome.exe
for %%N in (
  "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
  "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
) do if not defined NAV if exist "%%~N" set "NAV=%%~N"
if not defined NAV call :registro msedge.exe
if not defined NAV goto sin

set "MAS=--force-high-performance-gpu --start-fullscreen --no-first-run --no-default-browser-check --autoplay-policy=no-user-gesture-required --disable-background-timer-throttling"
rem La ruta del archivo, escrita como direccion. La codifica PowerShell: con un acento sin codificar, Chrome no abre la ventana propia
set "URL="
for /f "usebackq delims=" %%U in (`powershell -NoProfile -NonInteractive -Command "$q=[string][char]37; $p=[Uri]::EscapeDataString($env:HTML).Replace($q+'5C','/').Replace($q+'3A',':'); if($p[0] -ne '/'){$p='///'+$p}; 'file:'+$p" 2^>nul`) do set "URL=%%U"
setlocal EnableDelayedExpansion
if "!URL:~0,7!"=="file://" (
  start "" "!NAV!" "--user-data-dir=!LOCALAPPDATA!\Pirque GP" "--app=!URL!#lanzador" !MAS!
  exit /b 0
)
rem Sin PowerShell: en una ventana normal, que si admite los acentos sin codificar
set "URL=!HTML:\=/!"
set "URL=!URL:%%=%%25!"
set "URL=!URL:#=%%23!"
set "URL=!URL: =%%20!"
start "" "!NAV!" "--user-data-dir=!LOCALAPPDATA!\Pirque GP" !MAS! "file:///!URL!#lanzador"
exit /b 0

:registro
for %%R in (HKCU HKLM) do if not defined NAV for /f "tokens=2,*" %%A in ('reg query "%%R\Software\Microsoft\Windows\CurrentVersion\App Paths\%1" /ve 2^>nul') do if exist "%%~B" set "NAV=%%~B"
exit /b 0

:falta
echo.
echo   Falta el archivo "Pirque GP.html" al lado de este.
echo   Si has abierto el ZIP sin descomprimir: cierralo, boton derecho sobre el ZIP,
echo   "Extraer todo", y abre "ABRIR EN WINDOWS" desde la carpeta que se crea.
echo.
pause
exit /b 1

:sin
echo.
echo   No encuentro Google Chrome ni Microsoft Edge en este ordenador.
echo   Se abre con el navegador que tengas por defecto. Si no arranca, instala Google Chrome.
echo.
pause
start "" "%HTML%"
exit /b 0
