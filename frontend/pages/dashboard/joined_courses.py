from modules.endpoints.courses import list_joined
from modules.uilib.columns import COURSE_COLUMNS, PAGINATION_SIZE
from modules.uilib.modifications import shorten
from nicegui import ui


async def joined_courses(slot):
    with slot:
        courses = await list_joined() or []

        ui.label("Courses you have joined").classes("text-xl mt-2")

        courses = [
            {
                **r,
                "short_name": shorten(r["name"]),
                "short_description": shorten(r["description"]),
            }
            for r in courses
        ]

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
