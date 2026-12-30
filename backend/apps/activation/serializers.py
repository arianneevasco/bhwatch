from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoError
from rest_framework import serializers

MAX_BYTES = 5 * 1024 * 1024
# The first bytes of a file show what it really is, whatever its name says.
SIGNATURES = {
    b"\xff\xd8\xff": ("jpg", "image/jpeg"),
    b"\x89PNG\r\n\x1a\n": ("png", "image/png"),
}


def image_type(upload):
    start = upload.read(8)
    upload.seek(0)
    for signature, info in SIGNATURES.items():
        if start.startswith(signature):
            return info
    return None


def check_image(upload):
    if upload.size > MAX_BYTES:
        raise serializers.ValidationError("The image must be 5 MB or smaller.")
    if image_type(upload) is None:
        raise serializers.ValidationError("Upload a JPG or PNG image.")


class ActivationSubmitSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=20)
    email = serializers.EmailField()
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    id_file = serializers.FileField(validators=[check_image])
    certificate_file = serializers.FileField(validators=[check_image])
    consent = serializers.BooleanField()

    def validate_email(self, value):
        return value.strip().lower()

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoError as error:
            raise serializers.ValidationError(error.messages)
        return value

    def validate_consent(self, value):
        if not value:
            raise serializers.ValidationError("Consent is required.")
        return value