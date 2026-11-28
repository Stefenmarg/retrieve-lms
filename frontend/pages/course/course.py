from modules.api import get_token_payload
from modules.endpoints.courses import get_course_info
from modules.security import needs_authentication
from modules.uilib import announce, get_course_url
from nicegui import ui


@needs_authentication("/dashboard")
def course_page(course_slot, main_slot, course_id: int):
    response = get_course_info(course_id)

    if not response.is_success:
        announce(response)
        return

    course_info = response.json()

    course_slot.clear()
    with course_slot:
        for label, target, permission in get_course_url(course_id):
            if "*" in permission or get_token_payload()["role"] in permission:
                ui.link(label, target).classes("no-underline")
        course_slot.set_visibility(True)

    with main_slot:
        main_slot.clear()

        with ui.card().classes("w-full items-center p-6 my-8"):
            ui.label(f"{course_info['name']} by {course_info['full_name']}")
            ui.separator()
            ui.label(f"{course_info['description']}")
