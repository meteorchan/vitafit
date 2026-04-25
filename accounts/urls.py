from django.urls import path
from . import views

urlpatterns = [
    path("sign-in/", views.signin, name="signin"),
    path("sign-up/", views.signup, name="signup"),
    path("sign-out/", views.signout, name="signout"),
    path("profile/", views.profile, name="profile"),
]
