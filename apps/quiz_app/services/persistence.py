"""Persist validated quiz content atomically."""
from django.db import transaction

from ..models import Question, Quiz


@transaction.atomic
def save_quiz(owner, url, data):
    """Create a complete quiz and its ordered questions in one transaction."""
    quiz = Quiz.objects.create(
        owner=owner, video_url=url, title=data.title,
        description=data.description,
    )
    Question.objects.bulk_create([
        Question(quiz=quiz, position=index, **question.model_dump())
        for index, question in enumerate(data.questions, start=1)
    ])
    return quiz
