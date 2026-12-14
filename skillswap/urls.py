"""
URL configuration for skillswap project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from skillswap.health import health_check, health_check_detailed

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('skills/', include('skills.urls')),
    path('exchanges/', include('exchanges.urls')),
    path('messaging/', include('messaging.urls')),
    path('complaints/', include('complaints.urls')),
    path('companies/', include('companies.urls')),
    path('challenges/', include('challenges.urls')),
    path('notifications/', include('notifications.urls')),
    path('help/', include('helpcentre.urls')),
    path('settings/', include('settings_app.urls')),
    path('portfolio/', include('portfolios.urls')),
    path('vibe/', include('vibecoding.urls')),
    path('matching/', include('matching.urls')),
    path('gamification/', include('gamification.urls')),
    path('calendar/', include('calendar_app.urls')),
    path('core-improvements/', include('core_improvements.urls')),
    # Health check endpoints
    path('health/', health_check, name='health_check'),
    path('health/detailed/', health_check_detailed, name='health_check_detailed'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
