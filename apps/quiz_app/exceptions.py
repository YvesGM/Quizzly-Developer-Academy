"""Public quiz processing errors."""
from rest_framework.exceptions import APIException, ValidationError


class VideoInputError(ValidationError):
    """Indicate an unusable or unsupported video."""


class GenerationError(APIException):
    """Indicate a failure in an external or local generation service."""

    status_code = 500
    default_detail = "Quiz generation failed. Please try again later."
    default_code = "generation_failed"
