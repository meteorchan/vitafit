# Catatan Perbaikan (Oktober 2026)

Perbaikan yang dilakukan saat pengujian untuk laporan Tugas Akhir:

1. **Login dengan email selalu gagal** – ditambahkan `accounts/backends.py` (EmailBackend) dan
   `AUTHENTICATION_BACKENDS` di `vitafit/settings.py`. Login otomatis setelah registrasi kini memakai
   `backend="accounts.backends.EmailBackend"`. Cek email duplikat dibuat tidak peka huruf besar/kecil.
2. **Halaman katalog makanan error 500** – loop meal time di `food_catalog.html` kini memakai
   `meal_times` (dikirim dari `health/views.py` = `Food.MEAL_TIME_CHOICES`).
3. **Halaman detail olahraga error** – filter `replace_` yang tidak ada diganti `humanize_tag`
   (ditambahkan di `health/templatetags/health_filters.py`).
4. **Urutan data latih/uji metrik tidak stabil** – `order_by("created_at", "id")` di `recommender/metrics.py`.
5. **Migrations** – folder `migrations/` untuk accounts, health, recommender ditambahkan
   (sebelumnya tidak ada, padahal `entrypoint.sh` menjalankan `migrate`).
6. **Pengujian otomatis** – 31 test awal di `accounts/tests.py`, `health/tests.py`, `recommender/tests.py`.

Menjalankan test tanpa PostgreSQL/Redis (SQLite + Celery eager):

    DJANGO_SETTINGS_MODULE=vitafit.settings_local python manage.py test
    coverage run --source=accounts,health,recommender,vitafit manage.py test && coverage report

Skrip evaluasi pada folder `tools/` (membuat 20 pengguna simulasi dan mengukur waktu proses)
dijalankan setelah `seed_data` dan `train_recommender`.

## Perbaikan keamanan (November 2026)

7. **Open redirect** – `?next=//evil.com` pada login dan `?next=` apa pun pada registrasi sebelumnya bisa
   mengarahkan ke situs lain. Sekarang memakai `safe_next_url()` di `accounts/security.py`
   (`url_has_allowed_host_and_scheme` dari Django).
8. **Batas percobaan login** – 5 kali gagal (per email + IP) → login dikunci 15 menit (HTTP 429).
   Bisa diatur lewat `LOGIN_MAX_ATTEMPTS` dan `LOGIN_LOCKOUT_SECONDS` di `.env`.
9. **Username bentrok** – rina@lain.com kini bisa daftar walau rina@vitafit.id sudah ada (username jadi `rina1`).
10. **Validasi input** – serving 0,25–20, durasi 1–600 menit, rating 1–5; input bukan angka/NaN tidak lagi
    membuat error 500; `?category=abc` aman; profil memvalidasi usia/berat/tinggi dan foto maks. 2 MB.
11. **Pengaturan produksi** – `DEBUG` bawaan sekarang `False`; aplikasi menolak jalan dengan `SECRET_KEY`
    bawaan saat `DEBUG=False`; cookie aman, HTTPS redirect, dan HSTS aktif otomatis saat produksi;
    `django_browser_reload` hanya aktif saat `DEBUG=True`.
    Untuk pengembangan lokal pastikan `.env` berisi `DEBUG=True` (sudah begitu di `.env.example`).
12. **Test** – total 48 test (17 baru untuk keamanan & validasi), coverage 79%.

Sebelum deploy: buat SECRET_KEY acak, misalnya
`python -c "import secrets; print(secrets.token_urlsafe(50))"`, isi `ALLOWED_HOSTS` dengan domainmu,
lalu jalankan `python manage.py check --deploy`.

## Revisi bimbingan (Catatan Bimbingan 09-11-2026)

13. **Preferensi diet dan level kebugaran menjadi filter wajib** (`recommender/constraints.py`). Berlaku untuk
    rekomendasi personal dan cold-start. Cold-start tidak lagi menghapus filter level; jika item sesuai goal
    kurang, sisa slot diisi item lain yang tetap lolos filter. Diuji untuk vegetarian, vegan, dairy-free,
    low-carb, high-protein dan level beginner/intermediate (0 pelanggaran pada 24 akun).
