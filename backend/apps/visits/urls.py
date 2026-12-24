from django.urls import path

from . import views

urlpatterns = [
    path("visits/", views.VisitList.as_view()),
    path("visits/<int:pk>/", views.VisitDetail.as_view()),
    path("follow-ups/", views.FollowUpList.as_view()),
    path("follow-ups/<int:pk>/move/", views.FollowUpMove.as_view()),
]