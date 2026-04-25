from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "goal", "fitness_level", "is_staff")
    fieldsets = UserAdmin.fieldsets + (
        ("Health Profile", {
            "fields": ("goal", "dietary_preference", "fitness_level", "age", "weight_kg", "height_cm", "profile_picture")
        }),
    )
