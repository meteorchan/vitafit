from django.urls import path
from . import views

urlpatterns = [
    path("metrics/", views.metrics_dashboard, name="metrics_dashboard"),
    path("metrics/data/", views.get_metrics_data, name="metrics_data"),
    path("metrics/user/<int:user_id>/", views.get_user_metrics, name="user_metrics"),
]
