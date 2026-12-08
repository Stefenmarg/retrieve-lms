from modules.endpoints.courses import list_joined
from modules.uilib import COURSE_COLUMNS, PAGINATION_SIZE
from nicegui import ui


async def joined_courses(slot):
    with slot:
        courses = await list_joined() or []

        ui.label("Courses you have joined").classes("text-xl mt-2")

        table = ui.table(
            columns=COURSE_COLUMNS,
            rows=courses,
            row_key="name",
            pagination=PAGINATION_SIZE,
        ).classes("w-full")

        table.on("rowClick", lambda e: ui.navigate.to(f"/course/{e.args[1]['id']}"))

        table.add_slot(
            "body-cell-restriction_status",
            """
            <q-td :props="props">
                <q-badge :color="props.value === 'closed' ? 'red' : props.value === 'open' ? 'green' : 'blue'">
                    {{ props.value.toUpperCase() }}
                </q-badge>
            </q-td>
            """,
        )
