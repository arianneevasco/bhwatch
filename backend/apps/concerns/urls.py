from django.urls import path

from .models import Concern, HomeVisitRequest
from .serializers import ConcernSerializer, VisitRequestSerializer
from .views import MyRequestList, RequestList, RequestMove

urlpatterns = []
for name, model, serializer in [
    ("concerns", Concern, ConcernSerializer),
    ("visit-requests", HomeVisitRequest, VisitRequestSerializer),
]:
    urlpatterns += [
        path(f"me/{name}/", MyRequestList.as_view(
            model=model, serializer_class=serializer)),
        path(f"{name}/", RequestList.as_view(
            model=model, serializer_class=serializer)),
        path(f"{name}/<int:pk>/move/", RequestMove.as_view(model=model)),
    ]
