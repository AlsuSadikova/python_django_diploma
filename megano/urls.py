"""
URL configuration for megano project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('frontend.urls')),  # Фронтенд от Skillbox (должен быть первым!)
    path('', include('shop.urls')),  # API endpoints
    path('', include('users.urls')),  # API endpoints
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Admin site customization
admin.site.site_header = "Megano - Административная панель"
admin.site.site_title = "Megano Admin"
admin.site.index_title = "Управление интернет-магазином"
