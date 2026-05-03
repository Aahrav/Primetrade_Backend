from rest_framework import serializers

from apps.accounts.serializers import UserPublicSerializer
from apps.common.validators import sanitize_string
from apps.tasks.models import Task


class TaskMinimalSerializer(serializers.ModelSerializer):
    """Standard task row (used for non-admin list/detail)."""

    user_id = serializers.IntegerField(source="user.id")

    class Meta:
        model = Task
        fields = (
            "id",
            "title",
            "description",
            "status",
            "user_id",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class TaskPublicSerializer(serializers.ModelSerializer):
    """Admin views include nested owner context."""

    user_id = serializers.IntegerField(source="user.id")
    owner = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Task
        fields = (
            "id",
            "title",
            "description",
            "status",
            "user_id",
            "created_at",
            "updated_at",
            "owner",
        )
        read_only_fields = fields

    def get_owner(self, obj):  # type: ignore[override]
        return UserPublicSerializer(obj.user).data


class TaskCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ("title", "description")

    def validate_title(self, value):
        stripped = str(value).strip()
        if not stripped:
            raise serializers.ValidationError("Title cannot be empty")
        try:
            return sanitize_string(stripped)
        except ValueError as exc:
            raise serializers.ValidationError("Title contains invalid characters") from exc

    def validate_description(self, value):
        if value in (None, ""):
            return ""
        stripped = str(value).strip()
        try:
            return sanitize_string(stripped)
        except ValueError as exc:
            raise serializers.ValidationError("Description contains invalid characters") from exc

    def validate(self, attrs):
        extras = set(self.initial_data.keys()) - {"title", "description"}
        if extras:
            raise serializers.ValidationError(
                {'non_field_errors': [f'Unexpected fields: {", ".join(sorted(extras))}']}
            )
        return attrs


class TaskUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ("title", "description", "status")

    def validate_title(self, value):
        if value is None:
            raise serializers.ValidationError('Title cannot be empty')
        stripped = str(value).strip()
        if not stripped:
            raise serializers.ValidationError('Title cannot be empty')
        try:
            return sanitize_string(stripped)
        except ValueError as exc:
            raise serializers.ValidationError('Title contains invalid characters') from exc

    def validate_description(self, value):
        if value in (None, ""):
            return ""
        stripped = str(value).strip()
        try:
            return sanitize_string(stripped)
        except ValueError as exc:
            raise serializers.ValidationError('Description contains invalid characters') from exc

    def validate_status(self, value):
        if value is None:
            return value
        if value not in Task.Status.values:
            raise serializers.ValidationError('Status must be pending or done')
        return value

    def validate(self, attrs):
        extras = set(self.initial_data.keys()) - {'title', 'description', 'status'}
        if extras:
            raise serializers.ValidationError(
                {'non_field_errors': [f'Unexpected fields: {", ".join(sorted(extras))}']}
            )
        return attrs
