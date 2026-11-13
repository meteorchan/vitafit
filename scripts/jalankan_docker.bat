@echo off
setlocal
title Uji Docker Compose VitaFit
cd /d "%~dp0"
echo ============================================================
echo   Uji Docker Compose VitaFit (jangan tutup jendela ini)
echo ============================================================

where docker >nul 2>&1 || (echo [GAGAL] Docker belum terpasang. Install Docker Desktop dulu. & pause & exit /b 1)
docker info >nul 2>&1 || (echo [GAGAL] Docker Desktop belum berjalan. Buka Docker Desktop, tunggu "Engine running", lalu klik dua kali file ini lagi. & pause & exit /b 1)

rem ---- cari folder aplikasi (berisi compose.yaml); nama folder/zip boleh diganti, mis. vitafit-app-revisi2 ----
set "APP="
for %%D in ("%~dp0." "%~dp0.." "%~dp0vitafit" "%~dp0vitafit-app-revisi2\vitafit" "%~dp0vitafit-app-revisi2" "%~dp0vitafit-app-revisi\vitafit") do (
  if not defined APP if exist "%%~D\compose.yaml" set "APP=%%~fD"
)
if not defined APP if exist "%~dp0vitafit-app-revisi2.zip" (
  echo [1/8] Mengekstrak vitafit-app-revisi2.zip ...
  powershell -NoProfile -Command "Expand-Archive -Force -Path 'vitafit-app-revisi2.zip' -DestinationPath 'vitafit-app-revisi2'"
  if exist "%~dp0vitafit-app-revisi2\vitafit\compose.yaml" set "APP=%~dp0vitafit-app-revisi2\vitafit"
)
if not defined APP (echo [GAGAL] Folder aplikasi ^(berisi compose.yaml^) tidak ditemukan. Taruh file ini di dalam folder vitafit-app-revisi2. & pause & exit /b 1)
cd /d "%APP%"
echo Folder aplikasi: %CD%

rem ---- proyek Docker terpisah agar basis data versi lama (katalog contoh) tidak terpakai ----
set COMPOSE_PROJECT_NAME=vitafit-revisi2
docker compose -p vitafit ps -q 2>nul | findstr . >nul && (
  echo Mematikan kontainer VitaFit versi lama agar port tidak bentrok ^(datanya tidak dihapus^) ...
  docker compose -p vitafit stop >nul 2>&1
)

if not exist ".env" (
  echo [2/8] Membuat file .env ...
  powershell -NoProfile -Command "(Get-Content .env.example) -replace '^SECRET_KEY=.*','SECRET_KEY=onRel4AfiI8yRh_WY0e6zYlY26xJh_3TqnkN24fGFlKXdeEgDPv2-g' -replace '^DB_PASSWORD=.*','DB_PASSWORD=vfc36c5f9a17f90985' | Set-Content -Encoding ascii .env"
)

set B=bukti_uji_docker
if not exist %B% mkdir %B%
set L=%B%\perintah.log
echo Uji Docker Compose VitaFit - %DATE% %TIME% > %L%
docker version >> %L% 2>&1
docker compose version >> %L% 2>&1

echo [3/8] Build image dan menyalakan kontainer (pertama kali bisa 5-15 menit) ...
echo $ docker compose up -d --build --wait >> %L%
docker compose up -d --build --wait >> %L% 2>&1 || (echo [GAGAL] docker compose up gagal, lihat %L% & pause & exit /b 1)

echo [4/8] Status kontainer ...
docker compose ps > %B%\status_container.txt 2>&1
type %B%\status_container.txt

echo [5/8] Migrasi, data katalog, model, dan akun demo ...
(echo $ manage.py check & docker compose exec -T vitafit python manage.py check & echo. & echo $ manage.py showmigrations & docker compose exec -T vitafit python manage.py showmigrations) > %B%\migrasi.txt 2>&1
docker compose exec -T vitafit python manage.py import_foods --replace >> %B%\migrasi.txt 2>&1
docker compose exec -T vitafit python manage.py import_exercises --replace >> %B%\migrasi.txt 2>&1
docker compose exec -T vitafit python manage.py train_recommender >> %B%\migrasi.txt 2>&1
docker compose exec -T vitafit python manage.py seed_demo --password "PasswordDemo#1" --admin-password "PasswordAdmin#1" >> %B%\migrasi.txt 2>&1

echo [6/8] Versi layanan dan cek Redis/Celery ...
(docker compose exec -T db postgres --version & docker compose exec -T redis redis-server --version & docker compose exec -T vitafit python -c "import sys,django,celery;print('Python',sys.version.split()[0],'Django',django.get_version(),'Celery',celery.__version__)") > %B%\versi.txt 2>&1
docker compose exec -T redis redis-cli ping > %B%\redis_ping.txt 2>&1
docker compose exec -T celery celery -A vitafit inspect ping > %B%\celery_ping.txt 2>&1
type %B%\celery_ping.txt

echo [7/8] Uji end-to-end: login, kirim rating, worker Celery memperbarui PostgreSQL ...
docker compose exec -T -e E2E_EMAIL=rina@vitafit.id -e "E2E_PASSWORD=PasswordDemo#1" -e E2E_FOOD=resep-1345-sayur-asem -e E2E_RATING=5 -e BASE_URL=http://127.0.0.1:8000 vitafit python scripts/e2e_check.py > %B%\e2e.txt 2>&1
type %B%\e2e.txt
timeout /t 3 /nobreak >nul

echo [8/8] Menyimpan log worker dan web ...
docker compose logs --no-color celery > %B%\celery_worker.log 2>&1
docker compose logs --no-color vitafit > %B%\server.log 2>&1
findstr /C:"update_food_rating" /C:"ready." %B%\celery_worker.log > %B%\log_task_rating.txt
type %B%\log_task_rating.txt
docker compose ps > %B%\status_container_akhir.txt 2>&1

echo.
echo ============================================================
echo  SELESAI. Bukti tersimpan di:
echo  %CD%\%B%
echo  Aplikasi bisa dibuka di http://localhost:8000
echo  (login rina@vitafit.id / PasswordDemo#1)
echo  Untuk mematikan: klik dua kali scripts\matikan_docker.bat
echo ============================================================
pause
