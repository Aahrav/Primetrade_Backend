"""Redis-backed task listing cache mirroring Node behaviour (TTL 60s per user/admin)."""

from django.core.cache import cache

from apps.accounts.models import User


def ttl() -> int:
    return 60


def cache_key_for(user) -> str:
    if getattr(user, "role", "") == User.Role.ADMIN:
        return "tasks:admin:all"
    uid = getattr(user, "pk", None)
    return f"tasks:user:{uid}"


def tasks_cache_delete_for_user_ids(user_ids: list[int]):
    keys = {"tasks:admin:all"}
    for uid in user_ids:
        if uid:
            keys.add(f"tasks:user:{uid}")
    cache.delete_many(list(keys))


def tasks_cache_clear_all():
    # django-redis can delete_many known keys — best-effort
    tasks_cache_delete_for_user_ids([0])
