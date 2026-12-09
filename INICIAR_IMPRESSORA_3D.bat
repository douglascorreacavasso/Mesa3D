@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0Mesa3D.exe" (
 echo Extraia o ZIP completo antes de instalar.
 pause
 exit /b 2
)
start "Mesa 3D" /wait "%~dp0Mesa3D.exe"
set "rc=%errorlevel%"
if not "%rc%"=="0" (
 echo Falha na instalacao. Codigo: %rc%
 echo Log: %LOCALAPPDATA%\Mesa3D\mesa3d-instalacao.log
 pause
)
exit /b %rc%
