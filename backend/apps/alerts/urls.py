from django.urls import path

from . import views

urlpatterns = [
    path("alert-rules/", views.RuleList.as_view()),
    path("alert-rules/<int:pk>/", views.RuleSwitch.as_view()),
    path("alerts/", views.AlertList.as_view()),
    path("alerts/<int:pk>/review/", views.ReviewAlert.as_view()),
]