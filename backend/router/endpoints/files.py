import asyncio
import io
from typing import Annotated

import magic
from core.config import settings
from core.database import get_db
from core.exceptions import FeedbackError
from core.security import audit, require_role
from fastapi import APIRouter, Depends, File, UploadFile
from models.database import File, IngestionStatus, Member, MemberRole, User
from schemas.api import Feedback
from services.rag.rag import INGESTABLE_CONTENT_TYPES
from services.s3 import compute_md5, create_key, file_exists, upload_file
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from tasks.ingest import ingest_document

router = APIRouter(prefix="/course/files")


# Get the extension (if is valid) from a filename else None
def extension_from_filename(filename: str) -> str | None:
    if not filename:
        return None
    _, dot, ext = filename.rpartition(".")
    if not dot or not ext:
        return None
    if not ext.isalnum() or len(ext) > 10:
        return None
    return ext.lower()


@router.post("/{course_id}/upload", response_model=Feedback, status_code=200)
async def create_file(
    course_id: int,
    file: UploadFile,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    # Check if it is the course's owner uploading the document
    is_teacher = (
        db.query(Member.id)
        .filter(
            Member.user_id == user.id,
            Member.course_id == course_id,
            Member.user_role == MemberRole.TEACHER,
        )
        .first()
    )

    # if not, too bad
    if is_teacher is None:
        raise FeedbackError("Insufficient permissions")

    # Get the first 8KB of the files uploaded and get the
    # magic bytes (aka file signature) for the file detection
    file.file.seek(0)
    head = file.file.read(8192)
    file.file.seek(0)

    # Why upload an empty file? You can't even edit it!
    if not head:
        raise FeedbackError("The file uploaded is empty")

    # Get the true file type and the md5 hash
    file_type = magic.from_buffer(head, mime=True)
    md5_hash = compute_md5(file.file)

    # Get the file size
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0)

    # If it exceeds the allowed amount, reject upload
    if size > settings.max_file_upload_bytes:
        raise FeedbackError(
            f"The file uploaded exceeds the allowed upload file size "
            f"of {settings.max_file_upload} MB"
        )

    # Get the true extension based on MIME, the uploaded document's
    # original extension if it is valid else set .bin as a fallback
    ingestable = file_type in INGESTABLE_CONTENT_TYPES

    extension = (
        INGESTABLE_CONTENT_TYPES.get(file_type)
        or extension_from_filename(file.filename)
        or "bin"
    )

    # Generate the S3 for the storage location
    s3_key = create_key(course_id=course_id, md5_hash=md5_hash, extension=extension)

    # Check if the file exists in the bucket
    if file_exists(s3_key):
        raise FeedbackError("This file is already uploaded in this course")

    # Uplaod the file
    await run_in_threadpool(
        upload_file,
        key=s3_key,
        file_obj=file.file,
        content_type=file_type,
        metadata={"course_id": str(course_id), "user_id": str(user.id)},
    )

    # Save in the database the file entry
    new_file = File(
        owner_id=user.id,
        course_id=course_id,
        filename=file.filename,
        md5_hash=md5_hash,
        s3_key=s3_key,
        size=size,
        content_type=file_type,
        ingestion_status=(
            IngestionStatus.INGESTION_PENDING
            if ingestable
            else IngestionStatus.UNABLE_TO_INGEST
        ),  # Why ingest .exe, we dont even support it
    )

    # Save the file record
    try:
        db.add(new_file)
        db.commit()
        db.refresh(new_file)
    except IntegrityError:
        db.rollback()
        raise FeedbackError("This file is already uploaded in this course")

    if ingestable:
        ingest_document.apply_async(args=[new_file.id, course_id, is_teacher.id])

    message = "File uploaded successfully"
    if ingestable:
        message += f", it is in queue to be processed"

    audit(
        db,
        actor_id=is_teacher.id,
        action="couse file upload",
        entity_type="file",
        entity_id=new_file.id,
        details={
            "course_id": course_id,
            "user_id": is_teacher.id,
            "file_id": new_file.id,
            "file_md5": new_file.md5_hash,
            "file_s3_key": new_file.s3_key,
            "file_size": new_file.size,
            "file_content_type": new_file.content_type,
            "file_name": new_file.filename,
            "file_ingestion_status": new_file.ingestion_status,
        },
    )

    return {
        "status": "ok",
        "message": message,
    }
