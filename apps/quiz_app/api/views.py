"""Quiz generation and standard REST management."""
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..models import Quiz
from ..services.generation import generate_quiz
from .permissions import IsQuizOwner
from .serializers import (
    CreatedQuizSerializer,
    QuizCreateSerializer,
    QuizSerializer,
    QuizUpdateSerializer,
)


class QuizViewSet(viewsets.ModelViewSet):
    """Provide exactly the documented quiz operations."""

    queryset = Quiz.objects.prefetch_related("questions")
    serializer_class = QuizSerializer
    permission_classes = [IsAuthenticated, IsQuizOwner]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    pagination_class = None

    def get_queryset(self):
        """Scope lists to the owner; retain 403 for foreign detail objects."""
        queryset = super().get_queryset()
        if self.action == "list":
            return queryset.filter(owner=self.request.user)
        return queryset

    def get_serializer_class(self):
        """Select the serializer appropriate to the request."""
        if self.action == "create":
            return QuizCreateSerializer
        if self.action == "partial_update":
            return QuizUpdateSerializer
        return super().get_serializer_class()

    def create(self, request, *args, **kwargs):
        """Generate a full quiz from validated input."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quiz = generate_quiz(request.user, serializer.validated_data["url"])
        return Response(
            CreatedQuizSerializer(quiz).data, status=status.HTTP_201_CREATED,
        )

    def partial_update(self, request, *args, **kwargs):
        """Update allowed metadata and return the full quiz."""
        quiz = self.get_object()
        serializer = self.get_serializer(quiz, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(QuizSerializer(quiz).data)
