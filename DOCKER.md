# Menjalankan VitaFit dengan Docker Compose

> Cara tercepat di Windows: klik dua kali `scripts\jalankan_docker.bat`. Skrip mencari folder aplikasi sendiri
> (nama folder boleh diganti, mis. `vitafit-app-revisi2`), memakai proyek Docker `vitafit-revisi2` sehingga basis data
> versi lama tidak ikut terpakai, mematikan (tanpa menghapus) kontainer versi lama, lalu menyimpan bukti di
> `bukti_uji_docker\`. Matikan dengan `scripts\matikan_docker.bat`.

## 1. Persiapan (sekali saja)
1. Install **Docker Desktop** (Windows/macOS) atau Docker Engine + plugin compose (Linux), lalu buka Docker Desktop
   sampai statusnya *Engine running*. Cek: `docker --version` dan `docker compose version`.
2. Ekstrak `vitafit-app-revisi.zip`, buka terminal di folder `vitafit` (Windows: PowerShell atau Git Bash).
3. Salin file pengaturan: `cp .env.example .env` (PowerShell: `Copy-Item .env.example .env`).
   Ganti `SECRET_KEY` dan `DB_PASSWORD` dengan nilai sendiri. Nilai `DB_HOST`/Redis di `.env` tidak perlu diubah,
   karena di dalam kontainer otomatis diarahkan ke layanan `db` dan `redis` oleh `compose.yaml`.

## 2. Menjalankan aplikasi
    docker compose up -d --build --wait      # build image + nyalakan db, redis, web, celery, celery-beat
    docker compose ps                        # semua layanan harus "running"/"healthy"
    docker compose exec vitafit python manage.py import_foods --replace
    docker compose exec vitafit python manage.py import_exercises --replace
    docker compose exec vitafit python manage.py train_recommender
    docker compose exec vitafit python manage.py seed_demo --password "PasswordDemo#1" --admin-password "PasswordAdmin#1"

Buka http://localhost:8000 dan login dengan `rina@vitafit.id` / `PasswordDemo#1`
(staf: `admin@vitafit.id` / `PasswordAdmin#1`, dashboard metrik di `/recommender/metrics/`).

Data simulasi dan evaluasi (opsional, untuk mengulang angka Bab V):

    docker compose exec vitafit python manage.py simulate_users --seed 42 --users 20 --food-logs 10 --exercise-logs 8 --reset
    docker compose exec vitafit python manage.py evaluate_recommender --cohort sim

## 3. Uji integrasi otomatis + bukti (catatan bimbingan no. 7)
Butuh bash (Linux/macOS, atau **Git Bash/WSL** di Windows):

    E2E_PASSWORD="PasswordDemo#1" MODE=docker bash scripts/integration_test.sh

Hasil tersimpan di folder `bukti_uji/`: `perintah.log`, `status_container.txt` (docker compose ps),
`migrasi.txt`, `celery_ping.txt`, `e2e.txt` (total_rating sebelum/sesudah), `log_task_rating.txt` (log worker).
Ambil tangkapan layar terminal saat `docker compose ps` untuk lampiran.

## 4. Perintah lain
    docker compose logs -f vitafit           # log web
    docker compose logs -f celery            # log worker Celery
    docker compose down                      # matikan (data tetap tersimpan)
    docker compose down -v                   # matikan + hapus data basis data

## Masalah yang sering muncul
- **Port 8000 sudah dipakai** → isi `APP_PORT=8080` di `.env`, lalu buka http://localhost:8080.
- **Port 5433/6380 bentrok** → ubah `DB_HOST_PORT` / `REDIS_HOST_PORT` di `.env`.
- **`entrypoint.sh: no such file` / `\r` error di Windows** → sudah ditangani di Dockerfile; jika masih muncul,
  pastikan file diekstrak dari zip (bukan disalin lewat editor yang mengubah akhir baris).
- **Halaman tanpa CSS** → jalankan ulang `docker compose up -d --build` (collectstatic berjalan saat kontainer start).
- **Mengubah kode** → jalankan ulang `docker compose up -d --build`.
