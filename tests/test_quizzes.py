"""Quiz API contracts, ownership and atomic persistence tests."""
from unittest.mock import patch

from django.db import IntegrityError
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from apps.auth_app.services import issue_tokens
from apps.quiz_app.exceptions import GenerationError, VideoInputError
from apps.quiz_app.models import Question, Quiz
from apps.quiz_app.services.persistence import save_quiz

from .fixtures import SHORT_URL, VIDEO_URL, create_user, quiz_data

PIPELINE = "apps.quiz_app.services.generation."


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class QuizApiTests(APITestCase):
    """Use real database records and JWT authentication with mocked I/O."""

    def setUp(self):
        """Create independent owner and foreign accounts."""
        self.owner = create_user()
        self.other = create_user("otheruser")
        self.authenticate(self.owner)
        self.list_url = reverse("quiz-list")

    def authenticate(self, user):
        """Set valid session cookies for the requested account."""
        access, refresh = issue_tokens(user)
        self.client.cookies["access_token"] = str(access)
        self.client.cookies["refresh_token"] = str(refresh)

    def create_quiz(self, url=VIDEO_URL):
        """Run actual orchestration and persistence without external I/O."""
        with patch(PIPELINE + "prepare_audio", return_value="audio.wav"), \
             patch(PIPELINE + "transcribe_audio", return_value="Text"), \
             patch(PIPELINE + "generate_content", return_value=quiz_data()):
            return self.client.post(self.list_url, {"url": url}, format="json")

    def test_create_quiz(self):
        """Generate ten ordered questions with the creation response."""
        response = self.create_quiz(SHORT_URL)
        self.assertEqual(response.status_code, 201)
        quiz = Quiz.objects.get(owner=self.owner)
        self.assertEqual(quiz.video_url, VIDEO_URL)
        self.assertEqual(response.data["id"], quiz.pk)
        self.assertEqual(len(response.data["questions"]), 10)
        positions = list(quiz.questions.values_list("position", flat=True))
        self.assertEqual(positions, list(range(1, 11)))
        self.assert_created_questions(response.data["questions"])

    def assert_created_questions(self, questions):
        """Check answer options and timestamps for all created questions."""
        for question in questions:
            self.assertEqual(len(question["question_options"]), 4)
            self.assertIn(question["answer"], question["question_options"])
            self.assertIn("created_at", question)

    def test_invalid_urls(self):
        """Reject unsupported input before invoking generation."""
        for data in ({}, {"url": "https://example.com"}, {"url": "invalid"}):
            with patch(PIPELINE + "prepare_audio") as prepare:
                response = self.client.post(self.list_url, data)
                self.assertEqual(response.status_code, 400)
                prepare.assert_not_called()
        self.assertFalse(Quiz.objects.exists())

    def test_generation_failures(self):
        """Return failure responses without partial database writes."""
        cases = (
            (VideoInputError("Unavailable"), 400), (GenerationError(), 500),
        )
        for error, expected in cases:
            with patch(PIPELINE + "prepare_audio", side_effect=error):
                response = self.client.post(self.list_url, {"url": VIDEO_URL})
                self.assertEqual(response.status_code, expected)
        self.assertFalse(Quiz.objects.exists())
        self.assertFalse(Question.objects.exists())

    def test_list_and_detail(self):
        """Return only the owner's records and the documented nested detail."""
        quiz = save_quiz(self.owner, VIDEO_URL, quiz_data())
        save_quiz(self.other, VIDEO_URL, quiz_data())
        response = self.client.get(self.list_url)
        self.assertEqual([item["id"] for item in response.data], [quiz.pk])
        detail = self.client.get(reverse("quiz-detail", args=[quiz.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.data["questions"]), 10)
        self.assertNotIn("created_at", detail.data["questions"][0])

    def test_partial_update(self):
        """Persist only supplied editable fields."""
        quiz = save_quiz(self.owner, VIDEO_URL, quiz_data())
        url = reverse("quiz-detail", args=[quiz.pk])
        response = self.patch_quiz(url, {"title": "New title"})
        self.assertEqual(response.status_code, 200)
        response = self.patch_quiz(url, {"description": "New text"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "New title")
        quiz.refresh_from_db()
        self.assertEqual(quiz.description, "New text")

    def patch_quiz(self, url, data):
        """Submit a JSON partial update to a quiz."""
        return self.client.patch(url, data, format="json")

    def test_reject_invalid_updates(self):
        """Reject blank, empty and immutable updates and unsupported PUT."""
        quiz = save_quiz(self.owner, VIDEO_URL, quiz_data())
        url = reverse("quiz-detail", args=[quiz.pk])
        for data in ({}, {"title": ""}, {"video_url": VIDEO_URL}):
            self.assertEqual(self.patch_quiz(url, data).status_code, 400)
        response = self.client.put(url, {}, format="json")
        self.assertEqual(response.status_code, 405)

    def test_foreign_object_permissions(self):
        """Forbid reading, changing and deleting another user's quiz."""
        quiz = save_quiz(self.other, VIDEO_URL, quiz_data())
        url = reverse("quiz-detail", args=[quiz.pk])
        self.assertEqual(self.client.get(url).status_code, 403)
        response = self.patch_quiz(url, {"title": "Foreign"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.assertTrue(Quiz.objects.filter(pk=quiz.pk).exists())

    def test_delete_and_missing_object(self):
        """Delete quiz questions by cascade and return 404 on later access."""
        quiz = save_quiz(self.owner, VIDEO_URL, quiz_data())
        url = reverse("quiz-detail", args=[quiz.pk])
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(Question.objects.filter(quiz_id=quiz.pk).exists())
        self.assertEqual(self.client.get(url).status_code, 404)
        response = self.patch_quiz(url, {"title": "Missing"})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)

    def test_anonymous_creation(self):
        """Reject anonymous generation before making external calls."""
        self.client.cookies.clear()
        with patch(PIPELINE + "prepare_audio") as prepare:
            response = self.client.post(self.list_url, {"url": VIDEO_URL})
            self.assertEqual(response.status_code, 401)
            prepare.assert_not_called()

    def test_atomic_save(self):
        """Roll back the quiz when question persistence fails."""
        with patch.object(
            Question.objects, "bulk_create", side_effect=IntegrityError,
        ):
            with self.assertRaises(IntegrityError):
                save_quiz(self.owner, VIDEO_URL, quiz_data())
        self.assertFalse(Quiz.objects.exists())
