# https://fastapi.tiangolo.com/tutorial/request-files/
from typing import Annotated

from core.config import settings
from core.exceptions import FeedbackError
from fastapi import APIRouter, Depends, File, UploadFile
from schemas.api import Feedback

router = APIRouter(prefix="/files")


@router.post("/upload", response_model=Feedback, status_code=200)
async def create_file(file: UploadFile):
    contents = await file.read()
    size = len(contents)  # In bytes

    if size > settings.max_file_upload_bytes:
        raise FeedbackError(
            f"The file uploaded is exceeds the allowed upload file size of {settings.max_file_upload} MB"
        )

    return {
        "status": "ok",
        "message": f"file_name: {file.filename} and file_size: {size} bytes",
    }
