"""
URL configuration for core project.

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
from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from core.views import (
    DashboardView,
    HealthView,
    HomeView,
    PrivacyView,
    RobotsTxtView,
    TermsView,
)

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('dashboard/', DashboardView.as_view(), name='dashboard'),
    path('terms/', TermsView.as_view(), name='terms'),
    path('privacy/', PrivacyView.as_view(), name='privacy'),
    path('robots.txt', RobotsTxtView.as_view(), name='robots_txt'),
    path('health/', HealthView.as_view(), name='health'),
    path('', include('users.urls')),
    path('', include('profiles.urls')),
    path('', include('reviews.urls')),
    path('accounts/', include('accounts.urls')),
    path('categories/', include('categories.urls')),
    path('transactions/', include('transactions.urls')),
    path('transfers/', include('transfers.urls')),
    # set_language (POST), used by the public navbar language switcher.
    path('i18n/', include('django.conf.urls.i18n')),
    # admin/ in development; a path of its own in production (RNF21).
    path(settings.ADMIN_URL, admin.site.urls),
]
