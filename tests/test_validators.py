"""YouTube URL and structured generation validation tests."""
from django.core.exceptions import ValidationError as DjangoValidationError
from django.test import SimpleTestCase
from pydantic import ValidationError

from apps.quiz_app.validators import (
    QuestionData,
    QuizData,
    normalize_youtube_url,
)

from .fixtures import SHORT_URL, VIDEO_URL, question_payload, quiz_payload


class YouTubeValidationTests(SimpleTestCase):
    """Verify supported URL variants and reject invalid inputs."""

    def test_normalization(self):
        """Normalize watch, short-share and Shorts URLs."""
        urls = (
            VIDEO_URL, SHORT_URL, "https://m.youtube.com/watch?v=abcdefghijk",
            "https://www.youtube.com/shorts/abcdefghijk",
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(normalize_youtube_url(url), VIDEO_URL)

    def test_invalid_urls(self):
        """Reject deceptive domains, credentials, ports and malformed IDs."""
        urls = [
            None, "ftp://youtube.com/watch?v=abcdefghijk",
            "https://a@youtube.com/watch?v=abcdefghijk",
            "https://youtube.com:444/watch?v=abcdefghijk",
            "https://youtube.com.example.org/watch?v=abcdefghijk",
            "https://youtube.com/playlist?list=x", "https://youtu.be/short",
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertRaises(
                    DjangoValidationError, normalize_youtube_url, url,
                )


class GeneratedDataTests(SimpleTestCase):
    """Require a complete and consistent structured quiz."""

    def test_invalid_question_data(self):
        """Reject blank strings, duplicate options and unmatched answers."""
        cases = [
            {"question_options": [" ", "Beta", "Gamma", "Delta"]},
            {"question_options": ["Beta", "beta", "Gamma", "Delta"]},
            {"answer": "Unknown"}, {"question_title": "   "},
            {"question_options": ["Alpha", "Beta", "Gamma"]},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                self.assertRaises(
                    ValidationError, QuestionData.model_validate,
                    question_payload() | changes,
                )

    def test_normalizes_question_text(self):
        """Trim all generated strings consistently."""
        data = question_payload() | {
            "question_title": "  Question? ", "answer": " Beta ",
        }
        question = QuestionData.model_validate(data)
        self.assertEqual(question.question_title, "Question?")
        self.assertEqual(question.answer, "Beta")

    def test_invalid_quiz_data(self):
        """Reject incomplete quizzes, duplicates and blank metadata."""
        data = quiz_payload()
        cases = [
            {"title": "   "}, {"description": "   "},
            {"questions": data["questions"][:9]},
            {"questions": [question_payload()] * 10},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                self.assertRaises(ValidationError, QuizData.model_validate,
                                  data | changes)

    def test_valid_quiz_data(self):
        """Accept a complete quiz and trim metadata."""
        payload = quiz_payload() | {"title": "  Sample quiz  "}
        data = QuizData.model_validate(payload)
        self.assertEqual(data.title, "Sample quiz")
        self.assertEqual(len(data.questions), 10)
