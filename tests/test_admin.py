"""Validate quiz and question admin forms and integrity controls."""
import json

from django.contrib import admin
from django.test import TestCase

from apps.auth_app.models import AuthSession, User
from apps.quiz_app.admin import QuestionForm, QuestionInline, QuizForm
from apps.quiz_app.models import Question, Quiz
from apps.quiz_app.services.persistence import save_quiz

from .fixtures import SHORT_URL, VIDEO_URL, create_user, quiz_data


class QuizAdminTests(TestCase):
    """Check administrative editing without altering quiz cardinality."""

    @classmethod
    def setUpTestData(cls):
        """Create a real persisted quiz for admin validation."""
        cls.owner = create_user()
        cls.quiz = save_quiz(cls.owner, VIDEO_URL, quiz_data())
        cls.question = cls.quiz.questions.first()

    def question_form(self, **overrides):
        """Construct an edit form bound to an existing question."""
        q = self.question
        data = {
            "quiz": self.quiz.pk, "position": q.position,
            "question_title": q.question_title, "answer": q.answer,
            "question_options": json.dumps(q.question_options),
        }
        return QuestionForm(data | overrides, instance=q)

    def test_edit_question(self):
        """Accept a valid change to an existing question."""
        form = self.question_form(question_title="Updated question?")
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.question.refresh_from_db()
        self.assertEqual(self.question.question_title, "Updated question?")

    def test_invalid_question_options(self):
        """Reject unmatched answers and duplicate answer options."""
        cases = (
            {"answer": "Unknown"},
            {"question_options": '["A","A","B","C"]'},
        )
        for changes in cases:
            form = self.question_form(**changes)
            self.assertFalse(form.is_valid())
            self.assertTrue(form.non_field_errors())

    def test_quiz_form_normalizes_url(self):
        """Normalize an authorized YouTube share URL in the admin form."""
        form = QuizForm({
            "owner": self.owner.pk, "title": "Edited title",
            "description": "Edited text", "video_url": SHORT_URL,
        }, instance=self.quiz)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["video_url"], VIDEO_URL)

    def test_admin_permissions(self):
        """Prevent adding or deleting individual questions."""
        quiz_admin = admin.site._registry[Quiz]
        question_admin = admin.site._registry[Question]
        inline = QuestionInline(Quiz, admin.site)
        self.assertFalse(quiz_admin.has_add_permission(None))
        self.assertFalse(question_admin.has_add_permission(None))
        self.assertFalse(
            question_admin.has_delete_permission(None, self.question),
        )
        self.assertFalse(inline.has_add_permission(None, self.quiz))
        self.assertFalse(inline.can_delete)

    def test_model_display_names(self):
        """Render descriptive names for quiz and question records."""
        self.assertEqual(str(self.quiz), self.quiz.title)
        self.assertEqual(str(self.question), self.question.question_title)

    def test_explicit_model_metadata(self):
        """Check Academy-required model labels and default ordering."""
        expected = (
            (User, "user", "users", ["username"]),
            (AuthSession, "authentication session", "authentication sessions",
             ["-expires_at", "pk"]),
            (Quiz, "quiz", "quizzes", ["-created_at", "-pk"]),
            (Question, "question", "questions", ["position", "pk"]),
        )
        for model, singular, plural, ordering in expected:
            self.assertEqual(model._meta.verbose_name, singular)
            self.assertEqual(model._meta.verbose_name_plural, plural)
            self.assertEqual(model._meta.ordering, ordering)
