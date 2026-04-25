from django.db import models
from health.models import Food, Exercise


class SimilarFood(models.Model):
    """Pre-computed food similarity cache (equivalent to Similar in smart-library)."""
    source = models.ForeignKey(Food, on_delete=models.CASCADE, related_name="similar_sources")
    target = models.ForeignKey(Food, on_delete=models.CASCADE, related_name="similar_targets")
    score = models.FloatField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("source", "target")
        ordering = ["-score"]

    def __str__(self):
        return f"{self.source.name} → {self.target.name} ({self.score:.2f})"


class SimilarExercise(models.Model):
    """Pre-computed exercise similarity cache."""
    source = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name="similar_sources")
    target = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name="similar_targets")
    score = models.FloatField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("source", "target")
        ordering = ["-score"]

    def __str__(self):
        return f"{self.source.name} → {self.target.name} ({self.score:.2f})"
