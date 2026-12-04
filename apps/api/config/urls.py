from django.conf import settings
from django.urls import URLPattern, URLResolver, include, path

urlpatterns: list[URLPattern | URLResolver] = [
    path("api/v1/", include("core.urls")),
    path("api/v1/", include("accounts.urls")),
    path("api/v1/", include("projects.urls")),
    # allauth headless browser API: /_allauth/browser/v1/… (Caddy routes /_allauth/* here).
    # Our stricter views first (accounts/headless_views.py), then allauth's.
    path("_allauth/", include("accounts.headless_views")),
    path("_allauth/", include("allauth.headless.urls")),
    # provider redirect/callback pages only (HEADLESS_ONLY), kept under /_allauth/ so Caddy
    # already routes them, e.g. Google: /_allauth/accounts/google/login/callback/
    path("_allauth/accounts/", include("allauth.urls")),
]

if settings.ENABLE_ADMIN:  # dev only (research R12)
    from django.contrib import admin

    urlpatterns.append(path("admin/", admin.site.urls))

if settings.SERVE_API_SCHEMA:  # dev and CI only; production never serves the schema
    from drf_spectacular.views import SpectacularAPIView

    urlpatterns.append(path("api/schema/", SpectacularAPIView.as_view(), name="schema"))
