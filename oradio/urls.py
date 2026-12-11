"""
Author: Francois Oratile Kgatlhanye
Date: 2026-06-04
Description: Main URLS for Oradio website.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('base.api.urls')),
    path('', include('base.urls')),
]

# Serve uploads in development only; use real storage / a web server in production.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
