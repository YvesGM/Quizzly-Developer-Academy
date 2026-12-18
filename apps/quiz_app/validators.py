"""Strict YouTube URL and generated question validation."""
import re
from urllib.parse import parse_qs, urlsplit

from django.core.exceptions import ValidationError
from pydantic import BaseModel, Field, field_validator, model_validator

from .constants import OPTION_COUNT, QUESTION_COUNT

WATCH_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


def extract_video_id(parts):
    """Extract the ID from supported YouTube URL variants."""
    if parts.hostname == "youtu.be" and parts.path.count("/") == 1:
        return parts.path[1:]
    if parts.hostname in WATCH_HOSTS and parts.path == "/watch":
        return parse_qs(parts.query).get("v", [""])[0]
    if parts.hostname in WATCH_HOSTS and parts.path.startswith("/shorts/"):
        return parts.path.removeprefix("/shorts/")
    return ""


def normalize_youtube_url(value):
    """Allow only exact YouTube hosts and canonical single-video URLs."""
    try:
        parts = urlsplit(value.strip())
        if parts.scheme not in {"http", "https"}:
            raise ValueError
        if parts.username or parts.password or parts.port:
            raise ValueError
        video_id = extract_video_id(parts)
        if not VIDEO_ID.fullmatch(video_id):
            raise ValueError
    except (ValueError, AttributeError) as exc:
        raise ValidationError("Enter a valid YouTube video URL.") from exc
    return f"https://www.youtube.com/watch?v={video_id}"


def validate_options(values):
    """Normalize four answer options and reject invalid values."""
    options = [item.strip() for item in values]
    if any(not item or len(item) > 500 for item in options):
        raise ValueError("Options must contain 1–500 characters.")
    if len({item.casefold() for item in options}) != OPTION_COUNT:
        raise ValueError("Options must be distinct.")
    return options


class QuestionData(BaseModel):
    """Validate a generated or manually edited question."""

    question_title: str = Field(min_length=1, max_length=1000)
    question_options: list[str] = Field(
        min_length=OPTION_COUNT, max_length=OPTION_COUNT,
    )
    answer: str

    @model_validator(mode="after")
    def check_options(self):
        """Reject blank, duplicate and inconsistent answer options."""
        options = validate_options(self.question_options)
        self.answer = self.answer.strip()
        if self.answer not in options:
            raise ValueError("Answer must match an option.")
        self.question_options = options
        self.question_title = self.question_title.strip()
        if not self.question_title:
            raise ValueError("Question title must not be blank.")
        return self


class QuizData(BaseModel):
    """Validate all generated quiz content before persistence."""

    title: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1, max_length=4000)
    questions: list[QuestionData] = Field(
        min_length=QUESTION_COUNT, max_length=QUESTION_COUNT,
    )

    @field_validator("title", "description")
    @classmethod
    def clean_text(cls, value):
        """Reject whitespace-only quiz metadata."""
        value = value.strip()
        if not value:
            raise ValueError("Text must not be blank.")
        return value

    @model_validator(mode="after")
    def distinct_questions(self):
        """Require distinct question titles."""
        titles = {q.question_title.casefold() for q in self.questions}
        if len(titles) != QUESTION_COUNT:
            raise ValueError("Questions must be distinct.")
        return self
