Isi folder bukti_uji (dibuat 10-11 November 2026, PostgreSQL 16.15, Redis 7.0.15, Celery 5.6.3, granian 2.8.7)
- perintah.log, versi.txt, migrasi.txt, redis_ping.txt, celery_ping.txt, celery_worker.log, server.log,
  log_task_rating.txt, e2e.txt  : uji integrasi end-to-end (scripts/integration_test.sh MODE=native)
- hasil_test_postgresql.txt     : 78 test lulus pada PostgreSQL + Redis (settings_test_pg)
- coverage_report.txt           : coverage baris + cabang (total 92%)
- evaluasi_seed42.json          : evaluasi utama kohort simulasi seed 42 (evaluate_recommender)
- ketahanan_30seed_*.json       : uji ketahanan seed 1-30, konfigurasi bobot A (bawaan), B, C, D
- kinerja_http.json             : waktu respons halaman (50 permintaan, median/p95)
- kinerja_algoritma.json        : waktu algoritma tanpa HTTP (median/p95)
- keamanan_sebelum.txt / keamanan_sesudah.txt : bukti BB-08, BB-25, BB-26 sebelum dan sesudah perbaikan
