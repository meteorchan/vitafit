from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("food/", views.food_catalog, name="food_catalog"),
    path("food/<slug:slug>/", views.food_detail, name="food_detail"),
    path("food/<slug:slug>/log", views.log_food, name="log_food"),
    path("food/<slug:slug>/rate", views.rate_food, name="rate_food"),
    path("exercise/", views.exercise_catalog, name="exercise_catalog"),
    path("exercise/<slug:slug>/", views.exercise_detail, name="exercise_detail"),
    path("exercise/<slug:slug>/log", views.log_exercise, name="log_exercise"),
    path("exercise/<slug:slug>/rate", views.rate_exercise, name="rate_exercise"),
    path("my-activity/", views.my_activity, name="my_activity"),
]
