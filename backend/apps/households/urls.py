from django.urls import path

from . import views

urlpatterns = [
    path("", views.HouseholdList.as_view()),
    path("<int:pk>/", views.HouseholdDetail.as_view()),
]