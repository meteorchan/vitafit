"""
Impor katalog makanan dari dataset publik resep Indonesia:
Purwanto, D. D., Wibawa, A. P., & Devi, M. (2026). Nutritional Analysis and Macro-Micro Nutrient Profiling of
Indonesian Culinary Recipes (Versi 3) [Dataset]. Mendeley Data. https://doi.org/10.17632/8b4ztns76h.3 (CC BY 4.0)

    python manage.py import_foods [--file data/resep-indonesia/data_updated_sampai_1400.json.gz] [--replace]

Tahap pembersihan (laporan jumlahnya dicetak di akhir):
  1. judul dibersihkan (nomor urut, tanda [..], tanda tanya/emoji, teks setelah '|') lalu resep dengan judul sama dibuang;
  2. resep tanpa komposisi dibuang;
  3. resep yang BAHAN UTAMA-nya tidak ditemukan di TKPI dibuang (yang boleh tidak ditemukan hanya bumbu/pelengkap
     pada daftar MINOR), karena nilai gizinya pasti terlalu rendah;
  4. resep dengan energi per porsi di luar 50-1500 kkal dibuang sebagai data tidak wajar.

Atribut turunan (tidak ada di dataset, aturan peneliti):
  nilai gizi per porsi = total resep / jumlah porsi;  serat tidak tersedia (dikosongkan);
  category  = jenis bahan (TKPI) dengan berat terbesar, selain bumbu dan lemak;
  diet_tags = dari kata kunci bahan + jenis bahan TKPI (lihat ANIMAL/EGG/DAIRY), low_carb = energi karbohidrat <= 26%;
  goal_tags = dari nilai gizi per porsi (GOAL_RULES).
"""
import gzip
import json
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from health.models import Food, FoodCategory

MINOR = ["garam", "air", "daun jeruk", "serai", "sereh", "sere", "lada", "merica", "kaldu", "penyedap", "msg", "vetsin",
         "royco", "masako", "daun salam", "salam", "bumbu", "kayu manis", "kayumanis", "kapulaga", "pala", "jinten",
         "jintan", "cengkeh", "bunga lawang", "laos", "lengkuas", "lengkoas", "kencur", "asam jawa", "asem",
         "daun pandan", "daun kunyit", "daun pisang", "kecap", "saus", "saos", "minyak", "gula", "bawang goreng",
         "cabe", "cabai", "lombok", "rawit", "daun bawang", "seledri", "jahe", "kunyit", "kunir", "ketumbar", "terasi",
         "micin", "es batu", "baking", "soda", "vanili", "vanilli", "pewarna", "perasa", "essence", "pasta", "kemiri",
         "kemangi", "jeruk nipis", "tusuk gigi", "plastik", "daun", "totole", "sasa", "maizena", "baput", "bamer",
         "bawang", "ladaku", "himsalt", "ajinomoto", "sambal"]
ANIMAL = ["ayam", "daging", "sapi", "kambing", "babi", "bebek", "ikan", "udang", "ebi", "rebon", "cumi", "sotong",
          "kepiting", "kerang", "tuna", "teri", "tongkol", "salmon", "lele", "nila", "bandeng", "tenggiri", "kembung",
          "pindang", "sosis", "bakso", "baso", "kornet", "ati", "ampela", "hati", "ceker", "sayap", "paha", "iga",
          "babat", "usus", "kikil", "terasi", "petis", "tiram", "kaldu ayam", "kaldu sapi", "gelatin", "abon", "dendeng",
          "royco", "masako", "rawon", "empal", "rendang", "sate", "kornet", "nugget", "sarden"]
EGG = ["telur", "telor", "mayones", "mayonaise", "mayonnaise"]
DAIRY = ["susu", "keju", "mentega", "butter", "yogurt", "yoghurt", "krim", "cream", "skm", "kental manis",
         "evaporasi", "whipping", "ghee"]
NOT_VEGAN = ["madu"]
CATEGORY = {"Daging": "Olahan Daging & Unggas", "Ikan dsb": "Olahan Ikan & Seafood", "Telur": "Olahan Telur",
            "Kacang": "Olahan Tahu, Tempe & Kacang", "Sayur": "Olahan Sayur", "Serealia": "Nasi, Mi & Serealia",
            "Umbi": "Olahan Umbi", "Buah": "Olahan Buah", "Gula": "Kue & Hidangan Manis", "Susu": "Olahan Susu"}
# Aturan goal per porsi (heuristik peneliti; tidak ada label goal di dataset)
GOAL_RULES = [
    ("muscle_gain", lambda n: n["protein"] >= 20),
    ("weight_loss", lambda n: n["kcal"] <= 250 and n["fat"] <= 10),
    ("energy", lambda n: n["kcal"] >= 400),
    ("endurance", lambda n: n["carbs"] >= 30 and n["kcal"] >= 300),
]


def _has(text, words):
    return any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", text) for w in words)


def is_minor(name):
    return _has(name.lower(), MINOR)


