"""Serializers matching the Academy API contract."""
from django.core.exceptions import ValidationError
from rest_framework import serializers

from ..models import Question, Quiz
from ..validators import normalize_youtube_url


class QuizCreateSerializer(serializers.Serializer):
    """Validate and normalize the input video URL."""

    url = serializers.CharField(max_length=2048)

    def validate_url(self, value):
        """Normalize supported YouTube links."""
        try:
            return normalize_youtube_url(value)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc


class QuestionSerializer(serializers.ModelSerializer):
    """Serialize a question for the existing frontend."""

    class Meta:
        """Select the documented question response fields."""

        model = Question
        fields = ["id", "question_title", "question_options", "answer"]


class CreatedQuestionSerializer(QuestionSerializer):
    """Include question timestamps in the generation response."""

    class Meta(QuestionSerializer.Meta):
        """Include generation timestamps."""

        fields = [*QuestionSerializer.Meta.fields, "created_at", "updated_at"]


class QuizSerializer(serializers.ModelSerializer):
    """Serialize the documented nested quiz representation."""

    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        """Select quiz response fields and immutable metadata."""

        model = Quiz
        fields = [
            "id", "title", "description", "created_at", "updated_at",
            "video_url", "questions",
        ]
        read_only_fields = [
            "id", "created_at", "updated_at", "video_url", "questions",
        ]


class CreatedQuizSerializer(QuizSerializer):
    """Serialize the complete creation response."""

    questions = CreatedQuestionSerializer(many=True, read_only=True)


class QuizUpdateSerializer(serializers.ModelSerializer):
    """Permit only title and description changes."""

    description = serializers.CharField(max_length=4000)

    class Meta:
        """Select editable quiz metadata."""

        model = Quiz
        fields = ["title", "description"]

    def validate(self, attrs):
        """Reject attempts to update immutable fields."""
        if set(self.initial_data) - set(self.fields):
            raise serializers.ValidationError(
                "Only title and description may be updated.",
            )
        if not attrs:
            raise serializers.ValidationError("Provide at least one field.")
        return attrs
