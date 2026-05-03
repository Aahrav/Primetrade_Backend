"""Task CRUD with Redis-backed task list caching."""

import json

from django.core.cache import cache
from django.db import transaction
from rest_framework import generics, status
from rest_framework.response import Response

from apps.accounts.models import User
from apps.tasks.cache_utils import cache_key_for, tasks_cache_delete_for_user_ids, ttl
from apps.tasks.models import Task
from apps.tasks.permissions import AuthenticatedJWT, OwnerOrAdmin
from apps.tasks.serializers import (
    TaskCreateSerializer,
    TaskMinimalSerializer,
    TaskPublicSerializer,
    TaskUpdateSerializer,
)


class TaskCollectionView(generics.ListCreateAPIView):
    queryset = Task.objects.select_related('user')
    permission_classes = (AuthenticatedJWT,)

    def get_serializer_class(self):  # type: ignore[override]
        if self.request.method == 'POST':
            return TaskCreateSerializer
        return TaskMinimalSerializer if self.request.user.role != User.Role.ADMIN else TaskPublicSerializer

    def get_queryset(self):  # type: ignore[override]
        user = self.request.user
        if user.role == User.Role.ADMIN:
            return Task.objects.select_related('user').order_by('-created_at')
        return Task.objects.filter(user=user).select_related('user').order_by('-created_at')

    def list(self, request, *args, **kwargs):  # type: ignore[override]
        key = cache_key_for(request.user)
        cached = cache.get(key)
        if cached:
            try:
                payload = json.loads(cached)
                return Response(payload, status=status.HTTP_200_OK)
            except json.JSONDecodeError:
                cache.delete(key)

        queryset = self.filter_queryset(self.get_queryset())
        serializer_cls = (
            TaskPublicSerializer if request.user.role == User.Role.ADMIN else TaskMinimalSerializer
        )
        serializer = serializer_cls(queryset, many=True, context={'request': request})
        body = {'tasks': serializer.data}

        cache.set(key, json.dumps(body, default=str), ttl())
        return Response(body, status=status.HTTP_200_OK)

    @transaction.atomic
    def create(self, request, *args, **kwargs):  # type: ignore[override]
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        tasks_cache_delete_for_user_ids([request.user.id])

        instance = serializer.instance
        snapshot = TaskMinimalSerializer(instance, context={"request": request}).data

        shaped = {
            'id': snapshot['id'],
            'title': snapshot['title'],
            'description': snapshot['description'],
            'status': snapshot['status'],
            'user_id': snapshot['user_id'],
            'created_at': snapshot['created_at'],
        }

        headers = self.get_success_headers(serializer.data)
        return Response({'task': shaped}, status=status.HTTP_201_CREATED, headers=headers)


class TaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Task.objects.select_related('user')
    permission_classes = (AuthenticatedJWT, OwnerOrAdmin)

    lookup_field = 'id'
    lookup_url_kwarg = 'id'

    def get_serializer_class(self):  # type: ignore[override]
        if self.request.method == 'PUT':
            return TaskUpdateSerializer
        return TaskMinimalSerializer if self.request.user.role != User.Role.ADMIN else TaskPublicSerializer

    def retrieve(self, request, *args, **kwargs):  # type: ignore[override]
        instance = self.get_object()

        serializer_cls = TaskMinimalSerializer if request.user.role != User.Role.ADMIN else TaskPublicSerializer
        serializer = serializer_cls(instance, context={'request': request})
        return Response({'task': serializer.data}, status=status.HTTP_200_OK)

    def update(self, request, *args, **kwargs):  # type: ignore[override]
        """PUT accepts partial bodies (matching the Express contract); PATCH behaves normally."""
        partial = kwargs.pop('partial', False)
        if request.method == 'PUT':
            partial = True

        instance = self.get_object()
        prev_owner_id = instance.user_id

        serializer = TaskUpdateSerializer(
            instance,
            data=request.data,
            partial=partial,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)

        serializer.save()
        refreshed = serializer.instance
        refreshed.refresh_from_db(fields=None)

        tasks_cache_delete_for_user_ids([prev_owner_id, getattr(refreshed.user, 'id', None)])

        serializer_cls = (
            TaskMinimalSerializer if request.user.role != User.Role.ADMIN else TaskPublicSerializer
        )
        rendered = serializer_cls(refreshed, context={'request': request})
        return Response({'task': rendered.data}, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):  # type: ignore[override]
        instance = self.get_object()
        owner_id = instance.user_id

        tasks_cache_delete_for_user_ids([owner_id])

        instance.delete()

        return Response({'message': 'Task deleted successfully'}, status=status.HTTP_200_OK)
