from apps.residents.views import ResidentRecordList

from .serializers import MeasurementSerializer


class MeasurementList(ResidentRecordList):
    serializer_class = MeasurementSerializer