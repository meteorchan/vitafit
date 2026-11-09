from django.contrib.auth.backends import ModelBackend

from .models import User


class EmailBackend(ModelBackend):
    """Autentikasi menggunakan email (bukan username), karena form login VitaFit meminta email."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        email = kwargs.get("email", username)
        if not email or not password:
            return None
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            User().set_password(password)  # samakan waktu proses agar tidak bocor info email terdaftar
            return None
        except User.MultipleObjectsReturned:
            user = User.objects.filter(email__iexact=email).order_by("id").first()
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
