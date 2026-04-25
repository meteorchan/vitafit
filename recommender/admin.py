from django.contrib import admin
from .models import SimilarFood, SimilarExercise


@admin.register(SimilarFood)
class SimilarFoodAdmin(admin.ModelAdmin):
    list_display = ("source", "target", "score")
    list_filter = ("source__category",)


@admin.register(SimilarExercise)
class SimilarExerciseAdmin(admin.ModelAdmin):
    list_display = ("source", "target", "score")
    list_filter = ("source__category",)
