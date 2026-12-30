import os

import boto3
from botocore.config import Config


def _client():
    return boto3.client(
        "s3",
        endpoint_url=os.environ["SUPABASE_S3_ENDPOINT"],
        region_name=os.environ["SUPABASE_S3_REGION"],
        aws_access_key_id=os.environ["SUPABASE_S3_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["SUPABASE_S3_SECRET_ACCESS_KEY"],
        config=Config(
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


def _bucket():
    return os.environ["SUPABASE_S3_BUCKET"]


def save(key, data, content_type):
    _client().put_object(Bucket=_bucket(), Key=key, Body=data, ContentType=content_type)


def read(key):
    return _client().get_object(Bucket=_bucket(), Key=key)["Body"].read()


def delete(key):
    _client().delete_object(Bucket=_bucket(), Key=key)