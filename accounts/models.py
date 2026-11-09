from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    GOAL_CHOICES = [
        ("weight_loss", "Weight Loss"),
        ("muscle_gain", "Muscle Gain"),
        ("endurance", "Endurance"),
        ("flexibility", "Flexibility"),
        ("energy", "Energy Boost"),
        ("stress_relief", "Stress Relief"),
    ]
    DIET_CHOICES = [
        ("none", "No Restrictions"),
        ("vegetarian", "Vegetarian"),
        ("vegan", "Vegan"),
        ("low_carb", "Low-Carb"),
        ("high_protein", "High Protein"),
        ("dairy_free", "Dairy-Free"),
    ]
    FITNESS_LEVEL_CHOICES = [
        ("beginner", "Beginner"),
        ("intermediate", "Intermediate"),
        ("advanced", "Advanced"),
    ]

    profile_picture = models.ImageField(
        upload_to="profiles/", null=True, blank=True
    )
    goal = models.CharField(
        max_length=20, choices=GOAL_CHOICES, default="weight_loss"
    )
    dietary_preference = models.CharField(
        max_length=20, choices=DIET_CHOICES, default="none"
    )
    fitness_level = models.CharField(
        max_length=20, choices=FITNESS_LEVEL_CHOICES, default="beginner"
    )
    age = models.PositiveIntegerField(null=True, blank=True)
    weight_kg = models.FloatField(null=True, blank=True)
    height_cm = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = "auth_user"

    def save(self, *args, **kwargs):
        if not self.username:
            self.username = self._generate_unique_username()
        super().save(*args, **kwargs)

    def _generate_unique_username(self):
        """Username dibuat dari bagian depan email; jika sudah dipakai, diberi akhiran angka
        (rina, rina1, rina2, ...) agar dua email berbeda dengan awalan sama tetap bisa mendaftar."""
        base = (self.email.split("@")[0] or "user")[:140]
        candidate, n = base, 1
        while type(self).objects.filter(username=candidate).exclude(pk=self.pk).exists():
            candidate = f"{base}{n}"
            n += 1
        return candidate

    @property
    def get_first_name(self):
        return self.first_name or self.username

    @property
    def get_full_name(self):
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username

    @property
    def get_profile_picture(self):
        if self.profile_picture:
            return self.profile_picture.url
        return "https://i.pravatar.cc/96"

    @property
    def bmi(self):
        if self.weight_kg and self.height_cm:
            h = self.height_cm / 100
            return round(self.weight_kg / (h * h), 1)
        return None

    def __str__(self):
        return self.get_full_name
