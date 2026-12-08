from typing import Literal

from modules.endpoints.courses import (
    get_course_info,
    get_course_requests,
    send_request_action_by_id,
)
from modules.security import needs_authentication
from modules.uilib import PAGINATION_SIZE, REQUESTS_COLUMNS, announce, course_nav
from nicegui import ui


@needs_authentication("/dashboard")
async def course_requests_page(main_slot, nav_slot, course_id: int):
    async def handle_action(user_id: int, action: Literal["approve", "reject"]):
        response = await send_request_action_by_id(
            course_id=course_id, user_id=user_id, action=action
        )

        if response.is_success:
            ui.navigate.reload()

        announce(response)

    def toggle_column(column: dict, visible: bool = False) -> None:
        column["classes"] = "" if visible else "hidden"
        column["headerClasses"] = "" if visible else "hidden"

    response = await get_course_info(course_id)
    join_requests = await get_course_requests(course_id)

    if not response.is_success:
        nav_slot.clear()
        announce(response)
        return

    course_requests = join_requests.json()

    course_nav(course_id, nav_slot)

    main_slot.clear()
    with main_slot:
        with ui.card().classes("w-full items-center p-6 my-8"):
            ui.label(f"Pending join requests ({len(course_requests)})")

            table = ui.table(
                columns=REQUESTS_COLUMNS,
                rows=course_requests,
                row_key="name",
                pagination=PAGINATION_SIZE,
            ).classes("w-full")

            toggle_column(table.columns[0])

            table.add_slot(
                "body-cell-actions",
                r"""
                <q-td :props="props">
                    <q-btn size="sm" color="positive" round dense icon="check"
                        @click="() => $parent.$emit('approve', props.row.id)" />
                    <q-btn size="sm" color="negative" round dense icon="close" class="q-ml-sm"
                        @click="() => $parent.$emit('reject', props.row.id)" />
                </q-td>
            """,
            )

            table.on("approve", lambda e: handle_action(e.args, "approve"))
            table.on("reject", lambda e: handle_action(e.args, "reject"))
