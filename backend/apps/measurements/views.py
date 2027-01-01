from apps.alerts.engine import evaluate
from apps.alerts.serializers import BhwMeasurementSerializer
from apps.residents.views import ResidentRecordList


class MeasurementList(ResidentRecordList):
    serializer_class = BhwMeasurementSerializer

    def perform_create(self, serializer):
        super().perform_create(serializer)
        evaluate(serializer.instance)