def clean_title(t):
    t = re.sub(r"\[[^\]]*\]", " ", t)                 # [Masakan Nusantara]
    t = t.split("|")[0]                                  # teks setelah |
    t = re.sub(r"^[\W\d_]+", "", t)                      # nomor urut / simbol di depan
    t = re.sub(r"[?�]+", " ", t)                    # tanda tanya / karakter rusak
    t = re.sub(r"\s+", " ", t).strip(" -.,")
    return t[:1].upper() + t[1:] if t else t


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def derive(r):
    portion = _num(r["portion"]) or 1
    n = {"kcal": r["total_calories"] / portion, "protein": r["total_protein"] / portion,
         "fat": r["total_fat"] / portion, "carbs": r["total_carbohydrate"] / portion}
    comp = r.get("composition") or []
    text = " ".join([r.get("title") or "", r.get("ingredient") or ""] + [str(c.get("ingredient", "")) + " " + str(c.get("name_of_material", ""))
                                                    for c in comp]).lower()
    types = {c.get("type") for c in comp}
    vegetarian = not (_has(text, ANIMAL) or types & {"Daging", "Ikan dsb"})
    kaldu_umum = re.search(r"kaldu(?! jamur)", text) is not None     # kaldu bubuk umumnya dari ayam/sapi
    vegetarian = vegetarian and not kaldu_umum
    dairy_free = not (_has(text, DAIRY) or "Susu" in types)
    vegan = vegetarian and dairy_free and not (_has(text, EGG) or "Telur" in types or _has(text, NOT_VEGAN))
    tags = [t for t, ok in (("vegetarian", vegetarian), ("vegan", vegan), ("dairy_free", dairy_free)) if ok]
    if n["kcal"] > 0 and n["carbs"] * 4 / n["kcal"] <= 0.26:
        tags.append("low_carb")
    weight = {}
    for c in comp:
        t = c.get("type")
        if t and t not in ("Bumbu", "Lemak"):
            weight[t] = weight.get(t, 0) + _num(c.get("weight_in_grams"))
    main = max(weight, key=weight.get) if weight else None
    goals = [g for g, rule in GOAL_RULES if rule(n)]
    ingredients = ", ".join(dict.fromkeys(str(c.get("ingredient", "")).strip().lower() for c in comp if c.get("ingredient")))
    return n, tags, CATEGORY.get(main, "Lainnya"), goals, ingredients, portion


def clean(records):
    seen, out = set(), []
    why = {"duplikat": 0, "tanpa_komposisi": 0, "bahan_utama_tidak_ditemukan": 0, "energi_tidak_wajar": 0}
    for r in records:
        title = clean_title(r["title"])
        key = re.sub(r"\([^)]*\)", "", title.lower())
        key = re.sub(r"\b(ala|masakan|rumahan|khas|resep|simple|enak|mudah)\b", " ", key)
        key = re.sub(r"[^a-z ]", " ", key)
        key = re.sub(r"\s+", " ", key).strip()
        if not title or key in seen:
            why["duplikat"] += 1
            continue
        if not r.get("composition"):
            why["tanpa_komposisi"] += 1
            continue
        if [b for b in (r.get("bahan_tidak_ditemukan") or []) if not is_minor(b)]:
            why["bahan_utama_tidak_ditemukan"] += 1
            continue
        kcal = r["total_calories"] / (_num(r["portion"]) or 1)
        if not 50 <= kcal <= 1500:
            why["energi_tidak_wajar"] += 1
            continue
        seen.add(key)
        out.append({**r, "title": title})
    return out, why


def load(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        return json.load(f)["data"]


class Command(BaseCommand):
    help = "Impor katalog makanan dari dataset resep Indonesia (Mendeley Data, CC BY 4.0)"

    def add_arguments(self, parser):
        parser.add_argument("--file", default=str(Path(settings.BASE_DIR) / "data" / "resep-indonesia" /
                                                  "data_updated_sampai_1400.json.gz"))
        parser.add_argument("--replace", action="store_true", help="hapus katalog makanan lama (beserta log-nya)")

    @transaction.atomic
    def handle(self, *args, **o):
        raw = load(o["file"])
        recs, why = clean(raw)
        if o["replace"]:
            Food.objects.all().delete()
            FoodCategory.objects.all().delete()
        cats = {}
        for r in recs:
            n, tags, cat, goals, ingredients, portion = derive(r)
            if cat not in cats:
                cats[cat], _ = FoodCategory.objects.get_or_create(name=cat)
            steps = re.sub(r",{2,}", ",", r.get("how_to_cook") or "")
            steps = re.sub(r"\s+", " ", steps).strip()
            desc = f"{r['title']}. {steps[:700]}" if steps else r["title"]
            Food.objects.update_or_create(
                slug=f"resep-{r['id']}-{slugify(r['title'])[:60]}",
                defaults=dict(name=r["title"][:200], category=cats[cat], description=desc, ingredients=ingredients,
                              meal_time="any", calories=round(n["kcal"]), protein_g=round(n["protein"], 1),
                              carbs_g=round(n["carbs"], 1), fat_g=round(n["fat"], 1), fiber_g=None,
                              serving_size=f"1 porsi (resep {int(portion)} porsi)", diet_tags=",".join(tags),
                              goal_tags=",".join(goals)))
        self.stdout.write(self.style.SUCCESS(
            f"{len(recs)} dari {len(raw)} resep diimpor ({len(cats)} kategori). Dibuang: {why}"))
