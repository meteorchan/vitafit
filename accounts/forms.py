from django import forms
from django.core.exceptions import ValidationError

from .models import User


class LoginForm(forms.Form):
    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "your@email.com", "autofocus": True}
        )
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Password"}
        )
    )
    remember_me = forms.BooleanField(
        required=False,
        label="Keep me signed in",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )


class RegistrationForm(forms.ModelForm):
    first_name = forms.CharField(
        label="Nama Depan",
        max_length=30,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Nama depan"}
        ),
    )
    last_name = forms.CharField(
        label="Nama Belakang",
        max_length=30,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Nama belakang"}
        ),
    )
    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "your@email.com"}
        )
    )
    password = forms.CharField(
        label="Password",
        min_length=8,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Minimal 8 karakter",
                "id": "id_password",
            }
        ),
        help_text="Minimal 8 karakter, kombinasi huruf dan angka.",
    )
    confirm_password = forms.CharField(
        label="Konfirmasi Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Ulangi password",
                "id": "id_confirm_password",
            }
        ),
    )
    goal = forms.ChoiceField(
        label="Tujuan Utama",
        choices=User.GOAL_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    dietary_preference = forms.ChoiceField(
        label="Preferensi Diet",
        choices=User.DIET_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    fitness_level = forms.ChoiceField(
        label="Level Kebugaran",
        choices=User.FITNESS_LEVEL_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "password", "confirm_password",
                  "goal", "dietary_preference", "fitness_level"]

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Email ini sudah terdaftar. Silakan gunakan email lain atau masuk.")
        return email.lower()

    def clean_password(self):
        password = self.cleaned_data.get("password")
        if password and len(password) < 8:
            raise ValidationError("Password minimal 8 karakter.")
        return password

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm = cleaned_data.get("confirm_password")
        if password and confirm and password != confirm:
            self.add_error("confirm_password", "Password dan konfirmasi password tidak cocok.")
        return cleaned_data


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "goal", "dietary_preference",
                  "fitness_level", "age", "weight_kg", "height_cm", "profile_picture"]
        labels = {
            "first_name": "Nama Depan",
            "last_name": "Nama Belakang",
            "goal": "Tujuan Kesehatan",
            "dietary_preference": "Preferensi Diet",
            "fitness_level": "Level Kebugaran",
            "age": "Usia",
            "weight_kg": "Berat Badan (kg)",
            "height_cm": "Tinggi Badan (cm)",
            "profile_picture": "Foto Profil",
        }
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "goal": forms.Select(attrs={"class": "form-select"}),
            "dietary_preference": forms.Select(attrs={"class": "form-select"}),
            "fitness_level": forms.Select(attrs={"class": "form-select"}),
            "age": forms.NumberInput(attrs={"class": "form-control", "min": 10, "max": 100}),
            "weight_kg": forms.NumberInput(attrs={"class": "form-control", "step": "0.1", "min": 20, "max": 300}),
            "height_cm": forms.NumberInput(attrs={"class": "form-control", "step": "0.1", "min": 100, "max": 250}),
        }

    def _check_range(self, field, low, high, label):
        value = self.cleaned_data.get(field)
        if value is not None and not (low <= value <= high):
            raise ValidationError(f"{label} harus di antara {low} dan {high}.")
        return value

    def clean_age(self):
        return self._check_range("age", 10, 100, "Usia")

    def clean_weight_kg(self):
        return self._check_range("weight_kg", 20, 300, "Berat badan")

    def clean_height_cm(self):
        return self._check_range("height_cm", 100, 250, "Tinggi badan")

    def clean_profile_picture(self):
        pic = self.cleaned_data.get("profile_picture")
        if pic and hasattr(pic, "size") and pic.size > 2 * 1024 * 1024:
            raise ValidationError("Ukuran foto profil maksimal 2 MB.")
        return pic
