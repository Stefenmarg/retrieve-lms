from pathlib import PurePath

PAGINATION_SIZE = 7

COURSE_COLUMNS = [
    {
        "name": "restriction_status",
        "label": "Join type",
        "field": "restriction_status",
        "sortable": False,
        "align": "center",
    },
    {
        "name": "short_name",
        "label": "Course name",
        "field": "short_name",
        "sortable": True,
        "align": "left",
    },
    {
        "name": "short_description",
        "label": "Course description",
        "field": "short_description",
        "sortable": False,
        "align": "left",
    },
]

REQUESTS_COLUMNS = [
    {"name": "id", "label": "User ID", "field": "id", "sortable": False},
    {"name": "full_name", "label": "Full Name", "field": "full_name", "sortable": True},
    {
        "name": "message",
        "label": "Request Message",
        "field": "message",
        "sortable": False,
    },
    {"name": "actions", "label": "Actions", "field": "actions", "align": "center"},
]

FILE_COLUMNS = [
    {
        "name": "id",
        "label": "File ID",
        "field": "id",
        "sortable": False,
        "align": "left",
    },
    {
        "name": "filename",
        "label": "Filename",
        "field": "filename",
        "sortable": True,
        "align": "left",
    },
    {
        "name": "ingestion_status",
        "label": "Status",
        "field": "ingestion_status",
        "sortable": True,
        "align": "left",
    },
    {"name": "actions", "label": "Actions", "field": "actions", "align": "center"},
]

STATUS_UI = {
    "ingestion_pending": ("schedule", "grey", "Pending addition to the system for use"),
    "ingestion_success": (
        "check_circle",
        "positive",
        "File added to the system successfully",
    ),
    "ingestion_fail": (
        "error",
        "negative",
        "File was added to the system but was not able to have its' contents extracted",
    ),
    "ingestion_unable": (
        "block",
        "orange",
        "Unable to ingest file (unsupported file or LLM features turned off)",
    ),
}

DEFAULT_STATUS_UI = ("help_outline", "grey", "Unknown")

FILE_TYPE_UI = {
    ".pdf": ("picture_as_pdf", "red"),
    ".doc": ("description", "blue"),
    ".docx": ("description", "blue"),
    ".ppt": ("slideshow", "orange"),
    ".pptx": ("slideshow", "orange"),
    ".xls": ("table_chart", "green"),
    ".xlsx": ("table_chart", "green"),
    ".csv": ("table_chart", "green"),
    ".txt": ("article", "grey"),
    ".md": ("article", "grey"),
    ".png": ("image", "purple"),
    ".jpg": ("image", "purple"),
    ".jpeg": ("image", "purple"),
}

DEFAULT_FILE_TYPE_UI = ("insert_drive_file", "grey")


def status_fields(status: str) -> dict:
    icon, color, label = STATUS_UI.get(status, DEFAULT_STATUS_UI)
    return {"status_icon": icon, "status_color": color, "status_label": label}


def toggle_column(column: dict, visible: bool = False) -> None:
    column["classes"] = "" if visible else "hidden"
    column["headerClasses"] = "" if visible else "hidden"


def file_type_fields(filename: str) -> dict:
    ext = PurePath(filename).suffix.lower()
    icon, color = FILE_TYPE_UI.get(ext, DEFAULT_FILE_TYPE_UI)
    return {"file_icon": icon, "file_color": color}
