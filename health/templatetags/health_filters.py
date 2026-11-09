from django import template

register = template.Library()


@register.filter
def to_int(value):
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0


@register.filter
def macro_percent(value, total):
    """Calculate macro as percentage of calories."""
    try:
        return round((float(value) / float(total)) * 100, 1)
    except (ValueError, TypeError, ZeroDivisionError):
        return 0


@register.filter
def star_range(value):
    """Return a range for star ratings."""
    try:
        return range(1, 6)
    except Exception:
        return range(1, 6)


@register.filter
def split_tags(value):
    """Split comma-separated tags into a list."""
    if not value:
        return []
    return [t.strip() for t in value.split(",") if t.strip()]


@register.filter
def calorie_bar_width(calories, max_cal=800):
    """Return percentage width for calorie bar."""
    try:
        return min(100, int((int(calories) / max_cal) * 100))
    except (ValueError, TypeError):
        return 0


@register.filter
def humanize_tag(value):
    """Ubah tag seperti 'weight_loss' menjadi 'Weight Loss'."""
    return str(value).replace("_", " ").title()
