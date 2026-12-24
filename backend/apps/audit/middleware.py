from django.db import transaction

from .models import AuditLog

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method not in WRITE_METHODS or not request.path.startswith("/api/"):
            return self.get_response(request)

        # Remember the user now, because logout removes it.
        before = request.user if request.user.is_authenticated else None

        # The change and its log entry are saved together, or not at all.
        with transaction.atomic():
            response = self.get_response(request)
            user = request.user if request.user.is_authenticated else before
            if user and 200 <= response.status_code < 300:
                data = getattr(response, "data", None)
                data = data if isinstance(data, dict) else {}
                AuditLog.objects.create(
                    user=user, action=request.method, path=request.path[:200],
                    object_id=data.get("id"), status=data.get("status", ""))
        return response