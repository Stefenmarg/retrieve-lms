import httpx
from nicegui import ui


def announce(response: httpx.Response, notify_success: bool = True):
    try:
        data = response.json()
    except ValueError:
        data = {}

    is_error = data.get("status", "ok" if response.is_success else "error") == "error"
    message = data.get("message") or f"Unexpected error ({response.status_code})"

    if notify_success:
        ui.notify(message, color="negative" if is_error else None)
