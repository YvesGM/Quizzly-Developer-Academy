"""Quiz data models."""
from django.conf import settings
from django.db import models


class Quiz(models.Model):
    """A quiz generated for one account."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="quizzes",
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    video_url = models.URLField(max_length=2048)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Configure quiz display names and ordering."""

        verbose_name = "quiz"
        verbose_name_plural = "quizzes"
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        """Return the quiz title."""
        return self.title


class Question(models.Model):
    """One single-choice question with four text options."""

    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="questions",
    )
    question_title = models.TextField()
    question_options = models.JSONField()
    answer = models.TextField()
    position = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Configure question display names, ordering and uniqueness."""

        verbose_name = "question"
        verbose_name_plural = "questions"
        ordering = ["position", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["quiz", "position"], name="unique_quiz_position",
            ),
        ]

    def __str__(self):
        """Return the question text."""
        return self.question_title
