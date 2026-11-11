"""
Aturan pembatas (hard constraint) rekomendasi.

Preferensi diet dan level kebugaran dipakai sebagai FILTER, bukan sekadar fitur kemiripan, sehingga item yang
melanggar tidak pernah ikut direkomendasikan, baik pada rekomendasi personal maupun cold-start.

Aturan diet (berdasarkan atribut item di katalog):
  none          -> tanpa pembatasan
  vegetarian    -> diet_tags memuat "vegetarian" atau "vegan"
  vegan         -> diet_tags memuat "vegan"
  dairy_free    -> diet_tags memuat "dairy_free"
  low_carb      -> diet_tags memuat "low_carb"
  high_protein  -> protein_g >= HIGH_PROTEIN_MIN_G per serving

Aturan level olahraga (demi keselamatan, level tidak pernah dilonggarkan):
  beginner      -> hanya beginner
  intermediate  -> beginner, intermediate
  advanced      -> semua level
"""
from django.db.models import Q

HIGH_PROTEIN_MIN_G = 20

LEVEL_ORDER = ["beginner", "intermediate", "advanced"]


def _tag_q(field, tag):
    # cocokkan tag utuh dalam daftar dipisah koma, mis. "vegan" tidak cocok dengan "non_vegan"
    return Q(**{f"{field}__iregex": rf"(^|,)\s*{tag}\s*(,|$)"})


def diet_q(preference):
    if preference in (None, "", "none"):
        return Q()
    if preference == "vegetarian":
        return _tag_q("diet_tags", "vegetarian") | _tag_q("diet_tags", "vegan")
    if preference == "vegan":
        return _tag_q("diet_tags", "vegan")
    if preference == "dairy_free":
        return _tag_q("diet_tags", "dairy_free")
    if preference == "low_carb":
        return _tag_q("diet_tags", "low_carb")
    if preference == "high_protein":
        return Q(protein_g__gte=HIGH_PROTEIN_MIN_G)
    return Q()


def food_allowed(food, preference) -> bool:
    """Versi Python dari diet_q (dipakai pengujian dan generator data simulasi)."""
    tags = {t.strip() for t in (food.diet_tags or "").split(",") if t.strip()}
    if preference in (None, "", "none"):
        return True
    if preference == "vegetarian":
        return bool(tags & {"vegetarian", "vegan"})
    if preference in ("vegan", "dairy_free", "low_carb"):
        return preference in tags
    if preference == "high_protein":
        return food.protein_g >= HIGH_PROTEIN_MIN_G
    return True


def allowed_levels(fitness_level):
    level = fitness_level if fitness_level in LEVEL_ORDER else "beginner"
    return LEVEL_ORDER[: LEVEL_ORDER.index(level) + 1]


def allowed_food_ids(user):
    from health.models import Food
    return set(Food.objects.filter(diet_q(getattr(user, "dietary_preference", "none"))).values_list("id", flat=True))


def allowed_exercise_ids(user):
    from health.models import Exercise
    levels = allowed_levels(getattr(user, "fitness_level", "beginner"))
    return set(Exercise.objects.filter(level__in=levels).values_list("id", flat=True))