14. **Model stale** – tanda tangan katalog (jumlah, id maks, updated_at maks) disimpan bersama pickle; model
    dilatih ulang otomatis bila katalog berubah atau pickle hilang/rusak.
15. **Item serupa** – hanya menghitung satu baris cosine (bukan matriks penuh n×n).
16. **Bobot atribut dapat dikonfigurasi** lewat settings; bobot bawaan tetap heuristik.
17. **Protokol evaluasi baru** (`recommender/evaluation.py`): ground truth = item baru, kandidat sama untuk
    semua metode, baseline populer dari data latih saja (tidak bocor), baseline acak = nilai harapan,
    K utama 3 dan 5, HitRate, jumlah kandidat dan item berulang dilaporkan.
18. **Dashboard metrik** memakai protokol yang sama dan label kohort (`?cohort=sim|all`).
19. **Generator data simulasi** menjadi management command `simulate_users` (seed 42, patuh filter diet/level),
    serta `evaluate_recommender` dan `evaluate_seeds` (30 seed, rollback).
20. **compose.yaml** – host basis data/Redis di dalam kontainer diperbaiki (`db`, `redis`), celery bergantung
    pada redis. Skrip `scripts/integration_test.sh` (MODE=native|docker) dan `scripts/e2e_check.py`.
21. **Test** – 78 test (SQLite dan PostgreSQL+Redis), coverage cabang total 92%.
22. **Tampilan** – nomor daftar pada breadcrumb disembunyikan.

Bukti uji ada di folder `bukti_uji/` (lihat `bukti_uji/README.txt`).
23. **Uji Docker Compose (11-11-2026)** menemukan bahwa paket `packaging` tidak ikut terpasang di image, padahal
    dibutuhkan kombu untuk transport Redis. Akibatnya Celery worker gagal start dan POST rating menghasilkan 500.
    Paket ditambahkan ke dependensi; pengiriman task kini punya cadangan (agregasi dihitung langsung jika broker
    gagal) sehingga rating tetap tersimpan tanpa error 500. Ditambah 2 test (total 80).

## Katalog dari dataset nyata (12 November 2026)

24. **Katalog makanan** diganti 314 resep masakan Indonesia hasil pembersihan dari dataset Purwanto, Wibawa & Devi
    (2026), *Nutritional Analysis and Macro-Micro Nutrient Profiling of Indonesian Culinary Recipes* (Mendeley Data,
    CC BY 4.0, gizi dari TKPI). Command `import_foods` (pembersihan: duplikat, bahan utama tidak ada di TKPI, energi
    tidak wajar; atribut turunan: kategori, diet_tags, goal_tags). Data asli di `data/resep-indonesia/`.
25. **Katalog olahraga** diganti 876 latihan free-exercise-db (Unlicense). Command `import_exercises` (level expert ->
    advanced, goal_tags dari kategori, kalori = MET 2024 Compendium x 70 kg x durasi). Data di `data/free-exercise-db/`.
26. Serat makanan kini boleh kosong (migrasi `0002_fiber_opsional`, tampil "n/a"); filter waktu makan disembunyikan bila
    katalog tidak memilikinya; atribusi sumber data di footer.
27. Stop word bahasa Indonesia untuk TF-IDF (`recommender/stopwords_id.py`).
28. `seed_demo` memakai item dataset; `evaluate_seeds --ks` (default 3,5,10); dashboard menampilkan K = 3, 5, 10.
29. Skenario black box yang bergantung pada katalog dijalankan ulang dengan `scripts/bb_dataset.py`.
30. 5 test baru untuk impor dataset (total 85 test, coverage 93%). `seed_data` tetap dipakai sebagai fixture test.
31. Data dashboard metrik di-cache di Redis (kunci berubah saat log/katalog berubah); 1 test baru (total 86).
