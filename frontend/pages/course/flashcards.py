from modules.api import get_token_payload
from modules.endpoints.courses import get_course_info
from modules.security import needs_authentication
from modules.uilib import announce, course_nav
from nicegui import ui


@needs_authentication("/dashboard")
async def course_flashcards_page(main_slot, nav_slot, course_id: int):
    response = await get_course_info(course_id)

    if not response.is_success:
        nav_slot.clear()
        announce(response)
        return

    course_info = response.json()

    ui.page_title(f"{course_info['name']} · Flashcards | Retrieve LMS")

    course_nav(course_id, nav_slot)

    main_slot.clear()
    with main_slot:  # noqa: SIM117 Multiple withs complaints, again; No, I won't flatten
        with ui.card().classes("w-full items-center p-6 my-8"):
            ui.label(f"{course_info['name']} by {course_info['full_name']}")
            ui.separator()
            ui.label(f"{course_info['description']}")
