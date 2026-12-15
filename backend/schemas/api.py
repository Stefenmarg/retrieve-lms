import enum
from typing import Annotated, Literal

from models.database import CourseEntryType, UserRole
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)


# Generic model for feedback to the frontend
class FeedbackStatus(str, enum.Enum):
    ERROR = "error"
    OK = "ok"


class Feedback(BaseModel):
    status: FeedbackStatus = FeedbackStatus.ERROR
    message: str


# Sent after login
class TokenOut(BaseModel):
    token: str
    token_type: str = "bearer"


# Received by the register form
class UserCreate(BaseModel):
    full_name: str = Field(min_length=8, max_length=255)
    username: str = Field(min_length=8, max_length=255)
    password: str = Field(min_length=8, max_length=255)
    role: UserRole = UserRole.STUDENT


# Received by the login form
class UserLogin(BaseModel):
    # email: EmailStr
    username: str = Field(min_length=8, max_length=255)
    password: str = Field(min_length=8)


class CourseProperties(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=255)]
    description: Annotated[str, StringConstraints(min_length=3, max_length=255)]
    llm_enabled: bool = False
    restriction_status: CourseEntryType = CourseEntryType.OPEN


class CourseOut(CourseProperties):
    model_config = ConfigDict(from_attributes=True)
    id: int


class CourseInfo(CourseOut):
    model_config = ConfigDict(from_attributes=True)
    full_name: str
    username: str


class CourseJoin(BaseModel):
    course_id: int
    message: str


class CourseJoinOut(BaseModel):
    id: int
    full_name: str
    username: str
    message: str


class FileOut(BaseModel):
    # This allows the response to automatically
    # get converted to the output model, super
    # usefull if you just want to return a query
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    ingestion_status: str


class Flashcard(BaseModel):
    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)


class Flashcards(BaseModel):
    title: str
    cards: list[Flashcard]


class GenerationRequest(BaseModel):
    title: str
    prompt: str
    file_ids: list[int]
