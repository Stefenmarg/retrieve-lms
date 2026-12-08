import enum
from datetime import datetime
from typing import Text

from core.database import Base
from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship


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

    role: Mapped[str] = mapped_column(
        SAEnum(
            UserRole,
            name="user_role",
            native_enum=False,
            length=16,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=UserRole.STUDENT.value,
    )

    courses_owned = relationship(
        "Course",
        back_populates="owner",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    courses_joined = relationship(
        "Course",
        secondary="members",
        back_populates="members",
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
        passive_deletes=True,
    )

    restriction_status: Mapped[str] = mapped_column(
        SAEnum(
            CourseEntryType,
            name="course_entry_type",
            native_enum=False,
            length=16,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=CourseEntryType.OPEN.value,
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    members = relationship(
        "User",
        secondary="members",
        back_populates="courses_joined",
    )

    __table_args__ = (
        Index("ix_courses_active_id", "is_active", "id"),
        UniqueConstraint("owner_id", "name", name="uq_course_owner_name"),
    )


class MemberRole(str, enum.Enum):
    TEACHER = "teacher"
    SUBSTITUTE = "substitute"
    STUDENT = "student"


class Member(Base, CreatedAtMixin):
    __tablename__ = "members"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))

    user_role: Mapped[str] = mapped_column(
        SAEnum(
            MemberRole,
            name="member_role",
            native_enum=False,
            length=20,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=MemberRole.STUDENT.value,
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
