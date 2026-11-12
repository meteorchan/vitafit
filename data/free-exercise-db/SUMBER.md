# free-exercise-db

- Sumber   : https://github.com/yuhonas/free-exercise-db (berkas `dist/exercises.json`)
- Commit   : f00c92c7dcf1216a928a52c3706c7ce8e2f71ed5 (diunduh 12 November 2026)
- SHA-256  : 5bb747e3fc658f095a60dcbf6d53c96627acdcc6ffb6fffde86f7e26995d40bf
- Lisensi  : The Unlicense (domain publik)
- Isi      : 876 latihan; atribut name, force, level, mechanic, equipment, primaryMuscles, secondaryMuscles,
             instructions, category, images.

Atribut yang TIDAK ada di dataset dan diturunkan dengan aturan (lihat health/management/commands/import_dataset.py):
goal_tags (dari category), durasi bawaan, dan estimasi kalori (MET 2024 Adult Compendium × 70 kg × durasi).
