from django.urls import path

from . import views

urlpatterns = [
    path("", views.ResidentList.as_view()),
    path("<int:pk>/", views.ResidentDetail.as_view()),
]