from core.database import get_db
from core.exceptions import FeedbackError
from core.security import audit, require_role
from fastapi import APIRouter, Depends, Response
from models.database import (
    Course,
    CourseEntryType,
    Member,
    MemberRequests,
    MemberRole,
    User,
)
from schemas.api import (
    CourseInfo,
    CourseJoin,
    CourseJoinOut,
    CourseOut,
    CourseProperties,
    Feedback,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

router = APIRouter(prefix="/course")


@router.get("/list/available", response_model=list[CourseOut], status_code=200)
def list_courses_available(
    user: User = Depends(require_role("*")), db: Session = Depends(get_db)
):
    # Get the IDs of the courses that the user has joined
    joined_ids = select(Member.course_id).where(Member.user_id == user.id)

    # Return the courses based on the IDs the user is not a part of
    return (
        db.query(Course)
        .filter(
            Course.is_active.is_(True),
            Course.id.not_in(joined_ids),
        )
        .all()
    )


@router.get("/list", response_model=list[CourseOut], status_code=200)
def list_courses_joined(
    user: User = Depends(require_role("*")), db: Session = Depends(get_db)
):
    # Get the courses that the user has joined
    db_user = db.get(User, user.id)
    return db_user.courses_joined


@router.get("/info/{course_id}", response_model=CourseInfo, status_code=200)
def get_course_info(
    course_id: int,
    user: User = Depends(require_role("*")),
    db: Session = Depends(get_db),
):
    is_member = (
        db.query(Course, Member)
        .join(Member, Course.id == Member.course_id)
        .filter(Member.course_id == course_id, Member.user_id == user.id)
    ).first()

    if is_member is None:
        raise FeedbackError(
            "You cannot view course details if you are not enrolled into it"
        )

    result = (
        db.query(
            Course,
            User.full_name.label("full_name"),
            User.username.label("username"),
        )
        .join(User, Course.owner_id == User.id)
        .filter(Course.id == course_id)
        .first()
    )

    course, full_name, username = result

    return CourseInfo(
        **CourseOut.model_validate(course).model_dump(),
        full_name=full_name,
        username=username,
    )


@router.post("/join", response_model=Feedback, status_code=200)
def join_course(
    payload: CourseJoin,
    response: Response,
    user: User = Depends(require_role("*")),
    db: Session = Depends(get_db),
):
    # Get the course ID and verify that the course exists
    db_course = db.get(Course, payload.course_id)

    if db_course is None:
        raise FeedbackError("Course not found", status_code=404)

    # Check that the course allows users to join
    if db_course.restriction_status == CourseEntryType.CLOSED.value:
        raise FeedbackError("You cannot join a closed course")

    # If the course needs a join request save one with the user and course data
    if db_course.restriction_status == CourseEntryType.REQUEST.value:
        request_entry = MemberRequests(
            user_id=user.id, course_id=db_course.id, message=payload.message
        )

        try:
            db.add(request_entry)
            db.commit()
            db.refresh(request_entry)
        except IntegrityError:
            db.rollback()
            raise FeedbackError("You have already requested to join this course")

        audit(
            db,
            actor_id=user.id,
            action="course join request",
            entity_type="course",
            entity_id=db_course.id,
            details={f"course_title": db_course.name},
        )

        response.status_code = 201
        return Feedback(
            status="ok", message="Submitted course join request successfully"
        )

    # If the execution reaches here, it means that this is an open course
    # so get the user's joined courses and make sure the user hasn't joined
    db_user = db.get(User, user.id)

    if db_course in db_user.courses_joined:
        raise FeedbackError("You are already a member of this course")

    # Write a member entry for the user in the course
    member_entry = Member(user_id=user.id, course_id=db_course.id)

    try:
        db.add(member_entry)
        db.commit()
        db.refresh(member_entry)
    except IntegrityError:
        db.rollback()
        raise FeedbackError("There was an error joining this course")

    audit(
        db,
        actor_id=user.id,
        action="couse join",
        entity_type="course",
        entity_id=db_course.id,
    )

    return Feedback(status="ok", message="You have joined this course successfully")


@router.post("/create", response_model=CourseOut, status_code=201)
def create_course(
    payload: CourseProperties,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    if db.query(Course).filter(Course.name == payload.name).first():
        raise FeedbackError("Course with that name already exists")

    new_course = Course(
        name=payload.name,
        description=payload.description,
        llm_enabled=bool(payload.llm_enabled),
        restriction_status=payload.restriction_status,
        owner_id=user.id,
    )

    try:
        db.add(new_course)
        db.flush()

        db.add(
            Member(
                user_id=user.id, course_id=new_course.id, user_role=MemberRole.TEACHER
            )
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise FeedbackError("Failed to create a course")

    audit(
        db,
        actor_id=user.id,
        action="course create",
        entity_type="course",
        entity_id=new_course.id,
        details={
            "course_name": new_course.name,
            "course_description": new_course.description,
            "llm_enabled": new_course.llm_enabled,
            "restriction_status": new_course.restriction_status,
        },
    )

    return new_course


@router.get(
    "/requests/{course_id}", response_model=list[CourseJoinOut], status_code=200
)
def list_course_join_requests(
    course_id: int,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    is_personel = (
        db.query(Member)
        .filter(
            Member.user_id == user.id,
            Member.course_id == course_id,
            Member.user_role.in_([MemberRole.TEACHER, MemberRole.SUBSTITUTE]),
        )
        .first()
    )

    if is_personel is None:
        raise FeedbackError("Insufficient permissions")

    requests = (
        db.query(MemberRequests.message, User.id, User.full_name, User.username)
        .join(User, MemberRequests.user_id == User.id)
        .filter(MemberRequests.course_id == course_id)
        .all()
    )

    return requests


@router.post(
    "/requests/{course_id}/{user_id}/reject",
    response_model=Feedback,
    status_code=200,
)
def reject_course_join_requests(
    course_id: int,
    user_id: int,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    is_personel = (
        db.query(Member)
        .filter(
            Member.user_id == user.id,
            Member.course_id == course_id,
            Member.user_role.in_([MemberRole.TEACHER, MemberRole.SUBSTITUTE]),
        )
        .first()
    )

    if is_personel is None:
        raise FeedbackError("Insufficient permissions")

    join_request = (
        db.query(MemberRequests)
        .filter(
            MemberRequests.course_id == course_id,
            MemberRequests.user_id == user_id,
        )
        .first()
    )

    if join_request is None:
        raise FeedbackError("No such request")

    audit(
        db,
        actor_id=is_personel.user_id,
        action="course join reject",
        entity_type="member_request",
        entity_id=join_request.id,
        details={"user_id": join_request.user_id, "message": join_request.message},
    )

    db.delete(join_request)
    db.commit()

    return Feedback(status="ok", message="Course join request rejected successfully")


@router.post(
    "/requests/{course_id}/{user_id}/approve",
    response_model=Feedback,
    status_code=200,
)
def approve_course_join_requests(
    course_id: int,
    user_id: int,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    is_personel = (
        db.query(Member)
        .filter(
            Member.user_id == user.id,
            Member.course_id == course_id,
            Member.user_role.in_([MemberRole.TEACHER, MemberRole.SUBSTITUTE]),
        )
        .first()
    )

    if is_personel is None:
        raise FeedbackError("Insufficient permissions")

    join_request = (
        db.query(MemberRequests)
        .filter(
            MemberRequests.course_id == course_id,
            MemberRequests.user_id == user_id,
        )
        .first()
    )

    if join_request is None:
        raise FeedbackError("No such request")

    member_entry = Member(user_id=user_id, course_id=course_id)

    audit(
        db,
        actor_id=is_personel.user_id,
        action="course join approve",
        entity_type="member_request",
        entity_id=join_request.id,
        details={"user_id": join_request.user_id, "message": join_request.message},
    )

    try:
        db.add(member_entry)
        db.delete(join_request)
        db.commit()
        db.refresh(member_entry)
    except IntegrityError:
        db.rollback()
        raise FeedbackError("There was an error joining this course")

    return Feedback(status="ok", message="Course join request approved successfully")
