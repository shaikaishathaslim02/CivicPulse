from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import FileResponse, Http404, JsonResponse
from django.urls import include, path, re_path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path("api/status/", lambda request: JsonResponse({"name": "CivicPulse API", "version": "2.0", "status": "ok"}), name="api-status"),
    path("admin/", admin.site.urls),
    path("api/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/", include("apps.complaints.urls")),
    path("api/", include("apps.analytics.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

def frontend(request, path=""):
    index_file = settings.BASE_DIR.parent / "frontend" / "dist" / "index.html"
    return FileResponse(index_file.open("rb"), content_type="text/html")

def frontend_asset(request, path):
    asset_file = settings.BASE_DIR.parent / "frontend" / "dist" / "assets" / path
    if not asset_file.is_file():
        raise Http404
    content_type = "text/javascript" if asset_file.suffix == ".js" else "text/css" if asset_file.suffix == ".css" else "application/octet-stream"
    return FileResponse(asset_file.open("rb"), content_type=content_type)

urlpatterns += [re_path(r"^assets/(?P<path>.+)$", frontend_asset)]
urlpatterns += [re_path(r"^(?!api/|admin/|assets/|static/|media/).*", frontend)]
