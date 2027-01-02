from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/households/", include("apps.households.urls")),
    path("api/residents/", include("apps.residents.urls")),
    path("api/", include("apps.measurements.urls")),
    path("api/", include("apps.visits.urls")),
    path("api/", include("apps.audit.urls")),
    path("api/", include("apps.activation.urls")),
    path("api/", include("apps.concerns.urls")),
    path("api/", include("apps.alerts.urls")),
    path("api/", include("apps.priority.urls")),
]