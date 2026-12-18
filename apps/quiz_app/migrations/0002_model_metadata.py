"""Add explicit display labels without changing quiz database fields."""
from django.db import migrations


class Migration(migrations.Migration):
    """Set metadata for quizzes and questions."""

    dependencies = [("quiz_app", "0001_initial")]
    operations = [
        migrations.AlterModelOptions(
            name="quiz",
            options={
                "verbose_name": "quiz",
                "verbose_name_plural": "quizzes",
                "ordering": ["-created_at", "-pk"],
            },
        ),
        migrations.AlterModelOptions(
            name="question",
            options={
                "verbose_name": "question",
                "verbose_name_plural": "questions",
                "ordering": ["position", "pk"],
            },
        ),
    ]
