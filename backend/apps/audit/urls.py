from django.urls import path

from . import views

urlpatterns = [path("audit-logs/", views.AuditLogList.as_view())]