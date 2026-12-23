from django.urls import path

from . import views

urlpatterns = [
    path("residents/<int:pk>/measurements/", views.MeasurementList.as_view()),
]