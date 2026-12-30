from django.urls import path

from . import my_records, review, views

urlpatterns = [
    path("auth/activate/", views.SubmitActivation.as_view()),
    path("me/records/", my_records.MyRecords.as_view()),
    path("residents/<int:pk>/activation-code/", views.IssueActivationCode.as_view()),
    path("activations/", review.PendingList.as_view()),
    path("activations/<int:pk>/file/<str:kind>/", review.DocumentView.as_view()),
    path("activations/<int:pk>/approve/", review.Review.as_view(decision="approved")),
    path("activations/<int:pk>/reject/", review.Review.as_view(decision="rejected")),
]