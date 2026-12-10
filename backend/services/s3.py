import hashlib
from functools import lru_cache
from typing import BinaryIO

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from core.config import settings

s3_config = Config(
    s3={"addressing_style": "path"},
    response_checksum_validation="when_required",
    request_checksum_calculation="when_required",
)


@lru_cache(maxsize=1)
def get_s3_client():
    # Lazily create the S3 client so importing this module
    # doesn't require valid S3 config
    return boto3.client(
        "s3",
        region_name=settings.rustfs_region,
        endpoint_url=settings.rustfs_endpoint,
        aws_access_key_id=settings.rustfs_access_key,
        aws_secret_access_key=settings.rustfs_secret_key,
        config=s3_config,
    )


def compute_md5(file_obj: BinaryIO) -> str:
    # Compute the MD5 checksum of a file-like object without loading it all into memory
    md5 = hashlib.md5()
    for chunk in iter(lambda: file_obj.read(8192), b""):
        md5.update(chunk)
    file_obj.seek(0)
    return md5.hexdigest()


def ensure_bucket_exists():
    try:
        get_s3_client().head_bucket(Bucket=settings.rustfs_bucket_name)
    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code in ("404", "NoSuchBucket", "NotFound"):
            get_s3_client().create_bucket(Bucket=settings.rustfs_bucket_name)
        else:
            raise


def create_key(course_id: int, md5_hash: str, extension: str):
    return f"/{course_id}/{md5_hash}.{extension}"
