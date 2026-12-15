from fastapi import APIRouter
from router.endpoints.auth import router as auth_router
from router.endpoints.course import router as course_router
from router.endpoints.files import router as files_router
from router.endpoints.flashcards import router as flashcards_router

router = APIRouter(prefix="/api/v1")

router.include_router(auth_router)
router.include_router(course_router)
router.include_router(files_router)
router.include_router(flashcards_router)
