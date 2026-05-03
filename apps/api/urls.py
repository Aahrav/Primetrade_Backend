from django.urls import path

from apps.accounts.views import HealthView, LoginView, RegisterView, MeView
from apps.tasks.views import TaskCollectionView, TaskDetailView

urlpatterns = [
    path('health', HealthView.as_view()),
    path('auth/register', RegisterView.as_view()),
    path('auth/login', LoginView.as_view()),
    path('auth/me', MeView.as_view()),
    path('tasks', TaskCollectionView.as_view()),
    path('tasks/<int:id>', TaskDetailView.as_view()),
]
