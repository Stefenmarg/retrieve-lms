from modules.api import get_token_payload
from modules.config import settings
from modules.endpoints.courses import get_course_info, upload_course_file
from modules.security import needs_authentication
from modules.uilib import announce, course_nav
from nicegui import ui
from starlette.formparsers import MultiPartParser

MultiPartParser.spool_max_size = 1024 * 1024 * 50  # 50 MB


@needs_authentication("/dashboard")
async def course_files_page(main_slot, nav_slot, course_id: int):

    async def handle_upload(e):
        content = await e.file.read()
        file = {"file": (e.file.name, content, e.file.content_type)}

        resp = await upload_course_file(course_id=course_id, file=file)
        announce(resp)
        if resp.is_success:
            ui.navigate.reload()

    response = await get_course_info(course_id)

    if not response.is_success:
        nav_slot.clear()
        announce(response)
        return

    course_info = response.json()

    course_nav(course_id, nav_slot)

    main_slot.clear()
    with main_slot:
        with ui.card().classes("w-full items-center p-6 my-8"):
            ui.label("Upload a file")
            ui.separator()

            ui.upload(
                on_upload=handle_upload,
                on_rejected=lambda: ui.notify(
                    "File rejected (too large or wrong type)", type="negative"
                ),
                auto_upload=False,
                max_file_size=settings.max_file_upload_bytes,
            ).classes("w-full")

        with ui.card().classes("w-full items-center p-6 my-8"):
            ui.label("Uploaded files")
            ui.separator()
