import enum
from datetime import datetime

from core.config import settings
from core.database import Base
from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship


def enum_col(enum_cls: type[enum.Enum], *, name: str, default: enum.Enum, **kw):
    return mapped_column(
        SAEnum(
            enum_cls,
            name=name,
            native_enum=False,
            create_constraint=True,  # This will create a CHECK constraint in the database
            validate_strings=True,  # This will reject bad values in Python
            length=max(
                len(e.value) for e in enum_cls
            ),  # This will figure the length automatically
            values_callable=lambda cls: [e.value for e in cls],
        ),
        nullable=False,
        default=default,
        **kw,
    )


class CreatedAtMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class TimestampMixin(CreatedAtMixin):
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class AuditLog(Base, CreatedAtMixin):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)

    # Actually, just keeping the user_id without the FK could
    # benefit if the user decided to delete the account. The
    # inclusion of null (for both username and user_id) is here
    # for events like queue failure, system maintenance and
    # generative errors.
    actor_id: Mapped[int | None] = mapped_column(Integer, index=True)

    action: Mapped[str] = mapped_column(String(120))

    entity_type: Mapped[str] = mapped_column(String(120))
    entity_id: Mapped[str | None] = mapped_column(String(120))

    # Just metadata like file statistics in case of a file upload,
    # ai / submission responces and failure message bodies.
    details: Mapped[dict] = mapped_column(JSON, default=dict)

    __table_args__ = (Index("ix_audit_logs_entity", "entity_type", "entity_id"),)


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255))
    # Email was removed in favour of username only login and registration
    # since in the questionnaire we mention only needing username and password
    # email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    needs_password_change: Mapped[bool] = mapped_column(Boolean, default=False)

    role: Mapped[UserRole] = enum_col(
        UserRole, name="user_role", default=UserRole.STUDENT
    )

    courses_owned = relationship(
        "Course",
        back_populates="owner",
        cascade="save-update, merge",
        passive_deletes="all",
    )
    courses_joined = relationship(
        "Course", secondary="members", back_populates="members", viewonly=True
    )

    __table_args__ = (Index("ix_users_active_role", "is_active", "role"),)


class CourseEntryType(str, enum.Enum):
    CLOSED = "closed"
    REQUEST = "request"
    OPEN = "open"


class Course(Base, TimestampMixin):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    description: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(255))

    llm_enabled: Mapped[bool] = mapped_column(Boolean, default=False)

    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    owner = relationship(
        "User",
        back_populates="courses_owned",
    )

    restriction_status: Mapped[CourseEntryType] = enum_col(
        CourseEntryType, name="course_entry_type", default=CourseEntryType.OPEN
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    members = relationship(
        "User", secondary="members", back_populates="courses_joined", viewonly=True
    )

    __table_args__ = (
        Index("ix_courses_active_id", "is_active", "id"),
        UniqueConstraint("owner_id", "name", name="uq_course_owner_name"),
    )


class MemberRole(str, enum.Enum):
    TEACHER = "teacher"
    STUDENT = "student"


class Member(Base, CreatedAtMixin):
    __tablename__ = "members"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))

    user_role: Mapped[MemberRole] = enum_col(
        MemberRole, name="member_role", default=MemberRole.STUDENT
    )

    __table_args__ = (
        UniqueConstraint("user_id", "course_id", name="uq_members_user_course"),
        UniqueConstraint(
            "user_id", "course_id", "user_role", name="uq_members_user_role"
        ),
        Index("ix_members_user_id_role_course_id", "user_id", "user_role", "course_id"),
    )


class MemberRequests(Base, CreatedAtMixin):
    __tablename__ = "member_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    message: Mapped[str] = mapped_column(String(255))

    __table_args__ = (
        UniqueConstraint("user_id", "course_id", name="uq_member_requests_user_course"),
        Index("ix_members_requests_user_id_course_id", "user_id", "course_id"),
    )


class IngestionStatus(str, enum.Enum):
    UNABLE_TO_INGEST = "unable_to_ingest"
    INGESTION_PENDING = "ingestion_pending"
    INGESTION_FAIL = "ingestion_fail"
    INGESTION_SUCCESS = "ingestion_success"


class File(Base, CreatedAtMixin):
    __tablename__ = "files"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), index=True
    )

    filename: Mapped[str] = mapped_column(String, nullable=False)
    md5_hash: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    s3_key: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    content_type: Mapped[str] = mapped_column(String(255), nullable=False)

    ingestion_status: Mapped[IngestionStatus] = enum_col(
        IngestionStatus,
        name="file_ingestion_status",
        default=IngestionStatus.INGESTION_PENDING,
    )

    __table_args__ = (
        UniqueConstraint("course_id", "md5_hash", name="uq_files_course_md5"),
    )


class KnowledgeChunk(Base, TimestampMixin):
    __tablename__ = "knowledge_chunks"
    id: Mapped[int] = mapped_column(primary_key=True)

    file_id: Mapped[int] = mapped_column(
        ForeignKey("files.id", ondelete="CASCADE"), index=True
    )

    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), index=True
    )

    chunk_index: Mapped[int] = mapped_column(Integer, index=True)
    content: Mapped[str] = mapped_column(Text)
    embedding_vector: Mapped[list[float] | None] = mapped_column(
        Vector(settings.rag_embedding_dimensions), nullable=True
    )

    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    content_hash: Mapped[str] = mapped_column(String(128), index=True)

    UniqueConstraint("file_id", "chunk_index")


class GeneratedStatus(str, enum.Enum):
    LLM_ERROR = "error"
    LLM_PENDING = "pending"
    LLM_DRAFT = "draft"
    LLM_COMPLETED = "completed"
    HUMAN_WRITTEN = "human_written"


class Flashcard(Base, TimestampMixin):
    __tablename__ = "flashcards"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    course_id: Mapped[int | None] = mapped_column(Integer, index=True)

    title: Mapped[str] = mapped_column(String(128), index=True)
    cards: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)

    status: Mapped[GeneratedStatus] = enum_col(
        GeneratedStatus,
        name="flashcard_status",
        default=GeneratedStatus.HUMAN_WRITTEN,
    )

    prompt: Mapped[str | None] = mapped_column(String(512), index=True)
    file_ids: Mapped[list[int] | None] = mapped_column(JSON)
