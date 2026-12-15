import tempfile
from pathlib import Path

from modules.api import ensure_fresh_access_token, get_token_payload
from modules.config import settings
from modules.endpoints.courses import (
    delete_course_file,
    get_course_files,
    get_course_info,
    upload_course_file,
)
from modules.security import needs_authentication
from modules.uilib.columns import (
    FILE_COLUMNS,
    PAGINATION_SIZE,
    file_type_fields,
    status_fields,
    toggle_column,
)
from modules.uilib.modifications import shorten
from modules.uilib.navigation import course_nav
from modules.uilib.notice import announce
from modules.uilib.roles import COURSE_CREATE_ALLOW
from nicegui import ui


@needs_authentication("/dashboard")
async def course_files_page(main_slot, nav_slot, course_id: int):

    async def handle_upload(e):
        # Spill the upload to a temp file and hand httpx the open file object,
        # so the multipart body is streamed from disk in chunks instead of
        # being built as a second full copy in RAM.
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = (
                Path(tmp_dir) / "upload.bin"
            )  # never use the user's filename here
            await e.file.save(tmp_path)

            with open(tmp_path, "rb") as fh:
                file = {"file": (e.file.name, fh, e.file.content_type)}
                resp = await upload_course_file(course_id=course_id, file=file)

        announce(resp)
        if resp.is_success:
            ui.navigate.reload()

    async def handle_download(e):
        file_id = e.args

        # The streaming route can't retry after a 401, so make sure
        # the access token is fresh before the browser requests the file
        if not await ensure_fresh_access_token():
            ui.notify("Your session expired, please log in again", type="warning")
            ui.navigate.to("/dashboard")
            return

        ui.download.from_url(f"/download/{course_id}/{file_id}")

    async def handle_delete(e):
        file_id = e.args
        response = await delete_course_file(course_id=course_id, file_id=file_id)
        if response.is_success:
            ui.navigate.reload()
        announce(response)

    response = await get_course_info(course_id)

    if not response.is_success:
        nav_slot.clear()
        announce(response)
        return

    course_info = response.json()

    ui.page_title(f"{course_info['name']} - Files | Retrieve LMS")

    has_priviledges = (
        get_token_payload()["role"] in COURSE_CREATE_ALLOW
        and int(get_token_payload()["sub"]) == course_info["id"]
    ) or get_token_payload()["role"] == "admin"

    course_nav(course_id, nav_slot)

    main_slot.clear()
    with main_slot:
        if has_priviledges:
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

            response = await get_course_files(course_id)
            rows = response.json() if response.is_success else []

            rows = [
                {
                    **r,
                    **status_fields(r["ingestion_status"]),
                    **file_type_fields(r["filename"]),
                    "full_filename": r["filename"],
                    "filename": shorten(r["filename"]),
                    "can_delete": has_priviledges,
                }
                for r in rows
            ]

            table = ui.table(
                columns=FILE_COLUMNS,
                rows=rows,
                row_key="id",
                pagination=PAGINATION_SIZE,
            ).classes("w-full")

            table.add_slot(
                "body-cell-filename",
                r"""
                <q-td :props="props">
                    <q-icon :name="props.row.file_icon" :color="props.row.file_color"
                            size="sm" class="q-mr-sm" />
                    {{ props.row.filename }}
                    <q-tooltip v-if="props.row.full_filename !== props.row.filename"
                               max-width="500px" anchor="bottom start" self="top start">
                        {{ props.row.full_filename }}
                    </q-tooltip>
                </q-td>
            """,
            )

            table.add_slot(
                "body-cell-actions",
                r"""
                <q-td :props="props">
                    <q-btn size="sm" color="blue" round dense icon="download" class="q-ml-sm"
                        @click="() => $parent.$emit('download', props.row.id)" />
                    <q-btn v-if="props.row.can_delete" size="sm" color="negative" round dense
                        icon="delete" class="q-ml-sm"
                        @click="() => $parent.$emit('delete', props.row.id)" />
                </q-td>
            """,
            )

            table.add_slot(
                "body-cell-ingestion_status",
                r"""
                <q-td :props="props">
                    <q-icon :name="props.row.status_icon" :color="props.row.status_color" size="sm">
                        <q-tooltip>{{ props.row.status_label }}</q-tooltip>
                    </q-icon>
                </q-td>
            """,
            )

            toggle_column(table.columns[0])
            table.on("download", handle_download)
            table.on("delete", handle_delete)
