"""
URL configuration for AI Smart Apply backend.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # API endpoints
    path('api/v1/', include('apps.api.urls')),
    
    # App-specific URLs
    path('api/v1/users/', include('apps.users.urls')),
    path('api/v1/jobs/', include('apps.jobs.urls')),
    path('api/v1/resumes/', include('apps.resumes.urls')),
    path('api/v1/automation/', include('apps.automation.urls')),
    path('api/v1/learning/', include('apps.learning.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
