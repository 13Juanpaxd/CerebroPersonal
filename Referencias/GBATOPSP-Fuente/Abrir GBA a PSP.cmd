@echo off
setlocal
cd /d "%~dp0"

set "app=%~dp0src\GbaToPsp\bin\Release\net9.0-windows\GbaToPsp.exe"
if not exist "%app%" (
  dotnet build "src\GbaToPsp\GbaToPsp.csproj" -c Release --nologo
  if errorlevel 1 (
    echo.
    echo No se pudo preparar la interfaz. Revisa GUIA.md.
    pause
    exit /b 1
  )
)
start "" "%app%"
