from django.urls import path

from . import views

urlpatterns = [
    path("priority-rules/", views.RuleList.as_view()),
    path("priority-rules/<int:pk>/", views.RuleSwitch.as_view()),
    path("priority/", views.Ranking.as_view()),
]