@echo off
cd /d "%~dp0vitafit-app-revisi\vitafit"
docker compose down
echo Kontainer VitaFit sudah dimatikan (data tetap tersimpan).
pause
