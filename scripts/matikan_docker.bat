@echo off
setlocal
set "APP="
for %%D in ("%~dp0." "%~dp0.." "%~dp0vitafit" "%~dp0vitafit-app-revisi2\vitafit" "%~dp0vitafit-app-revisi2") do (
  if not defined APP if exist "%%~D\compose.yaml" set "APP=%%~fD"
)
if not defined APP (echo Folder aplikasi tidak ditemukan. & pause & exit /b 1)
cd /d "%APP%"
docker compose -p vitafit-revisi2 down
echo Kontainer VitaFit sudah dimatikan (data tetap tersimpan).
pause
