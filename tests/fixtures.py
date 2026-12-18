"""Deterministic quiz data and isolated account fixtures."""
from django.contrib.auth import get_user_model

from apps.quiz_app.validators import QuizData

VIDEO_URL = "https://www.youtube.com/watch?v=abcdefghijk"
SHORT_URL = "https://youtu.be/abcdefghijk?si=test"
PASSWORD = "QuizTest9!Secure"


def registration_data(username="quizowner"):
    """Build a valid registration payload."""
    return {
        "username": username, "email": f"{username}@example.com",
        "password": PASSWORD, "confirmed_password": PASSWORD,
    }


def create_user(username="quizowner"):
    """Create an independent test account."""
    data = registration_data(username)
    data.pop("confirmed_password")
    return get_user_model().objects.create_user(**data)


def question_payload(index=1):
    """Build a single valid, distinct question."""
    return {
        "question_title": f"Question {index}?",
        "question_options": ["Alpha", "Beta", "Gamma", "Delta"],
        "answer": "Beta",
    }


def quiz_payload():
    """Build a complete quiz with ten distinct questions."""
    return {
        "title": "Sample quiz", "description": "A test quiz.",
        "questions": [question_payload(i) for i in range(1, 11)],
    }


def quiz_data():
    """Return a validated quiz fixture."""
    return QuizData.model_validate(quiz_payload())
