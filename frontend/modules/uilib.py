from nicegui import ui
import httpx


def announce(response: httpx.Response):
    try:
        data = response.json()
    except ValueError:
        data = {}

    is_error = data.get("status", "ok" if response.is_success else "error") == "error"
    message = data.get("message") or f"Unexpected error ({response.status_code})"

    ui.notify(message, color="negative" if is_error else None)