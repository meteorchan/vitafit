from django.conf import settings
from django.db import models
from django.utils.text import slugify


class FoodCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="food_categories/", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Food Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ExerciseCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="exercise_categories/", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Exercise Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Food(models.Model):
    MEAL_TIME_CHOICES = [
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("dinner", "Dinner"),
        ("snack", "Snack"),
        ("any", "Any Time"),
    ]
    DIET_TAG_CHOICES = [
        ("vegetarian", "Vegetarian"),
        ("vegan", "Vegan"),
        ("gluten_free", "Gluten-Free"),
        ("dairy_free", "Dairy-Free"),
        ("low_carb", "Low-Carb"),
        ("high_protein", "High Protein"),
        ("keto", "Keto"),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    category = models.ForeignKey(FoodCategory, on_delete=models.CASCADE, related_name="foods")
    description = models.TextField()
    ingredients = models.TextField(help_text="Comma-separated list of ingredients")
    meal_time = models.CharField(max_length=20, choices=MEAL_TIME_CHOICES, default="any")
    cover_image = models.ImageField(upload_to="food_covers/", null=True, blank=True)

    # Nutrition per serving
    calories = models.IntegerField(default=0, help_text="kcal per serving")
    protein_g = models.FloatField(default=0, help_text="Protein in grams")
    carbs_g = models.FloatField(default=0, help_text="Carbohydrates in grams")
    fat_g = models.FloatField(default=0, help_text="Fat in grams")
    fiber_g = models.FloatField(default=0, null=True, blank=True, help_text="Fiber in grams (kosong jika tidak tersedia di sumber data)")
    serving_size = models.CharField(max_length=50, default="1 serving")

    # Diet compatibility tags (comma-separated)
    diet_tags = models.CharField(max_length=255, blank=True, help_text="e.g. vegetarian,gluten_free")

    # Goals this food supports (comma-separated)
    goal_tags = models.CharField(max_length=255, blank=True, help_text="e.g. weight_loss,muscle_gain")

    # Aggregated stats (updated by signals/tasks)
    total_logged = models.IntegerField(default=0)
    total_rating = models.FloatField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-total_logged"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def diet_tag_list(self):
        return [t.strip() for t in self.diet_tags.split(",") if t.strip()]

    @property
    def goal_tag_list(self):
        return [t.strip() for t in self.goal_tags.split(",") if t.strip()]

    def __str__(self):
        return self.name


class Exercise(models.Model):
    LEVEL_CHOICES = [
        ("beginner", "Beginner"),
        ("intermediate", "Intermediate"),
        ("advanced", "Advanced"),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    category = models.ForeignKey(ExerciseCategory, on_delete=models.CASCADE, related_name="exercises")
    description = models.TextField()
    instructions = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to="exercise_covers/", null=True, blank=True)

    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default="beginner")
    duration_minutes = models.IntegerField(default=30, help_text="Default duration in minutes")
    calories_burned = models.IntegerField(default=0, help_text="Estimated kcal burned per session")
    muscles_targeted = models.CharField(max_length=255, blank=True, help_text="Comma-separated muscle groups")
    equipment_needed = models.CharField(max_length=255, blank=True, default="None")

    # Goal compatibility tags (comma-separated)
    goal_tags = models.CharField(max_length=255, blank=True)

    # Aggregated stats
    total_logged = models.IntegerField(default=0)
    total_duration = models.IntegerField(default=0, help_text="Total minutes logged by all users")
    total_rating = models.FloatField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-total_logged"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def goal_tag_list(self):
        return [t.strip() for t in self.goal_tags.split(",") if t.strip()]

    @property
    def muscle_list(self):
        return [m.strip() for m in self.muscles_targeted.split(",") if m.strip()]

    def __str__(self):
        return self.name


class FoodLog(models.Model):
    """Tracks foods a user has logged (equivalent to Loan/Reading in library)."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="food_logs")
    food = models.ForeignKey(Food, on_delete=models.CASCADE, related_name="logs")
    servings = models.FloatField(default=1.0)
    logged_at = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-logged_at"]

    @property
    def total_calories(self):
        return int(self.food.calories * self.servings)

    def __str__(self):
        return f"{self.user.username} - {self.food.name}"


class ExerciseLog(models.Model):
    """Tracks exercise sessions (equivalent to Reading sessions in library)."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="exercise_logs")
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name="logs")
    duration_minutes = models.IntegerField(default=0)
    calories_burned = models.IntegerField(default=0)
    logged_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-logged_at"]

    def __str__(self):
        return f"{self.user.username} - {self.exercise.name} ({self.duration_minutes} min)"


class FoodRating(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    food = models.ForeignKey(Food, on_delete=models.CASCADE, related_name="ratings")
    rating = models.IntegerField(default=0)
    review = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "food")

    def __str__(self):
        return f"{self.user.username} - {self.food.name} ({self.rating}★)"


class ExerciseRating(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name="ratings")
    rating = models.IntegerField(default=0)
    review = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "exercise")

    def __str__(self):
        return f"{self.user.username} - {self.exercise.name} ({self.rating}★)"
