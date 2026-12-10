import asyncio
import io
from hashlib import md5
from typing import Annotated

import magic
from core.config import settings
from core.database import get_db
from core.exceptions import FeedbackError
from core.security import audit, require_role
from fastapi import APIRouter, Depends, File, UploadFile
from models.database import File, IngestionStatus, Member, MemberRole, User
from schemas.api import Feedback
from services.rag import INGESTABLE_CONTENT_TYPES
from services.s3 import create_key
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

router = APIRouter(prefix="/course/files")


@router.post("/{course_id}/upload", response_model=Feedback, status_code=200)
async def create_file(
    course_id: int,
    file: UploadFile,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    is_personel = (
        db.query(Member)
        .filter(
            Member.user_id == user.id,
            Member.course_id == course_id,
            Member.user_role.in_(
                [
                    MemberRole.TEACHER,
                ]
            ),
        )
        .first()
    )

    if is_personel is None:
        raise FeedbackError("Insufficient permissions")

    contents = await file.read()
    size = len(contents)  # In bytes

    if size == 0:
        raise FeedbackError("The file uploaded is empty")

    if size > settings.max_file_upload_bytes:
        raise FeedbackError(
            f"The file uploaded exceeds the allowed upload file size of {settings.max_file_upload} MB"
        )

    md5_hash = md5(contents).hexdigest()

    # Validate the detected content type instead of trusting
    # the client filename uploaded for the ingestion.
    file_type = magic.from_buffer(contents[:8192], mime=True)

    # Get the correct extension from the ingestable files list
    # and apply it to the file.
    extension = INGESTABLE_CONTENT_TYPES.get(file_type, "")

    # Create the S3 key from the course and file details
    s3_key = create_key(course_id=course_id, md5_hash=md5_hash, extension=extension)

    ingestable = file_type in INGESTABLE_CONTENT_TYPES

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
        ),
    )

    try:
        db.add(new_file)
        db.commit()
        db.refresh(new_file)
    except IntegrityError:
        db.rollback()
        raise FeedbackError("This file is already uploaded in this course")

    return {
        "status": "ok",
        "message": f"file_name: {file.filename}, file_type: {file_type} and file_size: {size} bytes",
    }
