from django.urls import path

from . import views

urlpatterns = [
    path("", views.ResidentList.as_view()),
    path("<int:pk>/", views.ResidentDetail.as_view()),
    path("<int:pk>/conditions/", views.ConditionList.as_view()),
    path("<int:pk>/lifestyle/", views.LifestyleList.as_view()),
]