import hashlib
import tempfile
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import BinaryIO, Iterator, Optional

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from core.config import settings


# Get the directory of the temp dir (ram one defined
# in the docker compose and in the config) and create
# the files need be
def _workdir() -> Path:
    d = Path(settings.ingest_workdir)
    d.mkdir(parents=True, exist_ok=True)
    return d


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
        region_name=settings.bucket_region,
        endpoint_url=settings.bucket_endpoint,
        aws_access_key_id=settings.bucket_access_key,
        aws_secret_access_key=settings.bucket_secret_key,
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
        get_s3_client().head_bucket(Bucket=settings.bucket_name)
    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code in ("404", "NoSuchBucket", "NotFound"):
            get_s3_client().create_bucket(Bucket=settings.bucket_name)
        else:
            raise


# Create the S# keyt used in the database and the queue system
def create_key(course_id: int, md5_hash: str, extension: str):
    return f"/{course_id}/{md5_hash}{extension}"


def file_exists(key: str, bucket: str = settings.bucket_name) -> bool:
    # Check whether the s3_key corresponds to an already uploaded file
    try:
        get_s3_client().head_object(Bucket=bucket, Key=key)
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] in ("404", "NoSuchKey"):
            return False
        raise


def upload_file(
    key: str,
    file_obj: BinaryIO,
    bucket: str = settings.bucket_name,
    content_type: str | None = None,
    metadata: dict | None = None,
):
    # Upload a file like object to the bucket and append the content_type
    # and metadata if they are provided
    extra_args = {}
    if content_type:
        extra_args["ContentType"] = content_type + "; charset=utf-8"
    if metadata:
        extra_args["Metadata"] = metadata

    get_s3_client().upload_fileobj(file_obj, bucket, key, ExtraArgs=extra_args or None)


def download_file(key: str, destination: Path, bucket: str = settings.bucket_name):
    # Donwload the file in a provided directory
    destination.parent.mkdir(parents=True, exist_ok=True)
    get_s3_client().download_file(bucket, key, str(destination))


# Download a file in a temporary directory using a context
# manager to make use of the automatic cleanup of the files
# even if an error happens. Removes the files on exit
@contextmanager
def downloaded_tempfile(key: str, bucket: str = settings.bucket_name):
    with tempfile.NamedTemporaryFile(
        delete=False,
        suffix=Path(key).suffix,
        dir=_workdir(),  # Where the file will be saved
    ) as tmp:
        tmp_path = Path(tmp.name)  # The file's path
    try:
        download_file(key, tmp_path, bucket)
        yield tmp_path
    finally:
        tmp_path.unlink(missing_ok=True)


# Just deletes the provided file from the bucket
def delete_file(key: str, bucket: str = settings.bucket_name):
    get_s3_client().delete_object(Bucket=bucket, Key=key)


# Donwload an S3 object in a 512 KB stream and get it's metadata
def stream_file(key: str, bucket: str = settings.bucket_name):
    obj = get_s3_client().get_object(Bucket=bucket, Key=key)

    def chunk_iterator() -> Iterator[bytes]:
        stream = obj["Body"]
        while chunk := stream.read(512 * 1024):  # 512 kB chunks
            yield chunk

    return chunk_iterator(), {
        "content_type": obj.get("ContentType"),
        "content_length": obj.get("ContentLength"),
    }
