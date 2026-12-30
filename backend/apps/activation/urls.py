from django.urls import path

from . import views

urlpatterns = [
    path("residents/<int:pk>/activation-code/", views.IssueActivationCode.as_view()),
        path("auth/activate/", views.SubmitActivation.as_view()),
]