"""Admin tools for quiz and question editing."""
from django import forms
from django.contrib import admin
from pydantic import ValidationError

from .constants import QUESTION_COUNT
from .models import Question, Quiz
from .validators import QuestionData, normalize_youtube_url


class QuestionForm(forms.ModelForm):
    """Enforce valid answer options during administrative editing."""

    class Meta:
        """Select editable question fields."""

        model = Question
        fields = [
            "quiz", "question_title", "question_options", "answer", "position",
        ]

    def clean(self):
        """Validate the complete question."""
        data = super().clean()
        fields = ["question_title", "question_options", "answer"]
        if all(field in data for field in fields):
            try:
                payload = {field: data[field] for field in fields}
                QuestionData.model_validate(payload)
            except ValidationError as exc:
                raise forms.ValidationError(
                    "Use four distinct options and one matching answer.",
                ) from exc
        return data


class QuizForm(forms.ModelForm):
    """Validate quiz video links."""

    class Meta:
        """Select editable quiz fields."""

        model = Quiz
        fields = ["owner", "title", "description", "video_url"]

    def clean_video_url(self):
        """Store a canonical YouTube URL."""
        return normalize_youtube_url(self.cleaned_data["video_url"])


class QuestionInline(admin.TabularInline):
    """Edit all existing questions alongside the quiz."""

    model = Question
    form = QuestionForm
    extra = 0
    max_num = QUESTION_COUNT
    can_delete = False
    readonly_fields = ["position"]

    def has_add_permission(self, request, obj=None):
        """Do not permit adding questions to generated quizzes."""
        return False


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    """Manage generated quizzes and their questions."""

    form = QuizForm
    list_display = ["title", "owner", "created_at", "updated_at"]
    list_filter = ["created_at", "owner"]
    search_fields = ["title", "description", "owner__username"]
    readonly_fields = ["owner", "video_url", "created_at", "updated_at"]
    inlines = [QuestionInline]

    def has_add_permission(self, request):
        """Create quizzes through the validated generation API only."""
        return False


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    """Edit individual existing questions."""

    form = QuestionForm
    list_display = ["quiz", "position", "question_title"]
    list_filter = ["quiz"]
    search_fields = ["question_title", "quiz__title"]
    readonly_fields = ["quiz", "position", "created_at", "updated_at"]

    def has_add_permission(self, request):
        """Maintain the fixed number of questions."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Prevent individual deletion from breaking quiz integrity."""
        return False
