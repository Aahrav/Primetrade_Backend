from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include('apps.api.urls')),
    path('api-docs/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api-docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('', TemplateView.as_view(template_name='index.html')),
    path('register', TemplateView.as_view(template_name='register.html')),
    path('login', TemplateView.as_view(template_name='login.html')),
    path('dashboard', TemplateView.as_view(template_name='dashboard.html')),
]
