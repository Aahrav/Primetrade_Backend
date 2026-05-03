import re as _re

from django.contrib.auth import authenticate
from django.db import IntegrityError
from rest_framework import serializers

from apps.accounts.models import User
from apps.common.validators import sanitize_string


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=1, max_length=100)
    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(min_length=8, write_only=True)

    def validate_email(self, value: str) -> str:
        return value.strip().lower()

    def validate_name(self, value: str) -> str:
        try:
            return sanitize_string(value)
        except ValueError as exc:
            raise serializers.ValidationError("Name contains invalid characters") from exc

    def validate_password(self, value: str) -> str:
        text = str(value)
        if _re.search(r"<[^>]*>", text):
            raise serializers.ValidationError("Password contains invalid characters")
        return value

    def validate(self, attrs):
        extras = set(self.initial_data.keys()) - {"name", "email", "password"}
        if extras:
            raise serializers.ValidationError(
                {'non_field_errors': [f'Unexpected fields: {", ".join(sorted(extras))}']}
            )

        attrs['clean_name'] = sanitize_string(attrs['name'])
        qs = User.objects.filter(email__iexact=attrs['email'])
        if qs.exists():
            raise serializers.ValidationError({'non_field_errors': ['Email already registered']})
        return attrs

    def create(self, validated_data):  # type: ignore[override]
        name = sanitize_string(validated_data['clean_name'])
        email = validated_data['email'].lower().strip()
        password = validated_data['password']

        user = User(
            email=email,
            name=name,
            role=User.Role.USER,
        )
        user.set_password(password)

        try:
            user.save()
        except IntegrityError as exc:
            raise serializers.ValidationError(
                {'non_field_errors': ['Email already registered']}
            ) from exc
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        extras = set(self.initial_data.keys()) - {"email", "password"}
        if extras:
            raise serializers.ValidationError(
                {'non_field_errors': [f'Unexpected fields: {", ".join(sorted(extras))}']}
            )

        attrs['email_clean'] = attrs['email'].strip().lower()
        req = self.context.get('request')
        email = attrs['email_clean']
        password = attrs['password']

        user = authenticate(req, username=email, password=password)
        if user is None or not getattr(user, 'is_active', True):
            raise serializers.ValidationError({'non_field_errors': ['Invalid credentials']})
        attrs['user'] = user
        return attrs


class UserPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "name", "email", "role", "created_at")
        read_only_fields = fields
