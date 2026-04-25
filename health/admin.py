from django.contrib import admin
from .models import Food, Exercise, FoodCategory, ExerciseCategory, FoodLog, ExerciseLog, FoodRating, ExerciseRating


@admin.register(FoodCategory)
class FoodCategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(ExerciseCategory)
class ExerciseCategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Food)
class FoodAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "calories", "protein_g", "meal_time", "total_logged", "total_rating")
    list_filter = ("category", "meal_time")
    search_fields = ("name", "description", "ingredients")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "level", "duration_minutes", "calories_burned", "total_logged", "total_rating")
    list_filter = ("category", "level")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(FoodLog)
class FoodLogAdmin(admin.ModelAdmin):
    list_display = ("user", "food", "servings", "logged_at")
    list_filter = ("food__category",)


@admin.register(ExerciseLog)
class ExerciseLogAdmin(admin.ModelAdmin):
    list_display = ("user", "exercise", "duration_minutes", "calories_burned", "logged_at")
    list_filter = ("exercise__category",)


@admin.register(FoodRating)
class FoodRatingAdmin(admin.ModelAdmin):
    list_display = ("user", "food", "rating")


@admin.register(ExerciseRating)
class ExerciseRatingAdmin(admin.ModelAdmin):
    list_display = ("user", "exercise", "rating")
