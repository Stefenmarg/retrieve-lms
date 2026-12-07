from modules.endpoints.courses import get_course_info, get_course_requests
from modules.security import needs_authentication
from modules.uilib import announce, course_nav
from nicegui import ui


@needs_authentication("/dashboard")
def course_requests_page(main_slot, nav_slot, course_id: int):
    response = get_course_info(course_id)
    join_requests = get_course_requests(course_id)

    if not response.is_success:
        nav_slot.clear()
        announce(response)
        return

    course_requests = join_requests.json()

    course_nav(course_id, nav_slot)

    main_slot.clear()
    with main_slot:
        with ui.card().classes("w-full items-center p-6 my-8"):
            ui.label(f"{course_requests}")
