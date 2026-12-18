"""Account input validation and response serialization."""
import re

from django.contrib.auth import authenticate, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed

from ..models import User


class UserSerializer(serializers.ModelSerializer):
    """Expose public account fields only."""

    class Meta:
        """Select the public account fields."""

        model = User
        fields = ["id", "username", "email"]


class RegistrationSerializer(serializers.ModelSerializer):
    """Validate new accounts and hash passwords before saving."""

    username = serializers.CharField(min_length=3, max_length=150)
    password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=128,
    )
    confirmed_password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=128,
    )

    class Meta:
        """Select the registration input fields."""

        model = User
        fields = ["username", "email", "password", "confirmed_password"]

    def validate_username(self, value):
        """Enforce Django username syntax and uniqueness."""
        for validator in User._meta.get_field("username").validators:
            validator(value)
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already exists.")
        return value

    def validate_email(self, value):
        """Reject duplicate email addresses case-insensitively."""
        value = value.lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Email already exists.")
        return value

    def validate_password_pair(self, attrs):
        """Check confirmation and password complexity."""
        password = attrs["password"]
        if password != attrs["confirmed_password"]:
            raise serializers.ValidationError({
                "confirmed_password": "Passwords do not match.",
            })
        if not re.fullmatch(r"(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{6,}", password):
            raise serializers.ValidationError({
                "password": "Use 6+ characters, upper/lowercase and a digit.",
            })

    def validate(self, attrs):
        """Check the password pair and Django password validators."""
        self.validate_password_pair(attrs)
        password = attrs["password"]
        try:
            password_validation.validate_password(password, User(
                username=attrs["username"], email=attrs["email"],
            ))
        except DjangoValidationError as exc:
            raise serializers.ValidationError({
                "password": exc.messages,
            }) from exc
        return attrs

    def create(self, validated_data):
        """Create an account while handling uniqueness races."""
        validated_data.pop("confirmed_password")
        try:
            with transaction.atomic():
                return User.objects.create_user(**validated_data)
        except IntegrityError as exc:
            raise serializers.ValidationError(
                "Username or email already exists.",
            ) from exc


class LoginSerializer(serializers.Serializer):
    """Authenticate credentials without exposing account existence."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        """Return the authenticated user or a generic failure."""
        user = authenticate(request=self.context.get("request"), **attrs)
        if user is None:
            raise AuthenticationFailed("Invalid username or password.")
        return {"user": user}
